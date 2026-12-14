"""Verified GFW static monthly v3 only. Run as python -m Python_Scripts.effort."""
from pathlib import Path as P
import json,hashlib,zipfile,shutil,time,psutil,sys,csv,os
import duckdb,h3
from h3.api import basic_int as hi
from Python_Scripts.spatial import conserve
raw=P('Data/Raw/Global_Fishing_Watch')
base=P('Data/Processed/v3')
out=P('Results')
def connect():
    db=duckdb.connect(config={'memory_limit':'620MB','threads':3,'temp_directory':'Temp/gfwspill','preserve_insertion_order':'false'})
    db.execute("set enable_progress_bar=false")
    return db
def sha(f,alg='sha256'):
    with f.open('rb') as src:return hashlib.file_digest(src,alg).hexdigest()
def verified(year):
    f=raw/f'fleet-monthly-csvs-10-v3-{year}.zip'
    metadata=json.loads(P('Documentation/zenodo.json').read_text())
    entry=next(i for i in metadata['files'] if i['key']==f.name)
    assert f.stat().st_size==entry['size'] and entry['checksum']=='md5:'+sha(f,'md5')
    z=zipfile.ZipFile(f)
    assert sorted(z.namelist())==[f'{f.stem}-{i:02}-01.csv' for i in range(1,13)],z.namelist()
    return z
def lookup(db):
    import numpy as np,pyarrow as pa
    # integer southwest indices in tenth-degrees
    db.execute("create or replace temp table coords as select distinct iy,ix from stage")
    a=db.sql('select iy,ix from coords anti join lut using(iy,ix)').fetchnumpy()
    n=len(a['iy'])
    if n:
        for r in (3,4,5):
            a[f'h{r}']=np.fromiter((hi.latlng_to_cell((int(y)+.5)/10,(int(x)+.5)/10,r) for y,x in zip(a['iy'],a['ix'])),dtype='int64',count=n)
        ar=pa.table(a)
        db.register('addition',ar)
        db.execute('insert into lut select * from addition')
        db.unregister('addition')
    return n
