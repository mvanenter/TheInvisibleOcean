"""Create a data-free supplement to the archived Phase 2 source."""
from pathlib import Path as P
import zipfile,hashlib
base=P('Phase3')
dest=base/'outputs'/'The_Invisible_Ocean_Original_Codex_Source.zip'
files=[P('run.ps1'),base/'env.ps1',base/'requirements.txt',base/'Documentation/Public.md',base/'Documentation/Reproduce.md']
for d in ('Python_Scripts','Tests'):
    files+=sorted((base/d).glob('*.py'))
files=[f for f in files if f.name!='cache_sensitivity.py']
files+=[P('WebApp')/n for n in ['index.html','leaflet.css','leaflet.js','LICENSE','serve.ps1']]
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files:z.write(f,f.as_posix())
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)
    for f in files:assert z.read(f.as_posix())==f.read_bytes()
digest=hashlib.sha256(dest.read_bytes()).hexdigest()
dest.with_suffix('.zip.sha256').write_text(digest+'  '+dest.name+'\n')
(base/'Documentation/archive_inventory.txt').write_text('\n'.join(f.as_posix() for f in files))
print('CRC and source equality verified',len(files),dest.resolve(),digest)
