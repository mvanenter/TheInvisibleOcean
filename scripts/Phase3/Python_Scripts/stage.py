"""Private WDPA staging. Original server pages retained in Restricted, analyses use polygon parts only."""
import json,gzip,sqlite3,math,sys,time,traceback
from pathlib import Path as P
import shapely as s,numpy as np,pandas as pd
from collections import defaultdict,Counter
from shapely.affinity import translate
base=P('Phase3/Data/Restricted')
status={'Designated','Adopted','Inscribed','Established'}
def parts(g):
    if g is None or g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>0:yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:yield from parts(part)
def clean(g):
    if not g.is_valid:g=s.make_valid(g,method='structure',keep_collapsed=False)
    return g
def split(p):
    if p.bounds[2]-p.bounds[0]>180 and np.max(np.abs(np.diff(np.asarray(p.exterior.coords)[:,0])))>180:
        q=s.transform(p,lambda xy:np.column_stack((xy[:,0]%360,xy[:,1])))
        q=clean(q)
        yield from parts(clean(s.clip_by_rect(q,0,-90,180,90)))
        yield from parts(clean(translate(s.clip_by_rect(q,180,-90,360,90),xoff=-360)))
    else:yield p
def tiles(g):
    pieces=defaultdict(list)
    for part in parts(g):
        for p in split(part):
            x,y,X,Y=p.bounds
            for a in range(max(-90,math.floor(x/2)),min(90,math.ceil(X/2))):
                for b in range(max(-45,math.floor(y/2)),min(45,math.ceil(Y/2))):
                    key=(44-b)*180+(90+a)
                    if 2*a<=x and X<=2*a+2 and 2*b<=y and Y<=2*b+2:q=p
                    else:q=clean(s.clip_by_rect(p,2*a,2*b,2*a+2,2*b+2))
                    pieces[key].extend(parts(q))
    for k,arr in pieces.items():
        if arr:
            q=arr[0] if len(arr)==1 else clean(s.multipolygons(arr))
            if q.area>0:yield k,q
def stage(date):
    folder=base/date
    db=sqlite3.connect(folder/'pieces.sqlite')
    db.executescript("""pragma temp_store=memory;create table if not exists parcels(id integer primary key, page int, pid text, site text, classification text, attrs text, original text, invalid int, pieces int);
    create table if not exists geom(tile int,id int,shape blob);create index if not exists geoidx on geom(tile);create table if not exists completed(page integer primary key);""")
    for file in sorted(folder.glob('*.json.gz')):
        page=int(file.name.split('.')[0])
        if db.execute('select 1 from completed where page=?',(page,)).fetchone():continue
        try:
            with gzip.open(file,'rt',encoding='utf8') as stream:features=json.load(stream)
        except (EOFError,gzip.BadGzipFile,json.JSONDecodeError):continue
        t=time.monotonic()
        for i,x in enumerate(features):
            key=page*10000+i
            props=x['properties']
            assert str(props['MARINE']) in ('1','2')
            st=props.get('STATUS')
            tag='eligible' if st in status else 'proposed' if st=='Proposed' else 'unknown'
            if str(props.get('PA_DEF'))!='1':tag='not_PA'
            g=s.from_geojson(json.dumps(x['geometry'])) if x['geometry'] else s.Polygon()
            bad=int(not g.is_valid)
            counter=0
            for tile,part in tiles(clean(g)):
                db.execute('insert into geom values(?,?,?)',(tile,key,part.wkb))
                counter+=1
            db.execute('insert into parcels values(?,?,?,?,?,?,?,?,?)',(key,page,str(props['WDPA_PID']),str(int(float(props['WDPAID']))),tag,json.dumps(props,ensure_ascii=False),g.geom_type,bad,counter))
        db.execute('insert into completed values(?)',(page,))
        db.commit()
        print(date,page,len(features),'staged',round(time.monotonic()-t,2),flush=True)
        del features
    done=False
    if (folder/'manifest.json').exists():
        expected=json.loads((folder/'manifest.json').read_text())['records']
        n=db.execute('select count(*) from parcels').fetchone()[0]
        if n==expected:
            details=pd.read_sql_query('select * from parcels',db)
            attrs=pd.DataFrame([json.loads(a) for a in details.pop('attrs')])
            full=pd.concat([details,attrs],axis=1)
            full.to_parquet(folder/'attributes.parquet',index=False)
            stats=full.groupby(['classification','STATUS','MARINE'],dropna=False).agg(records=('pid','size'),parcels=('pid','nunique'),sites=('site','nunique'),invalid=('invalid','sum'),no_polygons=('pieces',lambda g:(g==0).sum()))
            stats.to_csv(f'Phase3/Results/status_{date}.csv')
            print(date,n,full.pid.nunique(),full.site.nunique(),stats,flush=True)
            done=True
    db.close()
    return done
if __name__=='__main__':
    years=['202412','202312']
    for _ in range(1000):
        for date in years.copy():
            if stage(date):years.remove(date)
        if not years:break
        time.sleep(5)

