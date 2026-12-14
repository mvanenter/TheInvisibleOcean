import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path as P
import json
navy='#04131F';ivory='#F2EEE3';teal='#42E8DC';coral='#FF9854';mid='#00A6B2'
plt.rcParams.update({'figure.facecolor':navy,'axes.facecolor':navy,'axes.edgecolor':navy,'xtick.color':ivory,'ytick.color':ivory,'text.color':ivory,'axes.labelcolor':ivory,'font.size':11,'svg.fonttype':'none','font.family':'DejaVu Sans'})
def read(name):return pd.read_csv('Results/'+name+'.csv')
def panel(title,unit):
    fig,ax=plt.subplots(figsize=(11,5.6))
    fig.subplots_adjust(left=.115,bottom=.19,top=.78,right=.95)
    fig.text(.065,.89,title,fontsize=21,weight='bold')
    fig.text(.065,.83,unit,fontsize=11,color=teal)
    fig.text(.065,.045,'THE INVISIBLE OCEAN    /    Global Fishing Watch v3 (2025)    •    CC BY-NC 4.0    /    2024 classifications provisional',fontsize=9,color='#9CBAC0')
    ax.grid(axis='y',alpha=.14)
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=8)
    return fig,ax
def save(name):
    for ext in ['png','svg']:plt.savefig('Charts/'+name+'.'+ext,dpi=200)
    plt.close()
a=read('annual');m=read('monthly')
np.testing.assert_allclose(m.hours.values.reshape(3,12).sum(axis=1),a.hours)
fig,ax=panel('A year of apparent fishing effort','Monthly totals in millions of hours   /   Each line follows one calendar year')
for y,c in zip(a.yr,['#85a2be',coral,teal]):
    x=m[m.period.str.startswith(str(y))].hours/1e6
    ax.plot(range(12),x,marker='o',color=c,label=str(y),lw=2.8 if y==2024 else 1.6)
ax.set_xticks(range(12),'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())
ax.set_ylim(0,m.hours.max()/1e6*1.25)
ax.legend(frameon=False,ncol=3,loc='upper right')
save('monthly')
fig,ax=panel('Annual recorded effort','Millions of apparent fishing hours   /   Changes in AIS coverage affect the comparison')
bars=ax.bar(a.yr.astype(str),a.hours/1e6,width=.55,color=[mid,mid,teal])
ax.bar_label(bars,fmt='%.2f',padding=5)
ax.set_ylim(0,a.hours.max()/1e6*1.18)
save('annual')
s=read('season').query('complete').copy()
fig,ax=panel('Seasonal variation','Thousands of apparent hours per day   /   December belongs to the following year   /   Complete seasons only')
ax.bar([f'{b}\n{a}' for a,b in zip(s.sy,s.season)],s.hours_day/1000,color=[teal if y==2024 else mid for y in s.sy])
save('seasonal')
g=read('gear').query('yr==2024').sort_values('hours',ascending=False)
np.testing.assert_allclose(g.hours.sum(),a.hours.iloc[-1])
fig,ax=panel('Which gear classes account for the most hours?','Global apparent fishing hours in millions   /   2024   /   Eight largest reported classes')
fig.subplots_adjust(left=.31)
bars=ax.barh(g.gear.head(8).str.replace('_',' '),g.hours.head(8)/1e6,color=[teal]+[mid]*7)
ax.invert_yaxis();ax.bar_label(bars,fmt='%.2f',padding=5);ax.set_xlim(0,g.hours.max()/1e6*1.18);ax.grid(False)
save('gear')
places=json.loads(P('WebApp/local/atlas.json').read_text())['places']
reg=read('regions').set_index('parent').loc[[p['key'] for p in places]]
fig,ax=panel('Regional concentrations of apparent effort','Millions of hours by H3 parent cell   /   Separated regions containing significant density hotspots')
for i,c in enumerate(['#85a2be',coral,teal]):
    ax.bar(np.arange(len(reg))+(i-1)*.25,reg[str(2022+i)]/1e6,width=.24,color=c,label=str(2022+i))
ax.set_xticks(range(len(reg)),[p['name'].replace('  ','\n') for p in places])
ax.legend(frameon=False,ncol=3);save('regional')
d=read('atlas2024').sort_values('density',ascending=False)
fig,ax=panel('Effort is concentrated within the observed footprint','2024   /   Cells ranked by descending apparent hours per km²   /   Whole hexagons, including land')
ax.plot(100*d.km2.cumsum()/d.km2.sum(),100*d.hours.cumsum()/d.hours.sum(),color=teal,lw=3)
ax.plot([0,100],[0,100],ls='--',color='#617d82')
ax.set(xlabel='Cumulative observed cell area (%)',ylabel='Cumulative hours (%)',xlim=(0,100),ylim=(0,102))
save('concentration')
print('Chart checks passed')

