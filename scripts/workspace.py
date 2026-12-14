"""Create an independent analysis tree only in a new directory."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]).resolve()
src=Path(__file__).resolve().parent
if root.is_relative_to(src.parent):raise ValueError("Use a path outside the release")
root.mkdir(parents=True,exist_ok=False)
for part in ['Data/Raw/Global_Fishing_Watch','Data/Processed/v3/h3','Temp','Documentation','Logs','Results','Charts','GIS_Ready/Vectors','WebApp/local']:
 (root/part).mkdir(parents=True,exist_ok=True)
shutil.copytree(src/'Python_Scripts',root/'Python_Scripts')
shutil.copyfile(src.parent/'configuration/zenodo.json',root/'Documentation/zenodo.json')
print(root)
