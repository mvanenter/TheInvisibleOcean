import arcpy as a,json
from pathlib import Path
root=Path.cwd()
out=root/'outputs'
start=__import__('time').time()
import time
def audit(f):
    q=a.mp.ArcGISProject(str(f))
    assert len(q.listMaps())==9 and not q.listBrokenDataSources()
    assert q.listMaps('Seasonal fishing pressure')[0].listLayers('Time slider*')[0].isTimeEnabled
    assert len(q.listLayouts()[0].listElements('MAPFRAME_ELEMENT'))==4
    details={'file':str(f),'layers':{m.name:[{'name':l.name,'source':l.dataSource,'visible':l.visible} for l in m.listLayers() if l.isFeatureLayer] for m in q.listMaps()},'broken':[],'rasters':[l.name for m in q.listMaps() for l in m.listLayers() if l.isRasterLayer],'time_enabled':True,'seconds':time.time()-start}
    Path('Documentation/final_audit.json').write_text(json.dumps(details,indent=2))
    print('PASS',f)

audit(out/'The_Invisible_Ocean.aprx')

