import geopandas as gp,pandas as pd,numpy as np,time
from pathlib import Path
g=gp.read_file('GIS_Ready/Vectors/Effort.gpkg',columns=['h3_id']).set_index('h3_id')
m=pd.read_parquet('Results/h3_monthly.parquet',filters=[('period','>=','2024-01')])
path=Path('GIS_Ready/Vectors/Monthly2024.gpkg')
start=time.monotonic()
for i,(key,d) in enumerate(m.groupby('period')):
    d=d.copy()
    d['month_utc']=pd.Timestamp(key+'-01')
    geo=gp.GeoDataFrame(d[['h3_id','month_utc','hours','density']],geometry=g.loc[d.h3_id].geometry.values,crs=4326)
    geo.to_file(path,layer='monthly',driver='GPKG',index=False,append=i>0,promote_to_multi=True,spatial_index=False)
    print(key,len(geo),time.monotonic()-start)
import pyogrio
info=pyogrio.read_info(path,layer='monthly')
assert info['features']==len(m)
print(info['features'],info['dtypes'])

