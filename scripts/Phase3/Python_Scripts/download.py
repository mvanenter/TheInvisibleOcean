from pathlib import Path as P
import os,sys,json,gzip,hashlib,time,datetime,traceback
base=P('Phase3').resolve()
private=base/'Temp'/'ee-private'
for key in ('HOME','USERPROFILE','CLOUDSDK_CONFIG'):os.environ[key]=str(private)
import ee
ee.Initialize(project=(private/'project.txt').read_text().strip())
def fetch(date):
    target=base/'Data'/'Restricted'/date
    target.mkdir(exist_ok=True,parents=True)
    name='WCMC/WDPA/'+date+'/polygons'
    meta=json.loads((base/'Logs'/f'metadata_{date}.json').read_text())
    expected=sum(meta['marine'][k] for k in ('1','2'))
    token=None
    seen=[]
    info=[]
    start=time.monotonic()
    page=0
    while True:
        f=target/f'{page:04}.json.gz'
        state=private/f'{date}_{page}.state'
        if f.exists() and state.exists():
            with gzip.open(f,'rt',encoding='utf8') as stream:data=json.load(stream)
            token=state.read_text()
        else:
            for attempt in range(5):
                try:
                    opts={'assetId':name,'filter':'MARINE = "1" OR MARINE = "2"','pageSize':250}
                    if token:opts['pageToken']=token
                    response=ee.data.listFeatures(opts)
                    break
                except Exception as e:
                    print(date,page,type(e).__name__,str(e).split('https:')[0][:180],flush=True)
                    if attempt==4 or 'invalid' in str(e).lower():raise
                    time.sleep(5*(attempt+1))
            data=response['features']
            token=response.get('nextPageToken','')
            if page==0:print(date,len(data),data[0].keys(),data[0]['properties'].keys(),flush=True)
            assert all(str(x['properties']['MARINE']) in ('1','2') for x in data)
            with gzip.open(f,'wt',encoding='utf8',compresslevel=2) as stream:stream.write(json.dumps(data,separators=(',',':'),ensure_ascii=False))
            state.write_text(token)
        for x in data:
            assert 'geometry' in x
            seen.append(x['properties'].get('WDPA_PID'))
        info.append({'file':f.name,'features':len(data),'bytes':f.stat().st_size,'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest()})
        print(date,page,len(seen),f.stat().st_size,round(time.monotonic()-start,1),flush=True)
        page+=1
        if not token:break
    assert len(seen)==expected,(len(seen),expected)
    (target/'manifest.json').write_text(json.dumps(dict(asset=name,records=expected,acquired=datetime.datetime.now().astimezone().isoformat(),files=info),indent=2))
    print('PASS',date,len(seen),len(set(seen)))
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as pool:list(pool.map(fetch,sys.argv[1:] or ['202412','202312']))

