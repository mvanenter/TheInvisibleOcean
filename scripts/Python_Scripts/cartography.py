from pathlib import Path
import arcpy as a, json,csv,time,shutil,math
start=time.time()
root=Path.cwd()
out=root/'outputs'
db=out/'Ocean.gdb'
a.env.workspace=a.env.scratchWorkspace=str(db)
a.env.overwriteOutput=True
src=out/'The_Invisible_Ocean.aprx'
backup=out/'Context_initial.aprx'
if not backup.exists():shutil.copy2(src,backup)
if not (out/'Preview_initial.png').exists():shutil.copy2(out/'Preview.png',out/'Preview_initial.png')
p=a.mp.ArcGISProject(str(backup))
target=str(db/'Fishing2024')
gpkg=str(root/'GIS_Ready/Vectors/Effort.gpkg')
if not a.Exists(target) or '--refresh' in __import__('sys').argv:
    a.env.workspace=gpkg
    layer=a.ListFeatureClasses()[0]
    print(layer,flush=True)
    a.management.CopyFeatures(layer,target)
    a.env.workspace=str(db)
meta=json.loads((root/'WebApp/local/atlas.json').read_text())
assert int(a.management.GetCount(target)[0])==meta['n']
print('Copied',time.time()-start,flush=True)
def read(name):
    with open(root/f'Results/{name}.csv') as f:return list(csv.DictReader(f))
annual=read('annual')
seasons=[x for x in read('season') if x['sy']=='2024']
half=read('concentration')[0]
for name,alias in dict(h3_id='H3 resolution 4 identifier',hours='2024 apparent fishing hours',density='2024 apparent fishing hours per square kilometre',km2='Whole hexagon area (km²)',observed_months='Months with observations',gear='Leading gear by apparent hours',d_q='Density Gi* adjusted p value',delta='Change in hours from 2022 to 2024',pct='Change from 2022 to 2024 (%)',top_months='Months in upper density decile',hot='Significant high density, q ≤ 0.05').items():
    a.management.AlterField(target,name,new_field_alias=alias)
for old in p.listLayouts():p.deleteItem(old)
titles=["Global apparent fishing effort","Global H3 fishing intensity","Seasonal fishing pressure","Statistically significant fishing hotspots","Marine protected areas","Fishing effort within protected areas","Maritime boundary gradients","Regional hotspot investigations","Interannual fishing effort change"]
maps=[p.listMaps(t)[0] for t in titles]
def rgb(h):return {'RGB':[int(h[i:i+2],16) for i in (0,2,4)]+[100]}
palette=['125073','00A6B2','42E8DC','FF9854','FF6347']
def thematic(i,field,title,limits,colors=palette,where='hours > 0',show=True):
    m=maps[i]
    l=m.addDataFromPath(target)
    l.name=title
    l.definitionQuery=where
    l.visible=show
    s=l.symbology
    s.updateRenderer('GraduatedColorsRenderer')
    r=s.renderer
    r.classificationField=field
    r.classificationMethod='EqualInterval'
    r.breakCount=len(limits)
    l.symbology=s
    s=l.symbology
    r=s.renderer
    print(field,'breaks',len(r.classBreaks),flush=True)
    mx=max(v for v, in a.da.SearchCursor(l,[field]) if v is not None)
    br=r.classBreaks
    assert len(br)==len(limits)
    for j in range(len(limits)):
        b=br[j]
        b.upperBound=mx if j==len(limits)-1 else limits[j]
        b.label=('≤ '+str(limits[j])) if j==0 else ('> '+str(limits[j-1]) if j==len(limits)-1 else f'{limits[j-1]} – {limits[j]}')
        b.symbol.color=rgb(colors[j])
        b.symbol.outlineColor={'RGB':[0,0,0,0]}
        b.symbol.outlineWidth=0
    l.symbology=s
    assert len(l.symbology.renderer.classBreaks)==5
    l.saveACopy(str(root/'GIS_Ready/Layer_Files'/f'{i+1}_{field}.lyrx'))
    print(title,mx,[b.upperBound for b in l.symbology.renderer.classBreaks],flush=True)
    return l
for i in (0,1,2,3,7,8):
    for l in maps[i].listLayers('Pending*'):maps[i].removeLayer(l)
thematic(0,'hours','2024  |  Apparent fishing hours',[100,1000,10000,50000,None])
thematic(1,'density','2024  |  Hours per km²',[.1,1,10,50,None])
for k in ['SON','JJA','MAM','DJF']:
    thematic(2,k,k+' 2024  |  Hours per km²',[.025,.25,2.5,12.5,None],where=f'{k} > 0',show=k=='DJF')
