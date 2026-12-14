from pathlib import Path
import geopandas as gp,shapely as s,json,numpy as np
p=Path('Documentation/high_seas_source.json')
record=json.loads(p.read_text())
src=Path('Data/Raw/Marine_Regions')/record['filename']
d=gp.read_file('zip://'+src.as_posix())
print('raw axis span',d.total_bounds)
if np.allclose(d.total_bounds,[-85.5625,-180,90,180]):
    d.geometry=s.transform(d.geometry,lambda a:a[:,::-1].copy())
    record['normalisation']='Swap WFS 2.0 latitude-longitude EPSG:4326 axis sequence to GIS x,y in derived layer only'
assert d.is_valid.all() and np.allclose(d.total_bounds,[-180,-85.5625,180,90])
assert d.geometry.iloc[0].contains(s.Point(-140,0)) and not d.geometry.iloc[0].contains(s.Point(0,50))
record['normalised_extent']=d.total_bounds.tolist()
record['release']='2024-10-10'
p.write_text(json.dumps(record,indent=2))
print('validated',d.total_bounds)
d.to_file('GIS_Ready/Vectors/high_seas.gpkg',driver='GPKG',layer='high_seas',index=False)

