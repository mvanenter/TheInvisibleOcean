from Python_Scripts.effort import *
import pandas as pd,numpy as np,geopandas as gp,shapely as sh,math
from Python_Scripts.spatial import cell_polygon
def shapes(keys):
    for k in keys:
        points=[(x,y) for y,x in h3.cell_to_boundary(k)]
        yield cell_polygon(k) if max(x for x,y in points)-min(x for x,y in points)>180 else sh.Polygon(points)
def regional(d):
    regions=pd.read_csv(out/'regions.csv')
    places=[]
    for k in regions[regions.hot>0].sort_values('2024',ascending=False).parent:
        lat,lon=h3.cell_to_latlng(k)
        if abs(lon)>165 or any(h3.great_circle_distance((lat,lon),(p['lat'],p['lon']))<2300 for p in places):continue
        place=dict(lat=lat,lon=lon,key=k,name=f"{abs(lat):.1f}°{'N' if lat>=0 else 'S'}  {abs(lon):.1f}°{'E' if lon>=0 else 'W'}")
        places.append(place)
        if len(places)==5:break
    assert len(places)>=3
    return places
def export():
    t=time.monotonic()
    web=P('WebApp/local')
    web.mkdir(exist_ok=True)
    d=pd.read_csv(out/'atlas2024.csv').sort_values('h3_id').reset_index(drop=True)
    m=pd.read_parquet(out/'h3_monthly.parquet',filters=[('period','>=','2024-01')])
    pivot=m.pivot(index='h3_id',columns='period',values='hours').reindex(d.h3_id)
    np.testing.assert_allclose(pivot.sum(axis=1),d.hours)
    for col,values in zip(['m%02d'%i for i in range(1,13)],pivot.to_numpy().T):d[col]=values
    d['delta_km']=d.delta/d.km2
    d['hot']=d.hot.astype('int32')
    d['decile']=d.decile.astype('int32')
    d['top_months']=d.top_months.astype('int32')
    d['observed_months']=d.observed_months.astype('int32')
    for col in ('d_w','h_w'):d[col]=d[col].astype(float)
    geo=gp.GeoDataFrame(d,geometry=list(shapes(d.h3_id)),crs=4326)
    assert geo.is_valid.all()
    print('GIS',len(geo),time.monotonic()-t,flush=True)
    geo.to_file('GIS_Ready/Vectors/Effort.gpkg',layer='effort2024',driver='GPKG',promote_to_multi=True,spatial_index=True,index=False)
    print('GIS written',time.monotonic()-t,flush=True)
    regs=regional(d)
    globalm=pd.read_csv(out/'monthly.csv').tail(12)
    meta=dict(n=len(d),places=regs,totals=globalm.hours.tolist(),annual=float(d.hours.sum()),hot=int(d.hot.sum()),gears=list(sorted(set(d.gear))))
    (web/'atlas.json').write_text(json.dumps(meta))
    (web/'ids.txt').write_text('\n'.join(d.h3_id))
    xy=[]
    for geom in geo.geometry:
        for part in sh.get_parts(geom) if geom.geom_type!='Polygon' else [geom]:
            if part.geom_type!='Polygon':continue
            v=np.array(part.exterior.coords)[:-1]
            v[:,0]=v[:,0]/360+.5
            v[:,1]=.5-np.arcsinh(np.tan(np.radians(np.clip(v[:,1],-85.0511,85.0511))))/(2*np.pi)
            xy.append(np.r_[len(v),v.ravel()].astype('f4'))
        xy.append(np.zeros(1,'f4'))
    np.concatenate(xy).tofile(web/'shape.bin')
    np.column_stack((d.km2,d.hours,d.hot,d.gear.map(meta['gears'].index),pivot.to_numpy())).astype('f4').tofile(web/'values.bin')
    print(meta,time.monotonic()-t)
if __name__=='__main__':export()