def month(db,z,period,pilot):
    start=time.perf_counter()
    y,m=map(int,period.split('-'))
    name=f'fleet-monthly-csvs-10-v3-{period}-01.csv'
    f=P('Temp')/name
    checkpoint=P('Logs')/('v3-'+period+'.json')
    data=base/(period+'.parquet')
    grouped=base/'h3'/(period+'.parquet')
    fingerprint=sha(P(__file__))+str(z.getinfo(name).CRC)
    if checkpoint.exists():
        old=json.loads(checkpoint.read_text())
        if old.get('fingerprint')==fingerprint and old.get('passed') and all(p.exists() and sha(p)==s for p,s in zip([data,grouped],old['digests'])):
            db.execute(f"insert into lut select distinct iy,ix,h3,h4,h5 from '{data.as_posix()}' anti join lut using(iy,ix)".replace('h3,h4,h5 from','a.h3,a.h4,a.h5 from').replace("' anti","' a anti"))
            return old
    with z.open(name) as src,f.open('wb') as dst:shutil.copyfileobj(src,dst)
    schema=json.loads((raw/'fleet-monthly-v3.schema.json').read_text())
    fields=[r['name'] for r in schema]
    assert next(csv.reader(f.open()))==fields
    db.execute(f"""create or replace temp table orig as select * from read_csv('{f.as_posix()}',header=true,
    types={{'date':'DATE','year':'INTEGER','month':'INTEGER','flag':'VARCHAR','geartype':'VARCHAR','cell_ll_lat':'DOUBLE','cell_ll_lon':'DOUBLE','hours':'DOUBLE','fishing_hours':'DOUBLE','mmsi_present':'INTEGER'}})""")
    missing=dict(zip(fields,db.sql('select '+','.join(f'count(*)-count({k})' for k in fields)+' from orig').fetchall()[0]))
    row=db.sql(f"""select count(*),sum(fishing_hours),sum(hours),countif(fishing_hours=0),
    countif(fishing_hours>hours+0.00011),min(cell_ll_lat),max(cell_ll_lat),min(cell_ll_lon),max(cell_ll_lon),
    countif(date!='{period}-01' or year!={y} or month!={m} or cell_ll_lat< -90 or cell_ll_lat>=90 or cell_ll_lon< -180 or cell_ll_lon>=180
    or abs(cell_ll_lat*10-round(cell_ll_lat*10))>1e-7 or abs(cell_ll_lon*10-round(cell_ll_lon*10))>1e-7
    or fishing_hours<0 or not isfinite(fishing_hours) or hours<0 or not isfinite(hours) or mmsi_present<1) from orig""").fetchall()[0]
    stats=dict(zip('rows fishing_hours presence_hours zero_rows exceeds_presence minlat maxlat minlon maxlon invalid'.split(),row))
    db.execute("""create or replace temp table stage as select round(cell_ll_lat*10)::smallint iy, round(cell_ll_lon*10)::smallint ix,flag,geartype gear,fishing_hours effort from orig""")
    dup=db.sql('select count(*) from (select iy,ix,flag,gear from stage group by all having count(*)>1)').fetchall()[0][0]
    stats.update(csv_fsum=None,period=period,missing=missing,duplicate_keys=dup,source=name,csv_sha256=sha(f),fingerprint=fingerprint,passed=False)
    print(stats,flush=True)
    checkpoint.write_text(json.dumps(stats,indent=2))
    assert not (dup or stats['invalid'] or sum(missing.values()) or stats['exceeds_presence']) and row[0]>0
    if pilot:
        with f.open() as file:
            import math
            reader=csv.reader(file)
            next(reader)
            independently=math.fsum(float(x[8]) for x in reader)
        conserve(independently,row[1])
        stats['csv_fsum']=independently
    db.execute("drop table orig")
    stats['new_coordinates']=lookup(db)
    db.execute(f"""copy (select iy,ix,h3,h4,h5,s.gear,sum(effort) effort from stage s join lut using(iy,ix) group by all)
    to '{data.as_posix()}' (format parquet,compression zstd)""")
    db.execute(f"""copy (select h4,gear,sum(effort) effort from '{data.as_posix()}' group by all)
    to '{grouped.as_posix()}' (format parquet,compression zstd)""")
    for res in (3,4,5):
        count,positive,total=db.sql(f"select count(*),countif(e>0),sum(e) from (select h{res},sum(effort) e from '{data.as_posix()}' group by all)").fetchall()[0]
        conserve(row[1],total)
        stats.update({f'r{res}_observed':count,f'r{res}_positive':positive,f'r{res}_delta':total-row[1]})
    conserve(row[1],db.sql(f"select sum(effort) from '{grouped.as_posix()}'").fetchall()[0][0])
    stats.update(accepted=row[0],rejected=0,passed=True,digests=[sha(data),sha(grouped)],seconds=time.perf_counter()-start,peak_mb=psutil.Process().memory_info().peak_wset/1e6,bytes=data.stat().st_size+grouped.stat().st_size)
    checkpoint.write_text(json.dumps(stats,indent=2))
    print('PASS',period,stats['seconds'],stats['peak_mb'],flush=True)
    return stats
if __name__=='__main__':
    (base/'h3').mkdir(parents=True,exist_ok=True)
    db=connect()
    db.execute('create temp table lut(iy smallint,ix smallint,h3 bigint,h4 bigint,h5 bigint)')
    records=[]
    for y in [2024,2022,2023]:
        if '--wait' in sys.argv:
            for _ in range(360):
                if (raw/f'fleet-monthly-csvs-10-v3-{y}.zip').exists():break
                time.sleep(5)
        with verified(y) as z:
            for m in range(1,13):
                pilot=y==2024 and m==1
                records.append(month(db,z,f'{y}-{m:02}',pilot))
                if pilot and '--full' not in sys.argv:sys.exit()
    with (out/'validation.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(sorted(records,key=lambda x:x['period']))

