"""Private source handover, no raw observations, personal prompts, credentials or local web data."""
from pathlib import Path as P
import zipfile,hashlib
target=P('outputs/The_Invisible_Ocean_Original_Codex_Source.zip')
files=['README.md','.gitignore','requirements.txt','run.ps1','Configuration/template.json']
files+=['Documentation/'+s for s in ('Phase2.md','Public.md','Boundary_access.md','Reproduce.md','Initial_README.md','Methods.md','Validation.md','sources.json','gfw_manifest.csv','zenodo.json','audit_phase2.json','time_audit.json','world.png','detail.png','regional.png')]
files+=[str(f) for f in P('Documentation').glob('*_source.json')]
files+=['WebApp/'+s for s in ('index.html','leaflet.css','leaflet.js','LICENSE','land.json','serve.ps1')]
files+=[str(f) for d in ('Python_Scripts','Tests') for f in P(d).glob('*.py')]
files+=[str(f) for f in P('Charts').glob('*') if f.stem in ['annual','monthly','seasonal','gear','regional','concentration'] and f.suffix in ['.png','.svg']]
files+=['Results/'+s+'.csv' for s in ('validation','independent','annual','monthly','quarter','season','gear','allocation','concentration','grid_counts','grid_support')]
files+=['outputs/Preview_2024.png','Logs/phase2_tests.log','Logs/report2.log','Logs/sensitivity.log']
files+=[str(f) for f in P('Documentation').glob('wfs.xml')]
files+=['Documentation/final_audit.json','Results/jurisdiction_screen.csv','Logs/final_tests.log','Logs/zones2.log','Logs/axis.log','Logs/final_audit.log','Logs/browser_limits.log']
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files:z.write(f)
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==len(files)
    for name in z.namelist():
        assert not name.startswith(('Data/','WebApp/local/','Temp/','.venv/','Prompts/'))
        assert z.read(name)==P(name).read_bytes()
digest=hashlib.file_digest(target.open('rb'),'sha256').hexdigest()
target.with_suffix('.zip.sha256').write_text(digest+'  '+target.name+'\n')
print(target,len(files),target.stat().st_size,digest)

