import pandas as pd,numpy as np,json
from pathlib import Path
v=pd.read_csv('results/validation.csv')
assert len(v)==36 and v.passed.all() and v.rows.sum()==41862480
assert abs(v.fishing_hours.sum()-313642222.9355)<.0001 and v.zero_rows.sum()==25944753
assert round(v.seconds.sum(),2)==101.56 and round(v.peak_mb.max(),2)==693.76
a=pd.read_csv('results/annual.csv')
np.testing.assert_allclose(a.hours,v.groupby(v.period.str[:4]).fishing_hours.sum(),atol=.0001,rtol=0)
d=Path('docs/local')
m=json.loads((d/'atlas.json').read_text())
b=np.fromfile(d/'values.bin','<f4').reshape(-1,16).astype(float)
assert len(b)==m['n']==len(set((d/'ids.txt').read_text().split()))==155143
assert b[:,2].sum()==465 and (b[:,0]>0).all()
assert np.searchsorted(b[np.argsort(-b[:,1]/b[:,0]),1].cumsum(),b[:,1].sum()/2)+1==538
np.testing.assert_allclose(b[:,1].sum(),114382241.6097,rtol=1e-7)
np.testing.assert_allclose(np.nansum(b[:,4:],axis=0),m['totals'],rtol=1e-7)
s=np.fromfile(d/'seasons.bin','<f4').reshape(-1,4)
assert s.shape==(len(b),4) and np.all(np.nansum(s,axis=0,dtype=float)<=m['seasonTotals'])
assert sum(pd.read_csv('results/hotspot_check.csv').both)==461
print('PASS records, hours, memory, rank, hotspots, explorer')
