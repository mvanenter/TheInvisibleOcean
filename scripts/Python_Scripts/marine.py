from pathlib import Path
import json,urllib.parse,urllib.request,xml.etree.ElementTree as ET,shutil,zipfile,datetime,hashlib
import pyogrio
import shapely as s
catalog=Path('Documentation/wfs.xml')
wfs='https://geo.vliz.be/geoserver/MarineRegions/wfs?'
def uri(layer,**kw):
    return wfs+urllib.parse.urlencode(dict(service='WFS',version='2.0.0',request='GetFeature',typeNames='MarineRegions:'+layer,**kw))
def get(url,d):
    with urllib.request.urlopen(url,timeout=210) as r,d.open('wb') as f:shutil.copyfileobj(r,f,1024*1024)
for key,version in [('eez',12),('eez_boundaries',12),('high_seas',2)]:
    try:
        feature=next(f for f in ET.parse(catalog).iterfind('.//{*}FeatureType') if f.findtext('{*}Name')=='MarineRegions:'+key)
        title=feature.findtext('{*}Title')
        assert f'v{version},' in title
        hits=Path('Documentation')/(key+'_hits.xml')
        get(uri(key,resultType='hits'),hits)
        count=int(ET.parse(hits).getroot().get('numberMatched'))
        print(title,count,flush=True)
        assert 0<count<50000
        pilot=Path('Temp')/(key+'_sample.zip')
        get(uri(key,count=1,outputFormat='SHAPE-ZIP'),pilot)
        assert zipfile.is_zipfile(pilot)
        print('sample',pilot.stat().st_size,flush=True)
        url=uri(key,outputFormat='SHAPE-ZIP')
        name=f'VLIZ_{key}_v{version}_WFS.zip'
        dest=Path('Data/Raw/Marine_Regions')/name
        tmp=Path('Temp')/name
        if not dest.exists():
            get(url,tmp)
            with zipfile.ZipFile(tmp) as z:
                assert z.testzip() is None
            tmp.rename(dest)
        with zipfile.ZipFile(dest) as z:print(z.namelist()[:10])
        source='/vsizip/'+dest.absolute().as_posix()
        layers=pyogrio.list_layers(source)
        print(layers)
        assert len(layers)==1
        data=pyogrio.read_dataframe(source,layer=layers[0,0])
        n=len(data)
        fields=[k for k in data if k!='geometry']
        item=dict(provider='Flanders Marine Institute / Marine Regions',title=title,filename=name,source=url,license='CC BY 4.0',retrieved=datetime.datetime.fromtimestamp(dest.stat().st_mtime).isoformat(),bytes=dest.stat().st_size,sha256=hashlib.file_digest(dest.open('rb'),'sha256').hexdigest(),expected=count,received=n,crs=str(data.crs),coordinates=int(s.count_coordinates(data.geometry)),fields=fields,invalid=int((~data.is_valid).sum()),extent=data.total_bounds.tolist(),categories={k:data[k].value_counts().to_dict() for k in fields if 'type' in k.lower() and data[k].nunique()<40})
        Path('Documentation/'+key+'_source.json').write_text(json.dumps(item,indent=2))
        print(item,flush=True)
        assert n==count and data.crs.to_epsg()==4326
        data.to_file('GIS_Ready/Vectors/'+key+'.gpkg',layer=key,driver='GPKG',index=False)
        del data
    except Exception:
        import traceback
        traceback.print_exc()

