"""Contextual marine fractions for the observed 2024 footprint, using full Natural Earth 1:10m."""
import geopandas as gp,shapely as s,numpy as np,pandas as pd,time
from pathlib import Path
start=time.monotonic()
land=gp.read_parquet('Data/Processed/land.parquet').explode(ignore_index=True)
land=land[land.geom_type=='Polygon'].reset_index(drop=True)
foot=gp.read_file('GIS_Ready/Vectors/Effort.gpkg',columns=['h3_id','km2','hours'])
cea='+proj=cea +lat_ts=30 +datum=WGS84 +units=m +type=crs'
def split(poly):
    if s.get_num_coordinates(poly)<4000:
        yield poly
    else:
        x,y,X,Y=poly.bounds
        if X-x>Y-y:
            parts=[(x-1,y-1,(X+x)/2,Y+1),((X+x)/2,y-1,X+1,Y+1)]
        else:
            parts=[(x-1,y-1,X+1,(Y+y)/2),(x-1,(Y+y)/2,X+1,Y+1)]
        for b in parts:
            g=s.clip_by_rect(poly,*b)
            if not g.is_valid:g=s.make_valid(g)
            for p in s.get_parts(g):
                if p.area>0:yield from split(p)
land=gp.GeoSeries([q for p in land.geometry for q in split(p)],crs=4326).to_crs(cea).make_valid()
g=foot.geometry.to_crs(cea)
tree=s.STRtree(land.values)
i,j=tree.query(g,predicate='intersects')
dry=np.zeros(len(g))
for b in range(0,len(i),2000):
    a=i[b:b+2000]
    v=j[b:b+2000]
    areas=s.area(s.intersection(g.values.take(a),land.values.take(v)))
    np.add.at(dry,a,areas)
fraction=1-dry/g.area.to_numpy()
print(len(g),len(i),fraction.min(),fraction.max())
assert fraction.min()>-.0001
t=foot[['h3_id','km2','hours']].copy()
t['water_share']=np.clip(fraction,0,1)
t['wet_km2']=t.water_share*t.km2
t['coast_flag']=np.select([t.water_share<.01,t.water_share<.25,t.water_share<.999],['under_1pct','under_25pct','mixed'],default='open')
t['wet_density']=t.hours/t.wet_km2.where(t.water_share>=.25)
t.to_csv('Results/coastal.csv',index=False)
print(t.groupby('coast_flag').hours.agg(['size','sum']),time.monotonic()-start)

