import numpy as np, shapely as s, h3
from shapely.geometry import Polygon,box
from shapely.affinity import translate
from pyproj import Transformer,CRS

def cell_polygon(key):
    pts=h3.cell_to_boundary(key)
    lon=np.degrees(np.unwrap(np.radians([x for y,x in pts])))
    xy=list(zip(lon,[y for y,x in pts]))
    if abs(lon[-1]-lon[0])>180:
        pole=90 if pts[0][0]>0 else -90
        end=lon[0]+np.sign(lon[-1]-lon[0])*360
        xy.extend([(end,pts[0][0]),(end,pole),(lon[0],pole)])
    p=Polygon(xy)
    return s.union_all([translate(p,xoff=d).intersection(box(-180,-90,180,90)) for d in (-360,0,360)])

def density(hours,area):
    return hours/area if area>0 else np.nan

def conserve(a,b):
    if not np.isclose(a,b,rtol=1e-9,atol=1e-6):raise ValueError('hours mismatch')

def local_projection(lon,lat,kind='laea'):
    crs=CRS.from_proj4(f'+proj={kind} +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m')
    t=Transformer.from_crs(4326,crs,always_xy=True)
    return lambda geom:s.transform(geom.segmentize(.025),t.transform,interleaved=False)

def fraction(marine,polygons):
    if marine.area<=0:return np.nan
    return marine.intersection(s.union_all(polygons)).area/marine.area

def bands(marine,protected,lines):
    # Local metric CRS, boundary lines excluding shoreline, buffered study margin
    previous=Polygon()
    for km in (10,25,50,100,200):
        current=lines.buffer(1000*km,quad_segs=32)
        ring=marine.intersection(current.difference(previous))
        yield km,ring.intersection(protected),ring.difference(protected)
        previous=current

def fdr(p):
    order=np.argsort(p)
    q=np.array(p,float)[order]*len(p)/np.arange(1,len(p)+1)
    return np.minimum(1,np.minimum.accumulate(q[::-1])[::-1])[np.argsort(order)]

def hotspots(values,n=9999,seed=2024):
    # Binary Gi* local sum, random labels without replacement, one-sided
    valid={k:v for k,v in values.items() if np.isfinite(v)}
    keys=list(valid)
    x=np.array(list(valid.values()))
    rng=np.random.default_rng(seed)
    null={}
    rows=[]
    if not len(x) or np.ptp(x)==0:return []
    for k in keys:
        near=set(h3.grid_disk(k,1)) & valid.keys()
        d=len(near)
        if d<2 or d==len(x):continue
        if d not in null:
            null[d]=np.sort([rng.choice(x,d,replace=False).sum() for _ in range(n)])
        total=sum(valid[j] for j in sorted(near))
        rows.append((k,d,total,(1+n-np.searchsorted(null[d],total))/(n+1)))
    return [(*r,q) for r,q in zip(rows,fdr([r[-1] for r in rows]))]

