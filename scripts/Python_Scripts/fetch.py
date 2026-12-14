from pathlib import Path
import hashlib,json,urllib.request,shutil
for row in json.loads(Path('Documentation/sources.json').read_text()):
    path=Path('Data/Raw/Natural_Earth')/row['filename']
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path('Temp')/path.name
    if not path.exists():
        with urllib.request.urlopen(row['url']) as src,tmp.open('wb') as dst:shutil.copyfileobj(src,dst)
    with (path if path.exists() else tmp).open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=row['sha256']:raise ValueError('Source changed: '+str(path))
    if not path.exists():tmp.rename(path)

