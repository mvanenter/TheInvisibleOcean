from pathlib import Path as P
import arcpy as ar,json,csv,time,math,sys,os
start=time.time()
root=P.cwd()/'Phase3'
out=root/'outputs'
reports=root/'Results/Restricted'
gis=root/'GIS_Ready/Private'
db=out/'Phase3.gdb'
ar.env.overwriteOutput=True
if not db.exists():ar.management.CreateFileGDB(str(out),db.name)
ar.env.scratchWorkspace=str(db)
def read(name):
    with (reports/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def rgb(h):return {'RGB':[int(h[i:i+2],16) for i in (0,2,4)]+[100]}
def load(name):
    target=str(db/name)
    if name in ('protection','parcels'):
        src=str(gis/'DisplayPA.gdb'/name)
        count=int(ar.management.GetCount(src)[0])
        if not ar.Exists(target) or int(ar.management.GetCount(target)[0])!=count:
            ar.management.CopyFeatures(src,target)
        assert int(ar.management.GetCount(target)[0])==count
    elif not ar.Exists(target):
        ar.env.workspace=str(gis/(name+'.gpkg'))
        src=ar.ListFeatureClasses()[0]
        count=int(ar.management.GetCount(src)[0])
        ar.management.CopyFeatures(src,target)
        assert int(ar.management.GetCount(target)[0])==count
    print(name,ar.management.GetCount(target)[0],time.time()-start,flush=True)
    return target
if '--base' in sys.argv:
    for name in ('eez_bands','high_bands'):load(name)
    sys.exit()
a=read('annual_202412')[0]
cases=read('cases')
sea=read('pa_bands')
seasons=read('seasons_202412')
pro=ar.mp.ArcGISProject(str(P.cwd()/'outputs/The_Invisible_Ocean.aprx'))
pro.homeFolder=str(out)
pro.defaultGeodatabase=str(db)
prot=pro.listMaps('Marine protected areas')[0]
expo=pro.listMaps('Fishing effort within protected areas')[0]
mar=pro.listMaps('Maritime boundaries*')[0]
for m in (prot,expo):
    for l in m.listLayers('Pending*'):m.removeLayer(l)
def style(m,fc,title,fill,alpha=100,line=None,width=0,show=True):
    layer=m.addDataFromPath(load(fc))
    layer.name=title
    layer.visible=show
    sym=layer.symbology
    col=rgb(fill);col['RGB'][3]=alpha
    sym.renderer.symbol.color=col
    sym.renderer.symbol.outlineColor=rgb(line) if line else {'RGB':[0,0,0,0]}
    sym.renderer.symbol.outlineWidth=width
    layer.symbology=sym
    return layer
def grade(layer,field,upper,palette):
    sym=layer.symbology
    sym.updateRenderer('GraduatedColorsRenderer')
    sym.renderer.classificationField=field
    sym.renderer.classificationMethod='EqualInterval'
    sym.renderer.breakCount=len(palette)
    layer.symbology=sym
    sym=layer.symbology
    labels=sym.renderer.classBreaks
    assert len(labels)==len(palette)
    for i,b in enumerate(labels):
        b.upperBound=upper[i]
        b.label=('≤ '+str(upper[i])) if i==0 else ('> '+str(upper[i-1]) if i==len(upper)-1 else f'{upper[i-1]} – {upper[i]}')
        b.symbol.color=rgb(palette[i])
        b.symbol.outlineColor={'RGB':[0,0,0,0]}
        b.symbol.outlineWidth=0
    layer.symbology=sym
    return layer
def write(layer,name):
    layer.saveACopy(str(gis/(name+'.lyrx')))
def bands(m,k,title):
    for side,pal in [('outside',['FF6347','FF9854','BC7451','865746','462E2D']),('inside',['42E8DC','00A6B2','077A91','125073','0F2D41'])]:
        l=style(m,k+'_bands',title+' | '+side+' · km','42E8DC',show=False)
        l.definitionQuery="side = '"+side+"'"
        grade(l,'max_km',[10,25,50,100,200],pal)
        write(l,k+'_'+side)
bands(mar,'eez','EEZ limits')
bands(mar,'high','High-seas perimeter')
bands(prot,'pa','Protected boundary')
write(style(prot,'protection','WDPA Dec 2024 | eligible union · display','9E82FA',78),'marine_areas')
sites=style(prot,'parcels','WDPA identifiers | eligible records, split at tile edges','B296FF',35,'E6DAFF',.25,False)
sites.definitionQuery="classification = 'eligible'"
write(sites,'parcels')
for k in ('proposed','unknown'):
    aux=style(prot,'parcels',k.title()+' status | excluded','FF9854',60,show=False)
    aux.definitionQuery="classification = '"+k+"'"
palette=['12617B','00A6B2','42E8DC','FF9854','FF6347']
study=style(expo,'study_tiles','10° summaries | allocated hours','123F59',show=False)
grade(study,'inside',[1000,10000,50000,100000,120000000],palette)
style(expo,'protection','Eligible protected areas · context','7158AC',45)
pressure=style(expo,'exposure','Allocated apparent hours | 0.1° cell','42E8DC')
grade(pressure,'pa_hours',[1,10,100,1000,1e8],palette)
write(pressure,'exposure')
reg=pro.copyItem(expo,'Phase 3 | Regional conservation cases')
for l in reg.listLayers():
    if l.name.startswith('Allocated'):reg.removeLayer(l)
    elif l.name.startswith('Eligible'):reg.removeLayer(l)
cells=style(reg,'case_cells','All recorded effort | marine h/km²','00A6B2')
cells.definitionQuery='hours > 0'
grade(cells,'density',[.1,1,10,50,1e10],palette)
style(reg,'protection','WDPA overlap | lavender','A382FA',42)
for m in [mar,prot,expo,reg]:m.exportToMAPX(str(gis/(m.name.split('|')[0].strip()+'.mapx')))
layout=pro.createLayout(420,594,'MILLIMETER','02 | Conservation and fishing | A2')
def shape(x,y,w,h,circle=False):
    pts=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
    if circle:pts=[(x+w/2*(1+math.cos(t*math.pi/90)),y+h/2*(1+math.sin(t*math.pi/90))) for t in range(181)]
    return ar.Polygon(ar.Array([ar.Point(*q) for q in pts]))
def paint(e,c,txt=False):
    d=e.getDefinition('V3')
    sym=d.graphic.symbol.symbol
    if txt:sym=sym.symbol
    for piece in sym.symbolLayers:piece.color.values=rgb(c)['RGB']
    e.setDefinition(d)
def rect(x,y,w,h,c,name):paint(pro.createGraphicElement(layout,shape(x,y,w,h),name=name),c)
def note(x,y,text,size=12,c='F2EEE3'):
    paint(pro.createTextElement(layout,ar.Point(x,y),'POINT',text,size,'Arial','Regular',name=text[:45]),c,True)
def frame(m,x,y,w,h,name,case=None):
    f=layout.createMapFrame(shape(x,y,w,h,case is not None),m,name)
    if case is None:
        f.camera.setExtent(f.getLayerExtent(m.listLayers('Ocean background')[0],False,False))
        f.camera.scale*=1.02
    else:
        i,j=divmod(int(case['region']),36)
        point=ar.PointGeometry(ar.Point(j*10-175,85-i*10),ar.SpatialReference(4326)).projectAs(ar.SpatialReference(8857)).firstPoint
        f.camera.X=point.X;f.camera.Y=point.Y;f.camera.scale=10000000
    d=f.getDefinition('V3')
    border=d.graphicFrame.borderSymbol.symbol.symbolLayers[0]
    border.width=1 if case else 0
    border.color.values=rgb('617D82')['RGB']
    f.setDefinition(d)
rect(0,0,420,594,'04131F','Ocean')
note(20,572,'02    /    PRIVATE RESEARCH                                   GLOBAL AIS    •    2024                                  CONSERVATION',14,'42E8DC')
note(18,537,'THE INVISIBLE OCEAN',70)
note(20,516,'Where apparent fishing effort overlaps marine protected areas',23)
note(20,486,f"{float(a['inside'])/1e6:.2f} million hours",34)
note(218,486,f"{float(a['inside_pct']):.2f}% of global hours",30,'FF9854')
note(20,471,'Area-weighted estimates using 0.1° source cells and December 2024 protected boundaries',16,'42E8DC')
frame(expo,9,266,402,202,'Global overlap')
note(18,255,'ALLOCATED HOURS / CELL',11)
for j,(c,l) in enumerate(zip(palette,['0–1','1–10','10–100','100–1,000','>1,000'])):
    x=90+j*54
    rect(x,255,10,4,c,'Hours class')
    note(x+12,254,l,11)
note(18,240,'Lavender shows protected areas. Blank cells include unobserved water and recorded zeros.',12)
note(18,218,'REGIONAL VIEWS    /    All apparent effort in hours per marine km²     •     Lavender shows protected areas',14,'42E8DC')
for j,r in enumerate(cases[:4]):
    x=17+j*98
    frame(reg,x,124,89,89,'Case '+str(j+1),r)
    note(x+22,115,r['center'],12)
    note(x+14,106,f"{float(r['inside_pct']):.1f}% overlap in 10° tile",11)
for j,(c,l) in enumerate(zip(palette,['0–0.1','0.1–1','1–10','10–50','>50'])):
    x=92+j*50
    rect(x,95,10,3.5,c,'Regional density')
    note(x+12,94,l,10)
note(18,94,'REGIONAL h / km²',11)
note(18,79,'SEASONAL SHARE',12,'42E8DC')
note(220,79,'BOUNDARY DENSITY     /     h per marine km²',12,'42E8DC')
for j,t in enumerate(seasons):
    x=19+j*47
    note(x,68,t['period']+'   '+format(float(t['inside_pct']),'.2f')+'%',10)
    rect(x,62,39*float(t['inside_pct'])/max(float(u['inside_pct']) for u in seasons),3,'00A6B2','Season '+t['period'])
for j,side in enumerate(['inside','outside']):
    g=[f for f in sea if f['side']==side]
    note(220,68-j*9,f"{side.title()}    10–25 km   {float(g[1]['hours_km2']):.3f}         100–200 km   {float(g[4]['hours_km2']):.3f}",11,'42E8DC' if not j else 'FF9854')
note(18,46,'DJF starts in December 2023. Overlap is retrospective and does not establish whether fishing was allowed or illegal.',11)
note(18,36,'AIS reception varies. Distributing effort uniformly across wet cell area cannot locate individual fishing events.',11)
note(18,24,'UNEP-WCMC and IUCN (2024). Protected Planet, WDPA, December 2024, Cambridge, UK. www.protectedplanet.net',10,'42E8DC')
note(18,15,'Global Fishing Watch (2025) v3   •   doi:10.5281/zenodo.14982712   •   CC BY-NC 4.0    /    Natural Earth    /    Equal Earth',10,'42E8DC')
dest=out/'The_Invisible_Ocean_Phase3.aprx'
layout.exportToPAGX(str(gis/'Conservation_A2.pagx'))
pro.saveACopy(str(dest))
q=ar.mp.ArcGISProject(str(dest))
audit=dict(file=str(dest),broken=[l.name for l in q.listBrokenDataSources()],license=ar.ProductInfo(),maps={m.name:[l.name for l in m.listLayers()] for m in q.listMaps()},layouts={ly.name:len(ly.listElements('MAPFRAME_ELEMENT')) for ly in q.listLayouts()},time_enabled=q.listMaps('Seasonal fishing pressure')[0].listLayers('Time slider*')[0].isTimeEnabled)
(root/'Documentation/arcgis_audit.json').write_text(json.dumps(audit,indent=2))
assert not audit['broken'] and len(audit['maps'])==10 and audit['time_enabled']
layout.exportToPNG(str(out/'Conservation_A2.png'),135)
print('PASS',dest,time.time()-start)

