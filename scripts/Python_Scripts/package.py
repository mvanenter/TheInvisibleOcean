from pathlib import Path
import zipfile,hashlib
target=Path('outputs/The_Invisible_Ocean_Original_Codex_Source.zip')
files=['.gitignore','README.md','run.ps1','requirements.txt','Configuration/template.json','Prompts/brief.txt','Documentation/Methods.md','Documentation/Validation.md','Documentation/Public.md','Documentation/audit.json','Documentation/sources.json','Results/grid_support.csv','outputs/Preview.png','WebApp/index.html','WebApp/land.json','WebApp/leaflet.css','WebApp/leaflet.js','WebApp/LICENSE','WebApp/serve.ps1','Logs/tests.txt','Logs/scale.txt','Logs/natural.txt']
files+=['Python_Scripts/'+n+'.py' for n in ('atlas','context','fetch','overlay','package','pipeline','spatial','support')]
files+=['Tests/browser.py','Tests/test_research.py']
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for name in files:z.write(name,name)
    z.writestr('WebApp/manifest.js','const atlas={}\n')
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)+1
    for name in files:assert z.read(name)==Path(name).read_bytes()
    print(len(z.namelist()),'verified entries')
with target.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
target.with_suffix('.zip.sha256').write_text(digest+'  '+target.name+'\n')
print(target.resolve(),target.stat().st_size,digest)

