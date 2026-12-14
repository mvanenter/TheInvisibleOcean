from pathlib import Path as P
import pandas as pd,numpy as np,sys
root=P(sys.argv[1])
dst=P('docs/local')
ids=(dst/'ids.txt').read_text().split()
s=pd.read_parquet(root/'Results/h3_season.parquet',filters=[('sy','=',2024),('observed_months','=',3)])
cols=['DJF','MAM','JJA','SON']
h=s.pivot(index='h3_id',columns='season',values='hours').reindex(index=ids,columns=cols)
a=pd.read_csv(root/'Results/atlas2024.csv').set_index('h3_id').loc[ids]
h.to_numpy(dtype='<f4').tofile(dst/'seasons.bin')
b=np.fromfile(dst/'seasons.bin','<f4').reshape(-1,4)
np.testing.assert_allclose(b/a.km2.to_numpy()[:,None],a[cols],rtol=1e-6,atol=1e-10)
print(h.count(),h.sum())
