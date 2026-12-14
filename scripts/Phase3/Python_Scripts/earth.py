"""Interactive local sign-in and metadata checks only. Exports require a separate terms review."""
import os,sys,json,pathlib
P=pathlib.Path
base=P(__file__).resolve().parents[1]
private=base/'Temp'/'ee-private'
private.mkdir(exist_ok=True)
for key in ('HOME','USERPROFILE','CLOUDSDK_CONFIG'):os.environ[key]=str(private)
os.environ['TEMP']=os.environ['TMP']=str(base/'Temp')
import ee
assert pathlib.Path(ee.oauth.get_credentials_path()).resolve().is_relative_to(private)
if len(sys.argv)<2:sys.exit('Supply the registered Cloud project ID as argument.')
project=sys.argv[1]
if '--sign-in' in sys.argv:ee.Authenticate(auth_mode='localhost',scopes=['https://www.googleapis.com/auth/earthengine.readonly'])
ee.Initialize(project=project)
(private/'project.txt').write_text(project)
for date in ('202412','202312','202212'):
    name='WCMC/WDPA/'+date+'/polygons'
    try:
        fc=ee.FeatureCollection(name)
        result={'id':name,'size':fc.size().getInfo(),'fields':fc.first().propertyNames().getInfo(),'marine':fc.aggregate_histogram('MARINE').getInfo(),'status':fc.aggregate_histogram('STATUS').getInfo()}
        print(result)
        (base/'Logs'/('metadata_'+date+'.json')).write_text(json.dumps(result,indent=2))
    except Exception as exc:print(name,type(exc).__name__,str(exc)[:300])

