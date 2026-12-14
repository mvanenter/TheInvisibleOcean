"""Select separated case studies solely from the 2024 surface and saved boundary results."""
from water import *
import pandas as pd,json,h3
from overlay import private
import geopandas as gp
gis=P('Phase3/GIS_Ready/Private')
gis.mkdir(exist_ok=True,parents=True)
def loc(k):
    i,j=divmod(int(k),36)
    return (85-10*i,-175+10*j)
def extent(k):
    a,b=loc(k)
    return (b-5,a-5,b+5,a+5)
def subset(k):
    i,j=divmod(int(k),36)
    return np.s_[i*100:i*100+100,j*100:j*100+100]
def name(k):
    y,x=loc(k)
    return f"{abs(y)}°{'N' if y>0 else 'S'}, {abs(x)}°{'E' if x>0 else 'W'}"
def ratio(x,y):
    return x/y if y>0 else np.nan
def summarise():
    wet=np.load(folder/'wet.npy',mmap_mode='r')
    effort=np.load(folder/'grid.npy',mmap_mode='r')
    pa=np.load(base/'202412/area.npy',mmap_mode='r')
    bands=np.load(folder/'regional.npy')
    tiles=[]
    for k in range(648):
        a=pa[subset(k)]
        w=wet[subset(k)]
        h=effort[subset(k)]
        obs=np.isfinite(h)
        frac=np.divide(a,w,out=np.zeros_like(a),where=w>0)
        inside=np.nansum(h*frac)
        outside=np.nansum(h*(w>0)*(1-frac))
        sea,eez=bands[1,k,[5,1],1:3,:].sum(axis=1)
        sea_d=ratio(sea[0],sea[1])
        eez_d=ratio(eez[0],eez[1])
        tiles.append(dict(region=k,center=name(k),hours=np.nansum(h),wet_km2=w.sum(),pa_km2=a.sum(),inside=inside,outside=outside,pa_density=ratio(inside,a.sum()),outside_density=ratio(outside,w.sum()-a.sum()),obs_pct=100*ratio(a[obs].sum(),a.sum()),inside_pct=100*ratio(inside,np.nansum(h)),sea_d=sea_d,eez_d=eez_d,sea_area=sea[1],eez_area=eez[1],sea_hours=sea[0],eez_hours=eez[0]))
    t=pd.DataFrame(tiles).set_index('region')
    t['contrast']=abs(t.pa_density-t.outside_density)
    t['hs_contrast']=abs(t.sea_d-t.eez_d)
    t.to_csv(private/'study_tiles.csv')
    chosen=[]
    for objective,score,sel in [
        ('Largest overlap','inside',t.pa_km2>=500),
        ('High-seas contrast','hs_contrast',(t.eez_area>=10000)&(t.sea_area>=10000)&(t.inside>0)&(t.sea_hours>0)&(t.eez_hours>0)),
        ('Protected versus outside','contrast',(t.pa_km2>=10000)&(t.wet_km2-t.pa_km2>=10000)&(t.obs_pct>=50)&(t.inside>0)),
        ('Large protected share','inside_pct',(t.hours>=100000)&(t.pa_km2>=10000)&(t.outside>0))]:
        candidates=t[sel].sort_values([score,'region'],ascending=[False,True])
        for k,v in candidates.iterrows():
            if abs(loc(k)[0])>75:continue
            if all(h3.great_circle_distance(loc(k),loc(r['region']))>=2000 for r in chosen):
                chosen.append({'objective':objective,'region':k,**v.to_dict()})
                break
    assert len(chosen)>=3
    c=pd.DataFrame(chosen)
    c.to_csv(private/'cases.csv',index=False)
    print(c.to_string(),flush=True)
    geo=gp.GeoDataFrame(t.reset_index(),geometry=[s.box(*extent(k)) for k in t.index],crs=4326)
    geo[geo.wet_km2>0].to_file(gis/'study_tiles.gpkg',layer='study_tiles',index=False)
    features=[]
    for r in chosen:
        k=int(r['region'])
        sel=subset(k)
        h=effort[sel]
        w=wet[sel]
        a=pa[sel]
        y,x=np.indices(h.shape)
        x=extent(k)[0]+x*.1
        y=extent(k)[3]-y*.1
        mask=(w>0)&np.isfinite(h)
        f=gp.GeoDataFrame(dict(region=k,hours=h[mask],marine_km2=w[mask],pa_km2=a[mask],pa_hours=h[mask]*a[mask]/w[mask],density=h[mask]/w[mask],cover_pct=100*a[mask]/w[mask]),geometry=s.box(x[mask],y[mask]-.1,x[mask]+.1,y[mask]),crs=4326)
        features.append(f)
    gp.GeoDataFrame(pd.concat(features,ignore_index=True),crs=4326).to_file(gis/'case_cells.gpkg',layer='case_cells',index=False)
    # Per source-cell exposure for every positive allocation, separate very small denominators
    y,x=np.where((pa>0)&(effort>0))
    a=pa[y,x]
    h=effort[y,x]
    w=wet[y,x]
    lon=x/10-180
    lat=89.9-y/10
    cover=gp.GeoDataFrame(dict(lon=lon,lat=lat,hours=h,marine_km2=w,pa_km2=a,pa_hours=h*a/w,density=h/w,cover_pct=100*a/w),geometry=s.box(lon,lat,lon+.1,lat+.1),crs=4326)
    cover.to_file(gis/'exposure.gpkg',layer='exposure',index=False)
    print('exposure polygons',len(cover),cover.pa_hours.sum(),flush=True)
    return chosen
def zones():
    # Display facets retain IDs in the separate parcel product. Dissolve for the surface map.
    db=sqlite3.connect(base/'202412/overlay.sqlite')
    groups=[]
    for k,blob in db.execute('select tile,union_wkb from tiles where union_wkb is not null'):
        g=s.transform(s.simplify(s.from_wkb(blob),100),inverse.transform,interleaved=False)
        if g.is_empty:continue
        groups.append((k,g))
    f=gp.GeoDataFrame(groups,columns=['tile_id','geometry'],crs=4326).set_geometry('geometry')
    f.to_file(gis/'protection.gpkg',layer='protection',promote_to_multi=True,index=False)
    # Parcel display copy with protected area fields, no credentials or web distribution.
    attr=pd.read_parquet(base/'202412/attributes.parquet')
    conn=sqlite3.connect(base/'202412/pieces.sqlite')
    fields=['WDPAID','WDPA_PID','NAME','MARINE','STATUS','STATUS_YR','IUCN_CAT','NO_TAKE','PA_DEF','classification']
    table=attr.set_index('id')[fields]
    dest=gis/'parcels.gpkg'
    first=True
    for start in range(0,16200,360):
        pairs=conn.execute('select id,shape from geom where tile>=? and tile<?',(start,start+360)).fetchall()
        if not pairs:continue
        p=s.simplify(s.from_wkb([v for _,v in pairs]),.002)
        fieldsdf=table.loc[[i for i,_ in pairs]].reset_index()
        layer=gp.GeoDataFrame(fieldsdf,geometry=p,crs=4326)
        layer.to_file(dest,layer='parcels',append=not first,promote_to_multi=True,index=False)
        first=False
        if start%1800==0:print(start,'parcel features',flush=True)
if __name__=='__main__':
    summarise()
    zones()

