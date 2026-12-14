"""Private scientific graphics, aggregate viewer and regional plates."""
from pathlib import Path as P
import pandas as pd,numpy as np,shapely as s, json,shutil,time
import geopandas as gp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.ticker import FuncFormatter
from cases import extent,loc,gis,private
from water import folder,base
root=P('Phase3')
charts=root/'Charts'
navy='#04131F';ivory='#F2EEE3';teal='#42E8DC';coral='#FF9854';mid='#00A6B2';dim='#9CBAC0'
colors=['#134365','#10719a','#00a6b2','#42e8dc','#ff9854','#ff6347']
plt.rcParams.update({'figure.facecolor':navy,'axes.facecolor':navy,'axes.edgecolor':navy,'xtick.color':ivory,'ytick.color':ivory,'text.color':ivory,'axes.labelcolor':ivory,'font.size':10,'svg.fonttype':'none','font.family':'DejaVu Sans'})
def read(name):return pd.read_csv(private/(name+'.csv'))
def panel(title,subtitle,n=1,size=(11,6)):
    fig,ax=plt.subplots(1,n,figsize=size,squeeze=False)
    fig.subplots_adjust(left=.1,bottom=.21,top=.76,right=.96,wspace=.32)
    fig.text(.07,.88,title,fontsize=20,weight='bold')
    fig.text(.07,.81,subtitle,fontsize=11,color=teal)
    fig.text(.07,.065,'THE INVISIBLE OCEAN    /    Private study     •     Global Fishing Watch v3 (2025), CC BY-NC 4.0     •     VLIZ (2023, 2024)\nUNEP-WCMC and IUCN (2024), Protected Planet, WDPA, December 2024, Cambridge, UK. www.protectedplanet.net',fontsize=8.3,color=dim)
    for a in ax[0]:
        a.grid(axis='y',alpha=.14)
        a.set_axisbelow(True)
        a.tick_params(length=0,pad=6)
    return fig,ax[0]
def save(name):
    for ext in ('png','svg'):plt.savefig(charts/(name+'.'+ext),dpi=220)
    plt.close()
def trends():
    t=read('monthly_202412').tail(12)
    fig,(a,b)=panel('When did apparent effort overlap protected waters?','2024   /   Calendar months and three-month seasons using December 2024 boundaries',2,(13,6))
    a.bar(np.arange(12),t.inside/1000,color=mid)
    a.set_xticks(range(12),list('JFMAMJJASOND'))
    a.set_ylabel('Inside · thousands of hours')
    s=read('seasons_202412')
    b.bar(s.period,s.inside_pct,color=[teal if x==s.inside_pct.max() else mid for x in s.inside_pct])
    b.set_ylabel('Share of global apparent hours (%)')
    b.set_xlabel('DJF begins in December 2023')
    save('monthly_seasonal')
    t=read('groups_202412')
    for key,title in [('category','IUCN management category'),('no_take','Reported no-take status')]:
        g=t[t.kind==key].sort_values('hours')
        fig,(a,b)=panel(title,'2024   /   Unions within classes. Classes can overlap. Reported status alone cannot establish a violation.',2,(13,6.5))
        fig.subplots_adjust(left=.19,wspace=.22)
        for ax,col,c,u in [(a,'hours',teal,'Thousands of apparent hours'),(b,'density',coral,'Hours per marine km²')]:
            ax.grid(False);ax.barh(np.arange(len(g)),g[col]/(1000 if col=='hours' else 1),color=c)
            ax.set_yticks(range(len(g)),g.label if ax is a else ['']*len(g))
            ax.set_xlabel(u)
        save(key)
def gradients():
    t=pd.read_csv(root/'Results/global_bands.csv')
    w=read('pa_bands')
    w['boundary']='pa'
    g=pd.concat([t,w])
    g=g[(g.km!='200+')&(g.side!='separate')]
    fig,axes=panel('Apparent effort near marine boundaries','Annual apparent hours per available marine km²   /   Linear axes differ by panel. The first band is resolution-sensitive.',3,(15,6.3))
    for a,(key,name,ins,outs) in zip(axes,[('eez','EEZ limits','Regular EEZ','High seas'),('high','High-seas perimeter','High seas','Regular EEZ'),('pa','Protected-area union','Inside','Outside')]):
        a.axvspan(-.35,.35,alpha=.15,color=coral)
        for side,c,label in [('inside',teal,ins),('outside',coral,outs)]:
            d=g[(g.boundary==key)&(g.side==side)]
            a.plot(range(5),d.hours_km2,marker='o',lw=2,color=c,label=label)
        a.set_ylim(bottom=0,top=a.get_ylim()[1]*1.3)
        a.set_title(name,loc='left',fontsize=12)
        a.set_xticks(range(5),['0–10','10–25','25–50','50–100','100–200'],rotation=22,fontsize=9)
        a.legend(frameon=False,ncol=2,loc='upper center',fontsize=9)
        a.set_xlabel('Distance band (km)')
    save('gradients')
