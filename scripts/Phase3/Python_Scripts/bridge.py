from pathlib import Path
import geopandas as gp,pyogrio
p=Path('Phase3/GIS_Ready/Private')
for name in ['protection','parcels']:
    count=pyogrio.read_info(p/(name+'.gpkg'))['features']
    target=p/'DisplayPA.gdb'
    if target.exists() and name in pyogrio.list_layers(target)[:,0]:continue
    g=gp.read_file(p/(name+'.gpkg'))
    assert len(g)==count
    g.geometry=g.make_valid(method='structure',keep_collapsed=False)
    print(name,g.geom_type.value_counts(),g.is_empty.sum(),flush=True)
    g.to_file(target,layer=name,driver='OpenFileGDB',geometry_type='MultiPolygon',promote_to_multi=True,index=False)
    assert pyogrio.read_info(target,layer=name)['features']==count
