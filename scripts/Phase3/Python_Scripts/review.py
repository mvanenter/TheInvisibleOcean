"""Recheck phase 2 without writing in any earlier output directory."""
import pandas as pd,numpy as np,h3,sys,math,json,hashlib
from pathlib import Path as P
sys.path.insert(0,str(P.cwd()))
from Python_Scripts import report,sensitivity
from Python_Scripts.spatial import fdr
from Python_Scripts.effort import connect
from scipy.stats import false_discovery_control
R=P('Phase3/Results')
sensitivity.out=R
d=pd.read_csv('Results/atlas2024.csv').sort_values('h3_id')
v=pd.read_csv('Results/validation.csv')
m=pd.read_csv('Results/monthly.csv')
s=pd.read_csv('Results/season.csv')
db=connect()
summary={}
files=[p for folder in ('Results','Python_Scripts','Tests','Documentation','WebApp','Charts','GIS_Ready','outputs') for p in P(folder).rglob('*') if p.is_file() and not p.name.endswith(('.lock','.pyc')) and p.suffix.lower() in ('.csv','.parquet','.json','.py','.aprx','.zip','.gpkg','.html','.js','.png','.svg','.md','.txt','.lyrx','.pagx','.mapx','.bin')]
def hashes():
    for p in files:
        with p.open('rb') as f:yield [p.as_posix(),p.stat().st_size,hashlib.file_digest(f,'sha256').hexdigest()]
pd.DataFrame(hashes(),columns=['file','bytes','sha256']).to_csv(R/'phase2_hashes.csv',index=False)
assert len(v)==36 and v.passed.all()
assert d.h3_id.is_unique
np.testing.assert_allclose(d.km2,[h3.cell_area(k,'km^2') for k in d.h3_id])
np.testing.assert_allclose(d.density,d.hours/d.km2)
summary.update(hours=math.fsum(d.hours),observed=len(d),area_km2=math.fsum(d.km2),zero_cells=int((d.hours==0).sum()),positive_area=float(d.loc[d.hours>0,'km2'].sum()))
print(summary,flush=True)
for col in ['density','hours']:
    a=d.sort_values([col,'h3_id'],ascending=[False,True])
    n=int(np.searchsorted(a.hours.cumsum(),d.hours.sum()/2)+1)
    half=a.head(n)
    summary[col]=dict(n=n,before_pct=100*half.hours.iloc[:-1].sum()/d.hours.sum(),after_pct=100*half.hours.sum()/d.hours.sum(),area=half.km2.sum(),observed_pct=100*half.km2.sum()/d.km2.sum(),positive_pct=100*half.km2.sum()/summary['positive_area'])
    print(col,summary[col],flush=True)
    # Full precision monthly aggregation, fixed ordering for seeded draws
    test=d[d.observed_months==12].set_index('h3_id')[col]
    t=report.gi(test)
    assert (t.q<=.05).equals((d.set_index('h3_id').loc[t.index,col[0]+'_q']<=.05).rename('q'))
    np.testing.assert_allclose(t.q,false_discovery_control(t.p.to_numpy(),method='bh'))
    sensitivity.sensitivity(d[d.observed_months==12],col)
    x=pd.read_csv(R/f'robustness_{col}.csv')
    old=pd.read_csv(f'Results/robustness_{col}.csv')
    pd.testing.assert_frame_equal(x,old,check_exact=True)
    np.testing.assert_allclose(x.sensitivity_q,false_discovery_control(x.sensitivity_p.to_numpy()))
    summary[col].update(tested=len(t),primary=int((t.q<=.05).sum()),repeat=int((x.sensitivity_q<=.05).sum()),both=int(x.both.sum()))
t=m.copy()
t['yr']=t.period.str[:4].astype(int)
t['mo']=t.period.str[-2:].astype(int)
t['sy']=t.yr+(t.mo==12)
t['season']=t.mo.map(dict(enumerate(['','DJF','DJF','MAM','MAM','MAM','JJA','JJA','JJA','SON','SON','SON','DJF'])))
z=t.groupby(['sy','season']).hours.sum()
np.testing.assert_allclose(z,s.set_index(['sy','season']).sort_index().hours)
comp=pd.concat([t.groupby('yr').hours.sum().rename('calendar'),s[s.complete].groupby('sy').filter(lambda q:len(q)==4).groupby('sy').hours.sum().rename('seasonal')],axis=1)
comp['season_minus_calendar']=comp.seasonal-comp.calendar
comp.to_csv(R/'calendar_check.csv')
recon=[]
for year in [2022,2023,2024]:
    for r in (3,4,5):
        n,total=db.sql(f"""select count(*),sum(e) from (select h{r},sum(effort) e from 'Data/Processed/v3/{year}-*.parquet' group by all)""").fetchall()[0]
        original=t.loc[t.yr==year,'hours'].sum()
        assert abs(total-original)<1e-4
        recon.append((year,r,n,total,original,total-original))
pd.DataFrame(recon,columns=['year','resolution','cells','h3_hours','monthly_hours','residual']).to_csv(R/'h3_check.csv',index=False)
(R/'review.json').write_text(json.dumps(summary,indent=2))
print('PASS',summary)

