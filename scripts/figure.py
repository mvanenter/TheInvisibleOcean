"""Public A2 figure generated solely from the research explorer and aggregate tables."""
import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import geopandas as gp,h3,pyproj
from pathlib import Path as P
base=P('docs/local')
ids=(base/'ids.txt').read_text().split()
v=np.fromfile(base/'values.bin','<f4').reshape(-1,16)
lat,lon=np.array([h3.cell_to_latlng(i) for i in ids]).T
x,y=pyproj.Transformer.from_crs(4326,8857,always_xy=True).transform(lon,lat)
bg='#04131f';aqua='#42e8dc';iv='#f2eee3';grey='#a8c2ca';coral='#ff9854'
f=plt.figure(figsize=(420/25.4,594/25.4),facecolor=bg)
def label(y,t,size=17,c=iv,x=.066,w='normal'):f.text(x,y,t,color=c,fontsize=size,weight=w)
label(.95,'OCEAN ATLAS     /     GLOBAL AIS     •     2024                                       PUBLIC RESEARCH EDITION',16,aqua)
label(.89,'THE INVISIBLE OCEAN',66,iv,w='bold')
label(.854,'Mapping the global footprint of industrial fishing',27,grey)
ax=f.add_axes([.035,.51,.93,.32],facecolor=bg)
gp.read_file('docs/land.json').to_crs(8857).plot(ax=ax,color='#243a3d',linewidth=0)
colors=['#155477','#00a6b2',aqua,coral,'#ff6347']
den=v[:,1]/v[:,0]
for k,(lo,hi) in enumerate(zip([0,.1,1,10,50],[.1,1,10,50,np.inf])):
 mask=(den>lo)&(den<=hi)
 ax.scatter(x[mask],y[mask],s=1.65,marker='h',lw=0,color=colors[k])
ax.margins(0);ax.axis('off')
label(.494,'APPARENT HOURS / km²',14)
for j,t in enumerate(['>0 – 0.1','>0.1 – 1','>1 – 10','>10 – 50','>50']):label(.494,'■ '+t,15,colors[j],.32+.13*j)
label(.457,'Equal Earth  /  H3 resolution 4 centres  /  Only positive recorded effort shown',15,grey)
for j,(t,u) in enumerate([('114.38M','apparent hours'),('538','cells reach half of hours¹'),('465','density hotspots²')]):
 label(.396,t,45,aqua,.066+.305*j,'bold');label(.37,u,16,iv,.066+.305*j)
label(.312,'A year of recorded fishing',26)
m=pd.read_csv('results/monthly.csv').tail(12).hours.to_numpy()/1e6
ax=f.add_axes([.085,.17,.84,.114],facecolor=bg)
ax.bar(range(12),m,color=[coral if n==max(m) else '#00a6b2' for n in m],width=.7)
for j,n in enumerate(m):ax.text(j,n+.4,f'{n:.2f}',ha='center',color=iv,fontsize=14)
ax.set(ylim=(0,15),yticks=[],xticks=range(12),xticklabels='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())
ax.tick_params(colors=grey,labelsize=14,length=0,pad=9)
for s in ax.spines.values():s.set_visible(False)
label(.312,'Million hours per month',15,grey,.705)
label(.117,'¹ Ranked by hours per whole km².   ² First-ring Gi* permutation tests, adjusted q ≤ 0.05.',15)
label(.094,'AIS reception and vessel coverage vary. Missing observations cannot establish absence of fishing.',15,grey)
label(.059,'Melanie van Enter    /    Adapted from Global Fishing Watch (2025) v3    /    Natural Earth',14,aqua)
label(.039,'doi.org/10.5281/zenodo.14982712    •    creativecommons.org/licenses/by-nc/4.0/',14,grey)
f.savefig('assets/Public_A2.png',dpi=180)
f.savefig('assets/Public_A2.pdf',dpi=180)
