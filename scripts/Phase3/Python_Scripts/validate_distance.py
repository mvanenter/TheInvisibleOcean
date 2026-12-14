import time,numpy as np,pandas as pd,shapely as s,pyogrio
from aggregate import *
from distance import xyz,R
def run():
    # Direct point-in-polygon check independent of scanline arithmetic
    rng=np.random.default_rng(316)
    a=rng.integers(18000,size=30000)
    b=rng.integers(36000,size=30000)
    z=np.empty(len(a),'u1')
    srcs=inputs()
    count=0
    for row in range(0,1800,10):
        idx=(a//100==row//10)
        def points(f):return f.read(1,window=rio.windows.Window(0,row*10,36000,100))[a[idx]%100,b[idx]]
        v=points(srcs[0])
        v[points(srcs[1])>1]=4
        z[idx]=v
    pts=s.points((b+.5)/100-180,90-(a+.5)/100)
    tree=s.STRtree(pts)
    truth=np.zeros(len(z),'u1')
    with pyogrio.open_arrow('GIS_Ready/Vectors/eez_v12.gpkg',columns=['POL_TYPE'],batch_size=2,use_pyarrow=True) as (meta,reader):
        for batch in reader:
            for rec in batch.to_pylist():
                poly=s.from_wkb(rec[meta['geometry_name']])
                hits=tree.query(poly,predicate='intersects')
                value={'200NM':1,'Joint regime':2,'Overlapping claim':3}[rec['POL_TYPE']]
                truth[hits]=np.where(truth[hits]>0,4,value)
    score=(z==truth).sum()
    print('EEZ raster versus unsimplified GEOS',score,len(z),flush=True)
    assert score>=29998
    # Synthetic edge checks at a meridian and seam
    from distance import great,cKDTree
    coords=xyz(np.array([179.99,-179.99]),np.array([0.,0.]))
    np.testing.assert_allclose(great(cKDTree(coords[:1]),coords[1:]),R*np.radians(.02),atol=1e-6)
    # Compare actual high-seas band membership to a separate local geodesic solution for samples
    from pyproj import Geod
    from distance import sample
    geod=Geod(ellps='WGS84')
    for kind in ['high','eez']:
        ref=sample(kind)
        t=cKDTree(ref)
        key=rng.choice(180,40,replace=False)
        delta=[]
        for k in key:
            codes=np.load(data/kind/f'{k*10:04}.npz')['code']
            eligible=np.flatnonzero(codes.ravel()<5)
            if not len(eligible):continue
            idx=rng.choice(eligible,min(200,len(eligible)),replace=False)
            i,j,r,c=np.unravel_index(idx,codes.shape)
            x=(j*10+c+.5)/100-180
            y=90-(k*100+i*10+r+.5)/100
            chord,nearest=t.query(xyz(x,y))
            p=ref[nearest]
            lon=np.degrees(np.arctan2(p[:,1],p[:,0]))
            lat=np.degrees(np.arcsin(p[:,2]/R))
            wgs=geod.inv(x,y,lon,lat)[2]/1000
            sphere=2*R*np.arcsin(chord/(2*R))
            assert (np.searchsorted([10,25,50,100,200],sphere,side='right')==codes[i,j,r,c]).all()
            delta.extend(abs(wgs-sphere))
        print(kind,len(delta),'median, max distance difference km',np.median(delta),np.max(delta),flush=True)
        assert max(delta)<1.3
    print('PASS')
if __name__=='__main__':run()

