"""Screen the location of centres only. No sovereign allocation, no reallocation of unmatched effort."""
from Python_Scripts.effort import *
import geopandas as gp,shapely as s,pyogrio,numpy as np,pandas as pd,datetime
def sources():
    directory=raw.parent/'Marine_Regions'
    archive=directory/'World_EEZ_v12_20231025_gpkg.zip'
    record={'provider':'Flanders Marine Institute','version':12,'release':'2023-10-25','license':'CC BY 4.0','url':'https://doi.org/10.14284/632','file':archive.name,'size':archive.stat().st_size,'local_mtime':datetime.datetime.fromtimestamp(archive.stat().st_mtime).isoformat(),'sha256':sha(archive),'md5_local':sha(archive,'md5'),'layers':[]}
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name in z.namelist():
            if not name.endswith('.gpkg'):continue
            f=next(directory.rglob(P(name).name),None)
            if f is None:
                f=P('Data/Reference')/P(name).name
                with z.open(name) as source,f.open('wb') as dest:shutil.copyfileobj(source,dest)
            with z.open(name) as source:assert hashlib.file_digest(source,'sha256').hexdigest()==sha(f)
            info=pyogrio.read_info(f)
            t=pyogrio.read_dataframe(f,read_geometry=False)
            category='POL_TYPE' if 'POL_TYPE' in t else 'LINE_TYPE'
            assert info['crs']=='EPSG:4326' and len(t)==(285 if category=='POL_TYPE' else 2349)
            record['layers'].append(dict(file=f.as_posix(),sha256=sha(f),crs=info['crs'],type=info['geometry_type'],count=len(t),fields=list(t.columns),categories=t[category].value_counts().to_dict()))
    P('Documentation/eez_source.json').write_text(json.dumps(record,indent=2))
    return next(P(r['file']) for r in record['layers'] if r['type']=='MultiPolygon')
def layers(f):
    with pyogrio.open_arrow(f,batch_size=4,use_pyarrow=True) as source:
        meta,reader=source
        for batch in reader:
            for r in batch.to_pylist():
                yield r.get('POL_TYPE','High seas'),s.from_wkb(r[meta.get('geometry_name') or 'wkb_geometry'])
def main():
    start=time.monotonic()
    src=sources()
    high=P('GIS_Ready/Vectors/high_seas.gpkg')
    assert high.exists() and np.allclose(pyogrio.read_info(high)['total_bounds'],[-180,-85.5625,180,90])
    print('Source verified',src,high.exists(),flush=True)
    db=connect()
    db.execute("""create table cells as select iy,ix,sum(effort) h from 'Data/Processed/v3/2024-*.parquet' where effort>0 group by all""")
    cells=db.sql('select * from cells order by iy,ix').fetchnumpy()
    db.close()
    x=(cells['ix'].astype(float)+.5)/10
    y=(cells['iy'].astype(float)+.5)/10
    tree=s.STRtree(s.points(x,y))
    n=np.zeros(len(x),'i2')
    category=np.zeros(len(x),'i2')
    sea=np.zeros(len(x),bool)
    for f in [src]+([high] if high.exists() else []):
        invalid=0
        points=0
        for i,(k,p) in enumerate(layers(f)):
            points+=int(s.count_coordinates(p))
            if not p.is_valid:
                invalid+=1
                p=s.make_valid(p)
            idx=tree.query(p,predicate='intersects')
            if k=='High seas':sea[idx]=True
            else:
                n[idx]+=1
                category[idx]={'200NM':1,'Joint regime':2,'Overlapping claim':3}[k]
            if i%50==0:print(i,k,time.monotonic()-start,flush=True)
        print(f.name,'invalid before in-memory repair',invalid,'vertices',points,flush=True)
    category[n>1]=4
    category[sea&(n==0)]=5
    category[sea&(n>0)]=6
    labels=np.array(['Unmatched','EEZ single 200NM','Joint regime','Overlapping claim','Multiple EEZ polygons','High seas','EEZ and high seas conflict'])
    d=pd.DataFrame({'ix':cells['ix'],'iy':cells['iy'],'hours':cells['h'],'category':pd.Categorical.from_codes(category,labels)})
    d.to_parquet(base/'h3'/'../jurisdiction.tmp',index=False)
    P(base/'jurisdiction.tmp').replace(P('Data/Processed/jurisdiction_2024.parquet'))
    result=d.groupby('category',observed=True).hours.agg(['size','sum']).rename(columns={'size':'positive_grid_cells','sum':'hours'})
    conserve(result.hours.sum(),pd.read_csv(out/'annual.csv').query('yr==2024').hours.iloc[0])
    result['pct']=result.hours/result.hours.sum()*100
    result.to_csv(out/'jurisdiction_screen.csv')
    print(result,time.monotonic()-start)
if __name__=='__main__':main()

