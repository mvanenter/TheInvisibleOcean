"""Run from root. The reviewed manifest maps documented source columns to roles."""
import datetime,hashlib,json,time,sys
from pathlib import Path
import duckdb,h3,psutil
from Python_Scripts.spatial import conserve,hotspots
import pandas as pd

def sha(f):
    with open(f,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def months(years):return [f'{y}-{m:02}' for y in years for m in range(1,13)]

def validate(c):
    if c['version']!='3' or c['unit']!='apparent fishing hours' or c['step']!=.1 or c['anchor'] not in ('SW','center','SW_index'):raise ValueError('Review units and grid')
    for k in ('keys','documentation','quality','release','license','product','classification'):
        if not c.get(k):raise ValueError('Unverified '+k)
    if not {'lat','lon','effort'}<=c['columns'].keys():raise ValueError('Missing role')
    if c['columns']['effort'].lower()=='hours':raise ValueError('Presence hours')
    if sorted(c['files'])!=months(c['years']):raise ValueError('Incomplete coverage')
    if len(set(c['files'].values()))!=len(c['files']):raise ValueError('Repeated input')
def ident(x):return '"'+x.replace('"','""')+'"'
def clean(db,c,month,path):
    start=time.monotonic()
    db.read_csv(str(path),header=True,all_varchar=True).create_view('raw',replace=True)
    names=db.table('raw').columns
    print(month,names,flush=True)
    cols={k:ident(v) for k,v in c['columns'].items()}
    keys=','.join(map(ident,c['keys']))
    dup=db.sql(f'select count(*) from (select {keys} from raw group by all having count(*)>1)').fetchall()[0][0]
    missing=db.sql('select '+','.join(f'count(*)-count({ident(i)})' for i in names)+' from raw').fetchall()[0]
    def coord(k):
        v=f'try_cast({cols[k]} as double)'
        if c['anchor']=='SW_index':v+=' / 10'
        return v+(' + 0.05' if c['anchor']!='center' else '')
    date=f"substr({cols['date']},1,7)" if 'date' in cols else "'"+month+"'"
    gear=cols.get('gear',"'unclassified'")
    db.execute(f"""create or replace temp table stage as select {coord('lat')} y,{coord('lon')} x,
      try_cast({cols['effort']} as double) effort,{gear} gear,{date} period from raw""")
    good=f"""coalesce(isfinite(effort) and effort>=0 and abs(y)<90 and abs(x)<180
      and abs(y*10-.5-round(y*10-.5))<1e-6 and abs(x*10-.5-round(x*10-.5))<1e-6
      and period='{month}',false)"""
    n,bad,total=db.sql(f'select count(*),count(*) filter(where not ({good})),sum(effort) from stage').fetchall()[0]
    log=dict(month=month,rows=n,accepted=n-bad,rejected=bad,duplicates=dup,missing=dict(zip(names,missing)),hours=total,source=path.name,sha256=sha(path))
    dest=Path('Logs')/(month+'.json')
    dest.write_text(json.dumps(log,indent=2))
    if bad or dup or not n:raise ValueError('Inspect '+str(dest))
    for r in (3,4,5):
        db.execute(f"""create or replace temp table lookup as select x,y,hcell(y,x,{r}) as h3 from (select distinct x,y from stage)""")
        folder=Path(f'Data/Processed/r{r}')
        folder.mkdir(parents=True,exist_ok=True)
        tmp=folder/(month+'.partial')
        db.execute(f"""copy (select period,h3,gear,sum(effort) as hours from stage join lookup using(x,y) group by all) to '{tmp.as_posix()}' (format parquet,compression zstd)""")
        conserve(total,db.read_parquet(str(tmp)).aggregate('sum(hours)').fetchall()[0][0])
        tmp.replace(tmp.with_suffix('.parquet'))
    db.execute(f"""copy stage to 'Data/Interim/{month}.parquet' (format parquet,compression zstd)""")
    log.update(seconds=time.monotonic()-start,memory=psutil.Process().memory_info()._asdict(),bytes=sum(f.stat().st_size for f in Path('Data').glob('**/'+month+'.parquet')))
    dest.write_text(json.dumps(log,indent=2))
def connect():
    db=duckdb.connect(config={'memory_limit':'3GB','threads':4,'temp_directory':'Temp/duck'})
    db.create_function('hcell',h3.latlng_to_cell,['DOUBLE','DOUBLE','INTEGER'],'VARCHAR')
    db.create_function('km',lambda k:h3.cell_area(k,'km^2'),['VARCHAR'],'DOUBLE')
    return db
def report(db,dates):
    paths=[f'Data/Processed/r4/{m}.parquet' for m in dates]
    db.read_parquet(paths).create_view('obs')
    db.execute("""create temp table base as select *,left(period,4)::int yr,right(period,2)::int mo,
       quarter((period||'-01')::date) q,yr+(mo=12)::int sy,
       case when mo in (12,1,2) then 'DJF' when mo<6 then 'MAM' when mo<9 then 'JJA' else 'SON' end season from obs""")
    for label,group in [('monthly','period'),('annual','yr'),('quarter','yr,q'),('season','sy,season'),('gear','yr,gear')]:
        source='base'
        if label=='season':source='(select * from base qualify count(distinct period) over(partition by sy,season)=3)'
        db.execute(f"""copy (select {group},sum(hours) as hours from {source} group by all order by all) to 'Results/{label}.csv' (header)""")
        if label=='gear' or label=='season':extra=''
        else:extra=',100*sum(hours)/nullif(sum(sum(hours)) over(partition by '+group+'),0) as share_pct'
        db.execute(f"""copy (select {group},h3,sum(hours) as hours,km(h3) as cell_km2,sum(hours)/km(h3) as density,count(distinct period) as observed_months{extra} from {source} group by {group},h3) to 'Results/h3_{label}.parquet' (format parquet)""")
    db.execute("""copy (select a.h3,b.hours-a.hours delta,100*(b.hours-a.hours)/nullif(a.hours,0) pct from 'Results/h3_annual.parquet' a join 'Results/h3_annual.parquet' b using(h3) where a.yr=2022 and b.yr=2024 and a.observed_months=12 and b.observed_months=12) to 'Results/change.csv' (header)""")
    import matplotlib.pyplot as plt
    for label in ('monthly','annual','season','gear'):
        t=pd.read_csv('Results/'+label+'.csv')
        if label=='gear':t=t[t.yr==2024]
        plt.style.use('dark_background')
        fig,ax=plt.subplots(figsize=(12,5),layout='constrained')
        x=t.drop(columns='hours').astype(str).agg(' '.join,axis=1)
        ax.bar(x,t.hours,color='#42E8DC')
        ax.tick_params(axis='x',rotation=75)
        ax.set_ylabel('AIS apparent fishing hours')
        ax.set_title('Global Fishing Watch v3   /   '+label+('   2024' if label=='gear' else ''))
        fig.savefig('Charts/'+label+'.png',dpi=240)
        plt.close(fig)
    t=pd.DataFrame(db.sql("select h3,hours,density from 'Results/h3_annual.parquet' where yr=2024 and observed_months=12").fetchall(),columns=['h3','hours','density'])
    for k in ['hours','density']:
        pd.DataFrame(hotspots(dict(zip(t.h3,t[k]))),columns=['h3','neighbors_including_self','sum','p','q']).to_csv('Results/hotspots_'+k+'.csv',index=False)
if __name__=='__main__':
    cfg=Path('Configuration/source.json')
    if not cfg.exists():sys.exit('Pending provider files and reviewed source.json')
    c=json.loads(cfg.read_text())
    validate(c)
    db=connect()
    dates=months(c['years'])
    sample='2024-01'
    full='--full' in sys.argv
    if full and not c.get('pilot_approved'):sys.exit('Review pilot totals and coordinates first')
    for month in dates if full else [sample]:
        path=Path('Data/Raw/Global_Fishing_Watch')/c['files'][month]
        stamp=Path('Data/Interim')/(month+'.done')
        fingerprint=sha(path)+sha(cfg)+sha(Path(__file__))
        if stamp.exists() and stamp.read_text()==fingerprint and all(Path(f'Data/Processed/r{r}/{month}.parquet').exists() for r in (3,4,5)):continue
        clean(db,c,month,path)
        stamp.write_text(fingerprint)
    if full:report(db,dates)

