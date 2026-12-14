"""Geometric support only. No observations or AIS inference."""
import h3,csv
from pyproj import Geod
from Python_Scripts.spatial import local_projection,cell_polygon,conserve
from shapely.geometry import box
geod=Geod(ellps="WGS84")
with open('Results/grid_support.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['lat','lon','resolution','index','source_km2','hex_km2','overlapping_hexes','center_hex_area_fraction'])
    for lat in (0,30,60,80,-45,-70):
        for lon in (-179.9,-135,0,165,179.9):
            src=box(lon,lat,lon+.1,lat+.1)
            proj=local_projection(lon+.05,lat+.05)
            cell=proj(src)
            for r in (3,4,5):
                key=h3.latlng_to_cell(lat+.05,lon+.05,r)
                weights={k:proj(cell_polygon(k)).intersection(cell).area/cell.area for k in h3.grid_disk(key,3)}
                if abs(sum(weights.values())-1)>1e-5:raise ValueError((key,sum(weights.values())))
                out.writerow([lat,lon,r,key,abs(geod.geometry_area_perimeter(src)[0])/1e6,h3.cell_area(key,'km^2'),sum(v>1e-8 for v in weights.values()),weights[key]])
import pandas as pd
t=pd.read_csv('Results/grid_support.csv')
print(t.groupby('resolution').agg({'hex_km2':['min','max'],'center_hex_area_fraction':'mean','overlapping_hexes':'max'}).to_string())

