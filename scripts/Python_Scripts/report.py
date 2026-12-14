from Python_Scripts.effort import *
import numpy as np,pandas as pd
from Python_Scripts.spatial import fdr
def get(sql):return db.sql(sql).to_arrow_table().to_pandas()
def write(t,name):
    t.to_csv(out/(name+'.csv'),index=False)
    return t
def report():
    v=pd.read_csv(out/'validation.csv').sort_values('period')
    assert len(v)==36 and v.passed.all() and v.period.tolist()==list(pd.period_range('2022-01','2024-12',freq='M').astype(str))
    db.execute("""create view obs as select substr(filename,-15,7) as period,h4,gear,effort from read_parquet('Data/Processed/v3/h3/*.parquet',filename=true)""")
    print(db.sql("select * from obs limit 2").fetchall())
    db.execute("""create temp table monthly as select period,left(period,4)::int as yr,right(period,2)::int as mo,
    yr+(mo=12)::int sy,case when mo in (12,1,2) then 'DJF' when mo<6 then 'MAM' when mo<9 then 'JJA' else 'SON' end season,
    1+((mo-1)//3) q,h4,sum(effort) as hrs from obs group by period,h4""")
    t=get('select period,sum(hrs) as hours,count(*) observed,countif(hrs>0) positive from monthly group by period order by period')
    assert t.period.tolist()==v.period.tolist()
    for a,b in zip(t.hours,v.fishing_hours):conserve(a,b)
    t['hours_day']=t.hours/pd.to_datetime(t.period).dt.days_in_month
    t['yoy_pct']=t.hours.pct_change(12)*100
    write(t,'monthly')
    write(get('select yr,q,sum(hrs) as hours from monthly group by all order by all'),'quarter')
    write(get('select left(period,4) as yr,gear,sum(effort) as hours from obs group by all order by yr,hours desc'),'gear')
    s=get('select sy,season,count(distinct period) as months,sum(hrs) as hours,min(period) as first_month from monthly group by all order by first_month')
    s['complete']=s.months==3
    s['days']=[sum(pd.date_range(d,periods=n,freq='MS').days_in_month) for d,n in zip(s.first_month,s.months)]
    s['hours_day']=s.hours/s.days
    s['anomaly_pct']=100*(s.hours_day/(t.hours.sum()/1096)-1)
    s.loc[~s.complete,'anomaly_pct']=np.nan
    s['yoy_pct']=s.hours.where(s.complete).groupby(s.season).pct_change(fill_method=None)*100
    write(s,'season')
    keys=get("select distinct h4 from monthly").h4
    lut=pd.DataFrame({'h4':keys,'h3_id':[hi.int_to_str(i) for i in keys],'km2':[hi.cell_area(i,'km^2') for i in keys]})
    assert all(map(h3.is_valid_cell,lut.h3_id))
    db.register('areas',lut)
    for label,fields,where in [('monthly','period',''),('season','sy,season',"where not (season='DJF' and sy in (2022,2025))"),('quarter','yr,q',''),('annual','yr','')]:
        db.execute(f"""copy (select {fields},h3_id,km2,sum(hrs) as hours,sum(hrs)/km2 as density,count(*) as observed_months,
        100*sum(hrs)/sum(sum(hrs)) over(partition by {fields}) as share_pct from monthly join areas using(h4) {where}
        group by {fields},h3_id,km2) to 'Results/h3_{label}.parquet' (format parquet,compression zstd)""")
    ann=pd.read_parquet(out/'h3_annual.parquet')
    annual=ann.groupby('yr').agg(hours=('hours','sum'),observed=('hours','size'),positive=('hours',lambda x:(x>0).sum()),complete=('observed_months',lambda x:(x==12).sum())).reset_index()
    annual['change_pct']=annual.hours.pct_change()*100
    annual['rows']=v.groupby(v.period.str[:4]).rows.sum().values
    annual['seconds']=v.groupby(v.period.str[:4]).seconds.sum().values
    write(annual,'annual')
    print(annual.to_string(),flush=True)
    for yr,d in ann.groupby('yr'):
        conserve(d.hours.sum(),v.loc[v.period.str.startswith(str(yr)),'fishing_hours'].sum())
    gear=get("""select h4,gear,sum(effort) as gear_hours from 'Data/Processed/v3/h3/2024-*.parquet' group by h4,gear having sum(effort)>0""")
    gear=gear[gear.gear_hours==gear.groupby("h4").gear_hours.transform("max")].copy()
    gear.loc[gear.h4.duplicated(keep=False),'gear']='tie'
    gear=gear.drop_duplicates('h4')
    gear['h3_id']=gear.h4.map(hi.int_to_str)
    gear=gear[['h3_id','gear']]
    wide=ann.pivot(index='h3_id',columns='yr',values='hours').add_prefix('h')
    coverage=ann.pivot(index='h3_id',columns='yr',values='observed_months').add_prefix('n')
    wide=wide.join(coverage)
    same=(wide.n2022==12)&(wide.n2024==12)
    wide['delta']=(wide.h2024-wide.h2022).where(same)
    wide['pct']=100*wide.delta/wide.h2022.where(wide.h2022>0)
    write(wide.reset_index(),'change')
    d=ann[ann.yr==2024].merge(gear,how='left').join(wide.set_axis(wide.index)[['h2022','h2023','delta','pct']],on='h3_id')
    d['gear']=d.gear.fillna('none')
    assert ((d.hours>0)==(d.gear!="none")).all()
    seasons=pd.read_parquet(out/'h3_season.parquet')
    seas=seasons[(seasons.sy==2024)&(seasons.observed_months==3)].pivot(index='h3_id',columns='season',values='density')
    d=d.join(seas,on='h3_id')
    for k in ['hours','density']:
        test=d[d.observed_months==12].set_index('h3_id')[k].sort_index()
        stat=gi(test)
        write(stat.reset_index(),'hotspots_'+k)
        d=d.join(stat.add_prefix(k[:1]+'_'),on='h3_id')
        print(k,len(test),len(stat),(stat.q<=.05).sum(),flush=True)
    m=pd.read_parquet(out/'h3_monthly.parquet',filters=[('period','>=','2024-01')])
    m['top']=m.density>=m.groupby('period').density.transform('quantile',.9)
    d=d.join(m.groupby('h3_id').top.sum().rename('top_months'),on='h3_id')
    d['decile']=d.density>=d.density.quantile(.9)
    d['hot']=(d.d_q<=.05).astype(int)
    write(d,'atlas2024')
    ranked=d.sort_values('density',ascending=False)
    n=np.searchsorted(ranked.hours.cumsum(),d.hours.sum()*.5)+1
    sub=ranked.iloc[:n]
    print('half',n,len(d),sub.km2.sum()/d.km2.sum())
    write(pd.DataFrame([dict(cells=n,km2=sub.km2.sum(),observed_area_pct=100*sub.km2.sum()/d.km2.sum(),effort_pct=100*sub.hours.sum()/d.hours.sum())]),'concentration')
    regional=[]
    for yr,frame in ann.groupby('yr'):
        frame=frame.copy()
        frame['parent']=frame.h3_id.map(lambda k:h3.cell_to_parent(k,2))
        regional.append(frame.groupby('parent').hours.sum().rename(str(yr)))
    regions=pd.concat(regional,axis=1)
    regions['change']=regions['2024']-regions['2022']
    regions['pct']=100*regions.change/regions['2022'].where(regions['2022']>0)
    regions['hot']=d.groupby(d.h3_id.map(lambda k:h3.cell_to_parent(k,2))).hot.sum()
    write(regions.sort_values('2024',ascending=False).reset_index(),'regions')
