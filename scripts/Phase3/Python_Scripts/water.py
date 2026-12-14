"""Exact equal-area source rectangles and vector water mask, tiled at 2 degrees."""
import numpy as np,shapely as s,pyproj,sqlite3,time,math
from pathlib import Path as P
from stage import tiles,parts,clean,base
import duckdb
import geopandas as gp
folder=P('Phase3/Data')
cea=pyproj.CRS.from_proj4('+proj=cea +lat_ts=30 +datum=WGS84 +units=m +type=crs')
projector=pyproj.Transformer.from_crs(4326,cea,always_xy=True)
inverse=pyproj.Transformer.from_crs(cea,4326,always_xy=True)
xe=projector.transform(np.arange(-1800,1801)/10,np.zeros(3601))[0]
ye=projector.transform(np.zeros(1801),np.arange(900,-901,-1)/10)[1]
def section(k):
    i,j=divmod(int(k),180)
    return np.s_[i*20:i*20+20,j*20:j*20+20]
def project(p):
    return clean(s.transform(p,projector.transform,interleaved=False))
def polygon(p):
    if p.is_empty:return s.Polygon()
    if p.geom_type in ('Polygon','MultiPolygon'):return p
    return s.union_all(list(parts(p)))
class Grid:
    def __init__(self,k):
        self.k=k
        self.pos=section(k)
        i,j=divmod(int(k),180)
        self.x=xe[20*j:20*j+21]
        self.y=ye[20*i:20*i+21]
        self.box=s.box(self.x[0],self.y[-1],self.x[-1],self.y[0])
        self.full=np.outer(-np.diff(self.y),np.diff(self.x))*1e-6
    def areas(self,g):
        a=np.zeros((20,20))
        if g.is_empty:return a
        if g.area>=self.box.area*(1-1e-12):return self.full.copy()
        x,y,X,Y=g.bounds
        js=np.flatnonzero((self.x[:-1]<X)&(self.x[1:]>x))
        ii=np.flatnonzero((self.y[:-1]>y)&(self.y[1:]<Y))
        if not len(ii) or not len(js):return a
        if len(ii)*len(js)==1:
            a[ii[0],js[0]]=g.area*1e-6
        else:
            for i in ii:
                for j in js:
                    a[i,j]=s.clip_by_rect(g,self.x[j],self.y[i+1],self.x[j+1],self.y[i]).area*1e-6
        if abs(a.sum()-g.area*1e-6)>max(.00001,g.area*1e-13):
            cells=s.box(self.x[None,:-1],self.y[1:,None],self.x[None,1:],self.y[:-1,None])
            a=s.area(s.intersection(cells,g))*1e-6
        assert abs(a.sum()-g.area*1e-6)<max(.0001,g.area*1e-12),(self.k,a.sum(),g.area)
        return a
def monthly():
    db=duckdb.connect(config={'threads':2,'memory_limit':'400MB','temp_directory':'Phase3/Temp/duck'})
    z=np.lib.format.open_memmap(folder/'months.npy',mode='w+',dtype='float64',shape=(13,1800,3600))
    for i,month in enumerate(['2023-12']+[f'2024-{m:02}' for m in range(1,13)]):
        f='Data/Processed/v3/'+month+'.parquet'
        d=db.sql(f"select iy,ix,sum(effort) h from '{f}' group by iy,ix").fetchnumpy()
        z[i]=np.nan
        z[i,899-d['iy'],1800+d['ix']]=d['h']
        z.flush()
        print(month,np.nansum(z[i]),flush=True)
    db.close()
def land():
    from collections import defaultdict
    tmp=defaultdict(list)
    raw=gp.read_parquet('Data/Processed/land.parquet')
    for g in raw.geometry:
        for k,v in tiles(clean(g)):tmp[k].append(v)
    db=sqlite3.connect(folder/'land.sqlite')
    db.execute('create table if not exists land(tile int primary key, shape blob)')
    wet=np.outer(-np.diff(ye),np.diff(xe))*1e-6
    t=time.monotonic()
    for j,(k,arr) in enumerate(tmp.items()):
        grid=Grid(k)
        shape=polygon(project(s.union_all(arr)))
        db.execute('insert or replace into land values(?,?)',(k,shape.wkb))
        if abs(shape.area-grid.box.area)<.01:
            wet[grid.pos]=0
        else:
            dry=grid.areas(shape)
            wet[grid.pos]=np.maximum(0,grid.full-dry)
        if j%1000==0:print(j,len(tmp),time.monotonic()-t,flush=True)
    db.commit()
    wet[wet<1e-6]=0
    np.save(folder/'wet.npy',wet)
    grid=np.load(folder/'grid.npy')
    print('marine km2',wet.sum(),'no water',np.nansum(grid[wet==0]),'observed',wet[np.isfinite(grid)].sum(),flush=True)
if __name__=='__main__':
    if 'land' not in __import__('sys').argv:monthly()
    land()

