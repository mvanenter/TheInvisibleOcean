from pathlib import Path
import arcpy as a,json,shutil,hashlib,time,os
start=time.time()
root=Path.cwd()
out=root/'outputs'
src=out/'The_Invisible_Ocean.aprx'
p=a.mp.ArcGISProject(str(src))
a.env.overwriteOutput=True
a.env.scratchWorkspace=str(out/'Ocean.gdb')
m=p.listMaps('Maritime boundary gradients')[0]
for l in m.listLayers('Pending*'):m.removeLayer(l)
m.name='Maritime boundaries | EEZ v12'
source=json.loads(Path('Documentation/eez_source.json').read_text())
def add(m,path,title,color,visible,poly=False):
    a.env.workspace=str(path)
    name=a.ListFeatureClasses()[0]
    l=m.addDataFromPath(str(path/name))
    l.name=title
    l.visible=visible
    s=l.symbology
    sym=s.renderer.symbol
    if poly:
        sym.color={'RGB':color+[15]}
        sym.outlineColor={'RGB':color+[50]}
        sym.outlineWidth=.25
    else:
        sym.color={'RGB':color+[85]}
        sym.size=.45
        l.definitionQuery="LINE_TYPE NOT IN ('Straight baseline','Archipelagic baseline','Normal baseline (official)','Connection line')"
    l.symbology=s
    l.saveACopy(str(root/'GIS_Ready/Layer_Files'/(path.stem+'.lyrx')))
    print(name,title,a.management.GetCount(str(path/name))[0],flush=True)
    return l
for entry in source['layers']:
    raw=root/entry['file']
    dest=root/'GIS_Ready/Vectors'/raw.name
    if not dest.exists():shutil.copyfile(raw,dest)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==entry['sha256']
    if entry['type']=='MultiPolygon':polys=dest
    else:lines=dest
add(m,root/'GIS_Ready/Vectors/high_seas.gpkg','World High Seas v2 | VLIZ 2024',[18,63,89],True,True)
add(m,polys,'World EEZ v12 | Joint and disputed polygons retained',[0,166,178],True,True)
reference=p.listMaps('Global H3 fishing intensity')[0]
eff=reference.listLayers('2024*')[0]
m.addLayer(eff,'TOP')[0].visible=False
add(m,lines,'Maritime limits | VLIZ 2023 | non-baseline lines',[143,180,188],True)
add(reference,lines,'Maritime limits | VLIZ v12',[143,180,188],False)
m.exportToMAPX(str(root/'Cartography/phase2_7.mapx'))
reference.exportToMAPX(str(root/'Cartography/phase2_2.mapx'))
proposed=out/'Ocean_with_limits.aprx'
p.saveACopy(str(proposed))
def audit(f):
    q=a.mp.ArcGISProject(str(f))
    assert len(q.listMaps())==9 and not q.listBrokenDataSources()
    assert q.listMaps('Seasonal fishing pressure')[0].listLayers('Time slider*')[0].isTimeEnabled
    assert len(q.listLayouts()[0].listElements('MAPFRAME_ELEMENT'))==4
    details={'file':str(f),'layers':{m.name:[{'name':l.name,'source':l.dataSource,'visible':l.visible} for l in m.listLayers() if l.isFeatureLayer] for m in q.listMaps()},'broken':[],'rasters':[l.name for m in q.listMaps() for l in m.listLayers() if l.isRasterLayer],'time_enabled':True,'seconds':time.time()-start}
    Path('Documentation/final_audit.json').write_text(json.dumps(details,indent=2))
    print('PASS',f)
audit(proposed)

