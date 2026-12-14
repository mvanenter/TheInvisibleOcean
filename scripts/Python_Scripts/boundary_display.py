from pathlib import Path
import json,geopandas as gp
layers=json.loads(Path('Documentation/eez_source.json').read_text())['layers']
f=next(r['file'] for r in layers if r['type']=='MultiLineString')
d=gp.read_file(f)
print(d.LINE_TYPE.value_counts())
d=d[~d.LINE_TYPE.str.lower().str.contains('baseline|connection')][['LINE_TYPE','geometry']].copy()
d.geometry=d.geometry.simplify(.025)
d.to_file('WebApp/local/limits.json',driver='GeoJSON',COORDINATE_PRECISION=4,index=False)
print('shown',len(d))

