from pathlib import Path
import zipfile,hashlib,json,datetime
import geopandas as g
from shapely.geometry import box
sources=[]
for url in dict.fromkeys(Path("Logs/natural.txt").read_text().splitlines()):
    f=Path("Data/Raw/Natural_Earth")/url.split("/")[-1]
    name=f.stem[3:]
    with zipfile.ZipFile(f) as z:
        assert z.testzip() is None
        version=next((z.read(n).decode().strip() for n in z.namelist() if 'VERSION' in n),'unknown')
    df=g.read_file("zip://"+f.as_posix())
    assert df.crs.to_epsg()==4326
    sources.append(dict(provider="Natural Earth",filename=f.name,url=url,version=version,release="day unconfirmed",acquired=datetime.datetime.fromtimestamp(f.stat().st_mtime).isoformat(),sha256=hashlib.file_digest(f.open("rb"),"sha256").hexdigest(),bytes=f.stat().st_size,rows=len(df),invalid=int((~df.is_valid).sum()),crs="EPSG:4326 degrees",scale=name[:3],license="Public domain",fields={k:str(v) for k,v in df.dtypes.items()}))
    if name=='10m_land':
        df.geometry=df.make_valid()
        df.to_parquet("Data/Processed/land.parquet")
    out=df[['geometry']].copy()
    if '50m' in name:
        if 'land' in name:
            out.geometry=out.simplify(.09)
            out.to_file("WebApp/land.json",driver="GeoJSON",COORDINATE_PRECISION=3)
        else:
            out["label"]=df.NAME
    out.to_file("GIS_Ready/Vectors/v"+name+".shp",index=False)
g.GeoDataFrame(geometry=[box(-180,-90,180,90).segmentize(1)],crs=4326).to_file('GIS_Ready/Vectors/ocean.shp')
Path('Documentation/sources.json').write_text(json.dumps(sources,indent=2))
print([(r['filename'],r['version'],r['rows']) for r in sources])

