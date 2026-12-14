import arcpy as a,json
from pathlib import Path
root=Path.cwd()
a.env.overwriteOutput=True
out=root/'outputs'
db=out/'Ocean.gdb'
if not db.exists(): a.management.CreateFileGDB(str(out),db.name)
a.env.workspace=a.env.scratchWorkspace=str(db)
p=a.mp.ArcGISProject(r'C:/Program Files/ArcGIS/Pro/Resources/ArcToolBox/Services/routingservices/data/Blank.aprx')
p.homeFolder=str(out)
p.defaultGeodatabase=str(db)
for m in p.listMaps(): p.deleteItem(m)
for f in Path('GIS_Ready/Vectors').glob('*.shp'):
    if not a.Exists(str(db/f.stem)): a.management.CopyFeatures(str(f.resolve()),str(db/f.stem))
titles=['Global apparent fishing effort','Global H3 fishing intensity','Seasonal fishing pressure','Statistically significant fishing hotspots','Marine protected areas','Fishing effort within protected areas','Maritime boundary gradients','Regional hotspot investigations','Interannual fishing effort change']
maps=[]
def rgb(h):
    return {'RGB':[int(h[i:i+2],16) for i in (0,2,4)]+[100]}
for i,title in enumerate(titles):
    m=p.createMap(title,'MAP')
    for l in m.listLayers(): m.removeLayer(l)
    m.spatialReference=a.SpatialReference(8857)
    for key,label,c in [('ocean','Ocean background','04131F'),('v50m_land','Land · Natural Earth 1:50m','243A3D'),('v10m_coastline','Coastline · Natural Earth 1:10m','617D82')]:
        l=m.addDataFromPath(str(db/key))
        l.name=label
        s=l.symbology
        sym=s.renderer.symbol
        sym.color=rgb(c)
        if key.endswith('coastline'):
            sym.size=.25
            l.visible=False
        else:
            sym.outlineWidth=0
        l.symbology=s
        if i==0:l.saveACopy(str(root/'GIS_Ready/Layer_Files'/f'{key}.lyrx'))
    m.createGroupLayer('Pending observations | '+title)
    m.exportToMAPX(str(root/'Cartography'/f'{i+1}.mapx'))
    maps.append(m)
p.saveACopy(str(root/'Temp/context.aprx'))
layout=p.createLayout(420,594,'MILLIMETER','Ocean atlas | A2')
def shape(x,y,w,h,circle=False):
    import math
    pts=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
    if circle: pts=[(x+w/2*(1+math.cos(t*math.pi/90)),y+h/2*(1+math.sin(t*math.pi/90))) for t in range(181)]
    return a.Polygon(a.Array([a.Point(*q) for q in pts]))
bg=p.createGraphicElement(layout,shape(0,0,420,594),name='Midnight')
def color(el,h,txt=False):
    d=el.getDefinition('V3')
    s=d.graphic.symbol.symbol
    if txt:s=s.symbol
    for layer in s.symbolLayers:layer.color.values=rgb(h)['RGB']
    el.setDefinition(d)
color(bg,'04131F')
def note(x,y,t,size=12,c='F2EEE3'):
    e=p.createTextElement(layout,a.Point(x,y),'POINT',t,size,'Arial','Regular',name=t[:40])
    color(e,c,True)
note(20,565,'MARINE ATLAS     /     01                                      AIS     •     2022 — 2024                                      CONTEXT PROOF',14,'42E8DC')
note(19,527,'THE INVISIBLE OCEAN',76)
note(21,508,'Mapping the global footprint of industrial fishing',25)
note(21,483,'01    /    GLOBAL INTENSITY                                          Apparent fishing hours per km²     •     awaiting observations',15,'42E8DC')
for i,x,y,w,h in [(1,10,270,400,205),(2,24,116,105,105),(5,157,116,105,105),(6,290,116,105,105)]:
    frame=layout.createMapFrame(shape(x,y,w,h,i!=1),maps[i],titles[i])
    frame.camera.setExtent(frame.getLayerExtent(maps[i].listLayers('Ocean background')[0],False,False))
    frame.camera.scale*=1.03
    d=frame.getDefinition('V3')
    d.graphicFrame.borderSymbol.symbol.symbolLayers[0].width=0
    frame.setDefinition(d)
    if i!=1:note(x,231,{2:'02    SEASONS',5:'03    PROTECTION',6:'04    BOUNDARIES'}[i],16,'42E8DC')
note(21,82,'RESEARCH IN PROGRESS     /     Regional frames show global context until sites are selected from results.',15,'FF9854')
note(21,60,'No fishing observations shown. Blank water does not indicate zero effort. AIS coverage varies in space and time.',14)
note(21,44,'Apparent effort does not measure catch, ecological damage or legality. Protection rules vary by site.',14)
note(21,21,'Natural Earth    /    Equal Earth    /    EPSG 8857                                           Independent, non-commercial research',12,'42E8DC')
layout.exportToPAGX(str(root/'Cartography/Ocean.pagx'))
layout.exportToPNG(str(out/'Preview.png'),96)
dest=str(out/'The_Invisible_Ocean.aprx')
p.saveACopy(dest)
q=a.mp.ArcGISProject(dest)
audit=dict(version=a.GetInstallInfo()['Version'],license=a.ProductInfo(),broken=[l.name for l in q.listBrokenDataSources()],rasters=a.ListRasters(),layers={m.name:[l.dataSource for l in m.listLayers() if l.isFeatureLayer] for m in q.listMaps()})
Path('Documentation/audit.json').write_text(json.dumps(audit,indent=2))
assert not audit['broken'] and len(audit['layers'])==9