thematic(3,'density','Significant high density  |  Gi* q ≤ 0.05',[.1,1,10,50,None],where='hot = 1')
thematic(7,'density','Regional intensity  |  Hours per km²',[.1,1,10,50,None])
thematic(8,'delta_km','2024 minus 2022  |  Change in hours per km²',[-5,-.5,.5,5,None],['5663D4','87BCF8','617D82','FF9854','FF6347'],where='delta_km IS NOT NULL')
sr=a.SpatialReference(8857)
def focus(cam,place,scale):
    point=a.PointGeometry(a.Point(place['lon'],place['lat']),a.SpatialReference(4326)).projectAs(sr).firstPoint
    cam.X=point.X
    cam.Y=point.Y
    cam.scale=scale
for i,m in enumerate(maps):
    cam=m.defaultCamera
    cam.X=0
    cam.Y=0
    cam.scale=145000000
    if i==7:focus(cam,meta['places'][0],6000000)
    m.defaultCamera=cam
    m.exportToMAPX(str(root/'Cartography'/f'phase2_{i+1}.mapx'))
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

note(19,566,'MARINE ATLAS     /     01                                      AIS     •     2022 — 2024                                      GLOBAL EDITION',14,'42E8DC')
note(18,528,'THE INVISIBLE OCEAN',76)
note(20,509,'Mapping the global footprint of industrial fishing',25)
note(20,485,'01    /    APPARENT FISHING INTENSITY                                            2024     •     H3 RESOLUTION 4',16,'42E8DC')
def frame(i,x,y,w,h,name,reg=None):
    f=layout.createMapFrame(shape(x,y,w,h,reg is not None),maps[i],name)
    if reg is None:
        f.camera.setExtent(f.getLayerExtent(maps[i].listLayers('Ocean background')[0],False,False))
        f.camera.scale*=1.02
    else:focus(f.camera,reg,8500000)
    d=f.getDefinition('V3')
    border=d.graphicFrame.borderSymbol.symbol.symbolLayers[0]
    border.width=0 if reg is None else 1
    border.color.values=rgb('617D82')['RGB']
    f.setDefinition(d)
frame(1,8,277,404,203,'Global apparent fishing intensity')
note(20,264,'HOURS / km²',13)
for j,(c,v) in enumerate(zip(palette,['0 – 0.1','0.1 – 1','1 – 10','10 – 50','> 50'])):
    x=80+62*j
    color(p.createGraphicElement(layout,shape(x,264,13,5),name='Class '+str(j+1)),c)
    note(x+16,263,v,13)
year=float(annual[-1]['hours'])
change=100*(year/float(annual[0]['hours'])-1)
note(20,235,f"{year/1e6:.2f} million hours",30)
note(213,235,f"{change:+.1f}% since 2022",30,'FF9854')
note(20,220,f"Half of 2024 effort falls in {float(half['observed_area_pct']):.2f}% of observed hexagon area when ranked by intensity.",16)
note(20,200,'02    /    REGIONAL CONCENTRATIONS                                          Annual hours per km²   •   same colour scale',15,'42E8DC')
for j,reg in enumerate(meta['places'][:3]):
    x=22+134*j
    frame(7,x,87,102,102,'Regional detail '+str(j+1),reg)
    note(x+24,77,reg['name'],14)
note(20,57,'03    /    SEASONS',14,'42E8DC')
for j,s in enumerate(seasons):
    x=88+j*78
    note(x,57,s['season']+'    '+format(float(s['hours_day'])/1000,'.0f')+'k h/day',13)
    color(p.createGraphicElement(layout,shape(x,51,62*float(s['hours_day'])/max(float(r['hours_day']) for r in seasons),2),name=s['season']), '00A6B2')
note(20,37,'December joins the following year. Blank areas include zero and unobserved cells. Areas include land within coastal cells.',12)
note(20,27,'AIS reception varies and 2024 classifications are provisional. Apparent effort does not establish catch or legality.',12)
note(20,14,'Global Fishing Watch (2025) v3   •   doi:10.5281/zenodo.14982712   •   CC BY-NC 4.0     /     Natural Earth     /     Equal Earth',11,'42E8DC')
layout.exportToPAGX(str(root/'Cartography/Ocean_2024.pagx'))
dest=out/'The_Invisible_Ocean_2024.aprx'
p.saveACopy(str(dest))
q=a.mp.ArcGISProject(str(dest))
audit=dict(license=a.ProductInfo(),version=a.GetInstallInfo()['Version'],broken=[l.name for l in q.listBrokenDataSources()],layers={m.name:[dict(name=l.name,path=l.dataSource,visible=l.visible) for l in m.listLayers() if l.isFeatureLayer] for m in q.listMaps()},rasters=a.ListRasters(),frames=[e.name for e in q.listLayouts()[0].listElements('MAPFRAME_ELEMENT')])
assert not audit['broken'] and len(audit['frames'])==4
(root/'Documentation/audit_phase2.json').write_text(json.dumps(audit,indent=2))
print('Saved',time.time()-start,flush=True)
layout.exportToPNG(str(out/'Preview_2024.png'),120)
print('Rendered',time.time()-start,flush=True)

