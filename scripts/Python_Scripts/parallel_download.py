import json,hashlib,shutil,zipfile,urllib.request,time,datetime
from pathlib import Path
root=Path('Data/Raw/Global_Fishing_Watch')
meta=json.loads(Path('Documentation/zenodo.json').read_text())
items={i['key']:i for i in meta['files']}
def get(key):
    row=items[key]
    dest=root/key
    tmp=Path('Temp')/(key+'.parallel')
    url=row['links']['self']
    for attempt in range(4):
        try:
            if not dest.exists():
                with urllib.request.urlopen(url,timeout=100) as src,tmp.open('wb') as out:shutil.copyfileobj(src,out,1024**2)
            p=dest if dest.exists() else tmp
            hashes={h:hashlib.file_digest(p.open('rb'),h).hexdigest() for h in ('md5','sha256')}
            assert p.stat().st_size==row['size'] and 'md5:'+hashes['md5']==row['checksum']
            if p==tmp and not dest.exists():tmp.rename(dest)
            if key.endswith('.zip'):
                with zipfile.ZipFile(dest) as z:print(z.namelist()[:3],len(z.namelist()),sum(i.file_size for i in z.infolist()))
            info=dict(name=key,url=url,acquired=datetime.datetime.fromtimestamp(dest.stat().st_mtime).isoformat(),size=row['size'],**hashes)
            print(info,flush=True)
            Path('Logs/'+key+'.json').write_text(json.dumps(info,indent=2))
            break
        except Exception as e:
            print(key,repr(e),flush=True)
            if attempt==3:raise
            time.sleep(3+attempt*5)

from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as pool:list(pool.map(get,[f'fleet-monthly-csvs-10-v3-{y}.zip' for y in (2022,2023)]))