def regional():
    cases=read('cases')
    cells=gp.read_file(gis/'case_cells.gpkg')
    pa=gp.read_file(gis/'protection.gpkg')
    land=gp.read_file('GIS_Ready/Vectors/v50m_land.shp')
    limits=gp.read_file('GIS_Ready/Vectors/eez_boundaries_v12.gpkg',columns=['LINE_TYPE'])
    limits=limits[~limits.LINE_TYPE.str.contains('baseline|Connection|land',case=False)]
    bins=[0,.1,1,10,50,100,np.inf]
    for r in cases.itertuples():
        k=r.region
        fig,(a,b)=panel(r.center+'    /    '+r.objective,'2024   /   Source grid · Different units by panel. Ivory lines outline protected areas. Dashed lines show maritime limits.',2,(13,7.8))
        fig.subplots_adjust(left=.06,bottom=.19,top=.75,right=.96,wspace=.08)
        x,y,X,Y=extent(k)
        window=s.box(x,y,X,Y)
        # Dissolve display facets to remove 2° partition seams.
        shapes=s.union_all(pa[pa.intersects(window)].geometry)
        c=cells[(cells.region==k)&(cells.hours>0)]
        for ax in (a,b):
            ax.grid(False)
            if ax is a:
                c.plot(ax=ax,column='density',cmap=ListedColormap(colors),norm=BoundaryNorm(bins,len(colors)),linewidth=0)
            else:
                c=cells[(cells.region==k)&(cells.pa_hours>0)]
                if len(c):c.plot(ax=ax,column='pa_hours',cmap=ListedColormap(colors),norm=BoundaryNorm(bins,len(colors)),linewidth=0)
            land[land.intersects(window)].plot(ax=ax,color='#243a3d',linewidth=0)
            if not shapes.is_empty:gp.GeoSeries([shapes.boundary],crs=4326).plot(ax=ax,color=ivory,linewidth=.55)
            line=limits[limits.intersects(window)]
            if len(line):line.plot(ax=ax,color=coral,linestyle='--',linewidth=.75)
            ax.set_xlim(x,X);ax.set_ylim(y,Y)
            ax.set_aspect(1/np.cos(np.radians((y+Y)/2)))
            ax.set_xticks([x+1,x+5,x+9]);ax.set_yticks([y+1,y+5,y+9])
            ax.tick_params(labelsize=8)
            ax.set_title('Whole wet cell · h/km²' if ax is a else 'Hours assigned inside · h per source cell',fontsize=11)
        for j,(c,l) in enumerate(zip(colors,['>0–0.1','0.1–1','1–10','10–50','50–100','100+'])):
            fig.text(.23+j*.102,.125,'■  '+l,color=c if j>0 else '#6698bf',fontsize=11)
        save('region_'+str(k))
    print('regional plots',len(cases))
def web():
    import rasterio.features as rf
    from PIL import Image
    from rasterio.transform import from_bounds
    target=root/'WebApp'
    shutil.copytree('WebApp',target,dirs_exist_ok=True)
    # Private, static, generalised illustration only. No protected vector endpoint.
    g=gp.read_file(gis/'protection.gpkg').to_crs(3857)
    span=20037508.342789244
    m=rf.rasterize(g.geometry,out_shape=(3072,3072),transform=from_bounds(-span,-span,span,span,3072,3072),dtype='uint8')
    a=np.zeros((3072,3072,4),dtype='u1')
    a[m==1]=[182,154,255,130]
    Image.fromarray(a).save(target/'local/protection.png')
    t=read('annual_202412').iloc[0]
    places=read('cases')
    model=json.loads((target/'local/atlas.json').read_text())
    model['places']=[dict(name=r.center+' · '+r.objective,lat=loc(r.region)[0],lon=loc(r.region)[1],share=r.inside_pct) for r in places.itertuples()]
    model['protected_share']=[float(t.inside_pct)]+read('monthly_202412').inside_pct.tail(12).tolist()
    (target/'local/atlas.json').write_text(json.dumps(model))
    p=target/'index.html'
    txt=p.read_text(encoding='utf8').replace('<label><input type="checkbox" disabled> Protected areas pending access</label>','').replace('<label><input id="hot"',"""<label><input id="pa" type="checkbox"> Protected areas · Dec 2024</label><p id="share" class="tag"></p><p id="study" class="tag"></p><label><input id="hot" """).replace("let limits", """const paPane=map.createPane('protected');paPane.style.zIndex=450;paPane.style.pointerEvents='none'
const paLayer=L.imageOverlay('local/protection.png',[[-85.05113,-180],[85.05113,180]],{pane:'protected',interactive:false})
$('#pa').onchange=e=>{if(e.target.checked)paLayer.addTo(map);else map.removeLayer(paLayer)}
let limits""").replace("$('#total').textContent=", """$('#share').textContent=meta.protected_share[m].toFixed(2)+'% of global hours overlap protected areas · '+names[m]
 $('#total').textContent=""").replace("if(a)map.setView([a.lat,a.lon],6","$('#study').textContent=a?'10° study tile · '+a.share.toFixed(2)+'% of annual hours overlap protected areas':'';if(a)map.setView([a.lat,a.lon],5").replace('<footer>', '<footer>Lavender overlay · Generalised private illustration. Estimated overlaps use source rectangles. Blank does not mean unprotected. UNEP-WCMC and IUCN (2024), <a href="https://www.protectedplanet.net/">Protected Planet</a>, WDPA, December 2024. No inference of legality.<br>')
    p.write_text(txt,encoding='utf8')
    (target/'serve.ps1').write_text('Set-Location $PSScriptRoot\n& "../../.venv/Scripts/python.exe" -B -m http.server 8083 --bind 127.0.0.1\n')
    print('web complete')
if __name__=='__main__':
    import sys
    for fn in (sys.argv[1:] or ['trends','gradients','regional','web']):globals()[fn]()

