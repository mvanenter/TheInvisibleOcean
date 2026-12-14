from Python_Scripts.effort import *
import pyarrow.csv as pcsv,pyarrow.compute as pc,pyarrow as pa
import math,pandas as pd
from decimal import Decimal
def check():
    started=time.monotonic()
    entries=json.loads(P('Documentation/zenodo.json').read_text())['files']
    manifest=[]
    for entry in entries:
        f=raw/entry['key']
        if not f.exists():continue
        log=json.loads((P('Logs')/(f.name+'.json')).read_text())
        assert 'md5:'+sha(f,'md5')==entry['checksum'] and sha(f)==log['sha256']
        manifest.append(log)
    assert len(manifest)==6
    pd.DataFrame(manifest).to_csv('Documentation/gfw_manifest.csv',index=False)
    summary=[]
    db=connect()
    for year in (2024,2022,2023):
        total=Decimal(0)
        count=0
        with verified(year) as z:
            for name in sorted(z.namelist()):
                subtotal=Decimal(0)
                with z.open(name) as stream:
                    reader=pcsv.open_csv(stream,convert_options=pcsv.ConvertOptions(include_columns=['fishing_hours'],column_types={'fishing_hours':pa.decimal128(22,8)}))
                    for batch in reader:
                        subtotal+=pc.sum(batch[0]).as_py()
                        count+=len(batch)
                total+=subtotal
                log=P('Logs')/('v3-'+name[-14:-7]+'.json')
                if log.exists():conserve(float(subtotal),json.loads(log.read_text())['fishing_hours'])
        print(year,count,total,flush=True)
        if len(list(base.glob(str(year)+'-*.parquet')))!=12:
            for _ in range(180):
                if len(list((base/'h3').glob(str(year)+'-*.parquet')))==12:break
                time.sleep(2)
        for r in [3,4,5]:
            n,pos,tot=db.sql(f"""select count(*),countif(h>0),sum(h) from (select h{r},sum(effort) h from 'Data/Processed/v3/{year}-*.parquet' group by all)""").fetchall()[0]
            conserve(float(total),tot)
            summary.append(dict(year=year,rows=count,source_hours=str(total),resolution=r,observed=n,positive=pos,hours=tot,residual=tot-float(total)))
        pd.DataFrame(summary).to_csv('Results/independent.csv',index=False)
    print(time.monotonic()-started)
if __name__=='__main__':check()

