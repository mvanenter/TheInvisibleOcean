from pathlib import Path
from shutil import copyfile
import json,os
out=Path('outputs')
main=out/'The_Invisible_Ocean.aprx'
backup=out/'Before_limits.aprx'
ready=out/'Ocean_with_limits.aprx'
if not backup.exists():copyfile(main,backup)
if main.read_bytes()==backup.read_bytes():
    tmp=out/'Verified_copy.aprx'
    copyfile(ready,tmp)
    assert tmp.read_bytes()==ready.read_bytes()
    os.replace(tmp,main)
assert main.read_bytes()==ready.read_bytes(),'Primary file changed or locked. Open Ocean_with_limits.aprx instead.'
print('Verified copy',main)

