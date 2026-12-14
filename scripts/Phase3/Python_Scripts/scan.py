"""Even-odd scanline overlay at 0.01 degree subcell centres. No simplification."""
import numpy as np,shapely as s,pyogrio,time,rasterio as rio
from pathlib import Path as P
start=time.monotonic()
# One event per crossing. Each polygon toggles its coverage. Union by feature.
def events(p):
    parts=s.get_parts(p)
    rings=s.get_rings(parts)
    xy,ids=s.get_coordinates(rings,return_index=True)
    y=(90-xy[:,1])*100-.5
    cy=np.ceil(y).astype('i4')
    ix=np.where((ids[1:]==ids[:-1])&(cy[1:]!=cy[:-1]))[0]
    n=np.abs(cy[ix+1]-cy[ix])
    rows=np.repeat(np.minimum(cy[ix+1],cy[ix]),n)+np.arange(n.sum())-np.repeat(n.cumsum()-n,n)
    idx=np.repeat(ix,n)
    lon=xy[idx,0]+(xy[idx+1,0]-xy[idx,0])*(rows-y[idx])/(y[idx+1]-y[idx])
    cols=np.ceil((lon+180)*100-.5).clip(0,36000).astype('i4')
    values=np.sort(rows*36001+cols)
    assert len(values)%2==0 and np.all(values[::2]//36001==values[1::2]//36001)
    return values.astype('i4')
def main():
    folder=P('Phase3/Data')
    items=[]
    with pyogrio.open_arrow('GIS_Ready/Vectors/eez_v12.gpkg',columns=['POL_TYPE'],batch_size=1,use_pyarrow=True) as (meta,reader):
        for i,batch in enumerate(reader):
            for rec in batch.to_pylist():
                p=s.from_wkb(rec[meta['geometry_name']])
                code={'200NM':1,'Joint regime':2,'Overlapping claim':3}[rec['POL_TYPE']]
                v=events(p)
                if len(v):items.append((v,code))
            if i%50==0:print(i,time.monotonic()-start,flush=True)
    kw=dict(driver='GTiff',width=36000,height=18000,transform=rio.transform.from_origin(-180,90,.01,.01),crs=4326,tiled=True,dtype='uint8',count=1,compress='deflate')
    with rio.open(folder/'code.tif','w',**kw) as ee,rio.open(folder/'count.tif','w',**kw) as ct:
        for row in range(0,18000,200):
            tally=np.zeros((200,36001),'i2')
            classes=np.zeros_like(tally)
            for v,code in items:
                l,r=v.searchsorted([row*36001,(row+200)*36001])
                a=v[l:r]-row*36001
                if len(a):
                    np.add.at(tally.ravel(),a[::2],1)
                    np.add.at(tally.ravel(),a[1::2],-1)
                    np.add.at(classes.ravel(),a[::2],code)
                    np.add.at(classes.ravel(),a[1::2],-code)
            np.cumsum(tally,axis=1,out=tally)
            np.cumsum(classes,axis=1,out=classes)
            assert tally.min()>=0 and tally.max()<255 and (tally[:,-1]==0).all()
            classes[tally>1]=1
            window=rio.windows.Window(0,row,36000,200)
            ee.write(classes[:,:-1].astype('u1'),1,window=window)
            ct.write(tally[:,:-1].astype('u1'),1,window=window)
            if row%2000==0:print('write',row,time.monotonic()-start,flush=True)
    print('done',time.monotonic()-start)
if __name__=='__main__':main()