def gi(series):
    # Random labels for binary first-ring Gi*, including self. Shared permutation reference by support.
    x=series.to_numpy()
    keys=series.index.tolist()
    lookup={k:i for i,k in enumerate(keys)}
    n=len(x)
    rng=np.random.default_rng(2024)
    B=99999
    result=[]
    null={}
    for k in keys:
        ids=[lookup[j] for j in h3.grid_disk(k,1) if j in lookup]
        w=len(ids)
        if w<2:continue
        if w not in null:
            r=rng.integers(n,size=(B,w))
            while True:
                bad=(np.diff(np.sort(r,axis=1),axis=1)==0).any(axis=1)
                if not bad.any():break
                r[bad]=rng.integers(n,size=(bad.sum(),w))
            null[w]=np.sort(x[r].sum(axis=1))
        total=x[ids].sum()
        result.append((k,w,total,(B+1-np.searchsorted(null[w],total))/(B+1)))
    a=pd.DataFrame(result,columns=['h3_id','w','local_sum','p']).set_index('h3_id')
    a['q']=fdr(a.p)
    a['z']=(a.local_sum-x.mean()*a.w)/(x.std()*np.sqrt((n*a.w-a.w*a.w)/(n-1)))
    return a
if __name__=='__main__':
    start=time.perf_counter()
    db=connect()
    report()
    print('seconds',time.perf_counter()-start)

