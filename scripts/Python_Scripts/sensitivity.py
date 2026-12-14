"""Sensitivity and cell-level analytical tables. Run after report."""
from Python_Scripts.effort import *
from Python_Scripts.spatial import fdr
import pandas as pd,numpy as np
def sensitivity(t,k):
    rng=np.random.default_rng(2031)
    vals=t[k].to_numpy()
    pref=k[0]+'_'
    scores=t.loc[t[pref+'w'].notna(),['h3_id',pref+'w',pref+'local_sum',pref+'q']].copy()
    B=999999
    n=len(vals)
    for degree,ids in scores.groupby(pref+'w').groups.items():
        null=[]
        w=int(degree)
        for i in range(0,B,50000):
            a=rng.integers(n,size=(min(50000,B-i),w))
            while True:
                mask=(np.diff(np.sort(a,axis=1),axis=1)==0).any(axis=1)
                if not mask.any():break
                a[mask]=rng.integers(n,size=(mask.sum(),w))
            null.append(vals[a].sum(axis=1))
        dist=np.sort(np.concatenate(null))
        scores.loc[ids,'sensitivity_p']=(1+B-np.searchsorted(dist,scores.loc[ids,pref+'local_sum']))/(B+1)
    scores['sensitivity_q']=fdr(scores.sensitivity_p)
    scores['both']=(scores.sensitivity_q<=.05)&(scores[pref+'q']<=.05)
    scores.to_csv(out/f'robustness_{k}.csv',index=False)
    print(k,'sensitivity',int((scores.sensitivity_q<=.05).sum()),'both',scores.both.sum())
def main():
    d=pd.read_csv(out/'atlas2024.csv').sort_values('h3_id')
    complete=d[d.observed_months==12]
    for k in ['density','hours']:sensitivity(complete,k)
    persist=complete[['h3_id','top_months','density','hot']].copy()
    persist['pattern']=np.select([persist.top_months>=9,persist.top_months>0],['persistent','intermittent'],default='never')
    print(persist.pattern.value_counts())
    persist.to_csv(out/'persistence.csv',index=False)
    seasons=pd.read_parquet(out/'h3_season.parquet')
    dates=pd.read_csv(out/'season.csv')
    seasons=seasons[seasons.observed_months==3].merge(dates[['sy','season','days']],on=['sy','season'])
    seasons['daily_density']=seasons.density/seasons.days
    seasons['parent']=seasons.h3_id.map(lambda k:h3.cell_to_parent(k,2))
    seasons=seasons.sort_values(['h3_id','season','sy'])
    prev=seasons.groupby(['h3_id','season'])[['daily_density','sy']].shift()
    seasons['pct_day']=100*(seasons.daily_density/prev.daily_density.where((prev.daily_density>0)&(seasons.sy-prev.sy==1))-1)
    seasons.to_parquet(out/'season_daily.parquet',index=False)
    db=connect()
    db.execute("""create view months as select * from 'Results/h3_monthly.parquet'""")
    records=[]
    for year in (2022,2023,2024):
        temp=db.sql(f"""select h3_id,sum(hours) e from months where period like '{year}%' group by h3_id""").to_arrow_table().to_pandas()
        tod=temp.sort_values('h3_id')
        target=pd.read_parquet(out/'h3_annual.parquet',filters=[('yr','=',year)]).sort_values('h3_id')
        np.testing.assert_array_equal(tod.h3_id,target.h3_id)
        np.testing.assert_allclose(tod.e,target.hours)
    for f in sorted(base.glob('20??-??.parquet')):
        vals=db.sql(f"""select count(*) n,countif(h>0) pos from (select iy,ix,sum(effort) h from '{f.as_posix()}' group by all)""").fetchall()[0]
        records.append((f.stem,*vals))
    pd.DataFrame(records,columns=['month','source_cells','positive_cells']).to_csv(out/'grid_counts.csv',index=False)
    print('PASS')
if __name__=='__main__':main()

