"""Add the monthly layer, validate time extent, and attach coastal diagnostics."""
import arcpy as a, pathlib,json,time,math,csv
from pathlib import Path
start=time.time()
root=Path.cwd()
out=root/'outputs'
db=out/'Ocean.gdb'
a.env.scratchWorkspace=str(db)
a.env.overwriteOutput=True
gdb=str(db/'Fishing2024')
gpkg=str(root/'GIS_Ready/Vectors/Monthly2024.gpkg')
target=str(db/'Monthly2024')
a.env.workspace=gpkg
layer=a.ListFeatureClasses()[0]
if not a.Exists(target):a.management.CopyFeatures(layer,target)
a.env.workspace=str(db)
print('Copied monthly',time.time()-start,flush=True)
with open('Results/monthly.csv') as f:monthly={d['period']:d for d in csv.DictReader(f) if d['period'].startswith('2024')}
assert int(a.management.GetCount(target)[0])==sum(int(d['observed']) for d in monthly.values())
print([(f.name,f.type) for f in a.ListFields(target)],flush=True)
with open('Results/coastal.csv') as f:
    wet={i['h3_id']:(float(i['water_share']),float(i['wet_km2']),float(i['wet_density']) if i['wet_density'] else None,i['coast_flag']) for i in csv.DictReader(f)}
fields=['water_pct','wet_km2','wet_dens','wet_flag']
if not any(f.name=='water_pct' for f in a.ListFields(gdb)):
    a.management.AddFields(gdb,[['water_pct','DOUBLE','Estimated water (%)'],['wet_km2','DOUBLE','Estimated water area (km²)'],['wet_dens','DOUBLE','Hours per water km² (water >=25%)'],['wet_flag','TEXT','Natural Earth coastal screen',30]])
    with a.da.UpdateCursor(gdb,['h3_id']+fields) as cur:
        for r in cur:
            share,area,dens,flag=wet[r[0]]
            cur.updateRow([r[0],100*share,area,dens,flag])
with a.da.SearchCursor(gdb,['h3_id','hours','gear','hot','water_pct']) as cur:
    data=list(cur)
assert len(data)==len(wet) and all(r[4] is not None and (r[1]>0)==(r[2]!='none') for r in data)
model=json.loads(Path('WebApp/local/atlas.json').read_text())
assert math.isclose(math.fsum(r[1] for r in data),model['annual'],rel_tol=1e-10) and sum(r[3] for r in data)==model['hot']
p=a.mp.ArcGISProject(str(out/'The_Invisible_Ocean_2024.aprx'))
m=p.listMaps('Seasonal fishing pressure')[0]
l=m.addDataFromPath(target)
l.name='Time slider  |  Monthly hours per km²  |  2024'
l.definitionQuery='hours > 0'
l.enableTime('month_utc')
print(l.isTimeEnabled,l.time.startTimeField,flush=True)
s=l.symbology
s.updateRenderer('GraduatedColorsRenderer')
s.renderer.classificationField='density'
s.renderer.classificationMethod='EqualInterval'
s.renderer.breakCount=5
l.symbology=s
s=l.symbology
for b,h,color in zip(s.renderer.classBreaks,[.01,.1,1,5,1000],['125073','00A6B2','42E8DC','FF9854','FF6347']):
    b.upperBound=h
    b.label='≤ '+str(h) if h<1000 else '> 5'
    b.symbol.color={'RGB':[int(color[i:i+2],16) for i in (0,2,4)]+[100]}
    b.symbol.outlineColor={'RGB':[0,0,0,0]}
    b.symbol.outlineWidth=0
l.symbology=s
l.visible=False
l.saveACopy(str(root/'GIS_Ready/Layer_Files/Monthly2024.lyrx'))
m.exportToMAPX(str(root/'Cartography/phase2_3.mapx'))
dest=out/'The_Invisible_Ocean.aprx'
# Preserve any manual edits to the original.
if dest.read_bytes()!=(out/'Context_initial.aprx').read_bytes():
    dest=out/'The_Invisible_Ocean_Time.aprx'
p.saveACopy(str(dest))
q=a.mp.ArcGISProject(str(dest))
t=q.listMaps('Seasonal fishing pressure')[0].listLayers('Time slider*')[0]
assert t.isTimeEnabled and not q.listBrokenDataSources()
audit={'file':str(dest),'feature_count':len(data),'monthly_count':int(a.management.GetCount(target)[0]),'time_enabled':t.isTimeEnabled,'time_field':t.time.startTimeField,'broken':[],'seconds':time.time()-start,'layers':{m.name:[l.name for l in m.listLayers()] for m in q.listMaps()}}
Path('Documentation/time_audit.json').write_text(json.dumps(audit,indent=2))
print(audit,flush=True)

