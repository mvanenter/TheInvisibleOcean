"""Vector intersections in equal area. Every tile is exactly 20 x 20 original grid rectangles."""
from water import *
from collections import defaultdict,Counter
import pandas as pd,json,hashlib,traceback,sys
result=P('Phase3/Results')
private=result/'Restricted'
private.mkdir(exist_ok=True)
def union(arr):
    if len(arr)==1:return arr[0]
    if not arr:return s.Polygon()
    try:return polygon(clean(s.union_all(arr)))
    except s.errors.GEOSException:return polygon(clean(s.union_all(arr,grid_size=.001)))
def overlap(a,b,op):
    try:return op(a,b)
    except s.errors.GEOSException:return op(a,b,grid_size=.001)
def splitnames(site):
    return ' | '.join(sorted({str(v) for v in site if v and not pd.isna(v)}))
class Compute:
    def __init__(self,date):
        self.date=date
        self.primary=date=='202412'
        self.dst=base/date
        self.src=sqlite3.connect(self.dst/'pieces.sqlite',timeout=90)
        self.db=sqlite3.connect(self.dst/'overlay.sqlite')
        self.db.executescript('''create table if not exists tiles(tile int primary key, sig text, weights blob, border blob, metrics text, union_wkb blob);''')
        self.land=sqlite3.connect(folder/'land.sqlite')
        self.grid=np.load(folder/'grid.npy',mmap_mode='r')
        self.wet=np.load(folder/'wet.npy',mmap_mode='r')
    def one(self,k,keys):
        sig=hashlib.sha256(str(sorted(keys)).encode()).hexdigest()
        if self.db.execute('select 1 from tiles where tile=? and sig=?',(k,sig)).fetchone():return False
        grid=Grid(k)
        w=self.wet[grid.pos]
        h=self.grid[grid.pos]
        factor=np.divide(np.nan_to_num(h),w,out=np.zeros_like(w),where=w>0)
        observed=np.isfinite(h)
        raw=self.land.execute('select shape from land where tile=?',(k,)).fetchone()
        land=s.from_wkb(raw[0]) if raw else None
        groups=defaultdict(list)
        for rec in self.src.execute('select id,shape from geom where tile=?',(k,)):
            i=rec[0]
            if i not in keys:continue
            tag,site,cat,nt=keys[i]
            if tag not in ['unknown','eligible']:continue
            q=polygon(project(s.from_wkb(rec[1])))
            if q.is_empty:continue
            groups[('status',tag)].append(i)
            if self.primary and tag=='eligible':
                groups[('site',site)].append(i)
                groups[('category',cat)].append(i)
                groups[('no_take',nt)].append(i)
            groups[('shape',i)]=q
        cache={}
        border=None
        weights=np.zeros_like(w)
        metrics=[]
        full=None
        for (kind,name),ids in groups.items():
            if kind=='shape':continue
            ii=tuple(sorted(ids))
            if ii not in cache:
                g=union([groups[('shape',i)] for i in ii])
                if land is not None:
                    ocean=polygon(clean(overlap(g,land,s.difference)))
                else:ocean=g
                a=grid.areas(ocean)
                assert np.max(a-w)<.001,(k,kind,np.max(a-w))
                a=np.clip(a,0,w)
                cache[ii]=(g,a)
            g,a=cache[ii]
            metrics.append([kind,name,float(a.sum()),float(a[observed].sum()),float((a*factor).sum())])
            if kind=='status' and name=='eligible':
                weights=a
                if self.primary:
                    full=g.wkb
                    # Remove clip edges and dry segments. A 1 cm margin suppresses tile seams.
                    line=overlap(g.boundary,grid.box.buffer(-.01),s.intersection)
                    if land is not None:line=overlap(line,land,s.difference)
                    border=s.transform(line,inverse.transform,interleaved=False).wkb
        self.db.execute('insert or replace into tiles values(?,?,?,?,?,?)',(k,sig,weights.tobytes(),border,json.dumps(metrics),full))
        return True
    def run(self):
        rows=self.src.execute('select id,site,classification,attrs from parcels').fetchall()
        attrs={}
        for i,site,tag,raw in rows:
            p=json.loads(raw)
            attrs[i]=(tag,site,p.get('IUCN_CAT') or 'Missing',p.get('NO_TAKE') or 'Missing')
        bytile=defaultdict(dict)
        for k,i in self.src.execute('select tile,id from geom'):
            if i in attrs:bytile[k][i]=attrs[i]
        count=0
        start=time.monotonic()
        for k,d in sorted(bytile.items()):
            try:count+=int(self.one(k,d))
            except Exception:
                print('ERROR tile',self.date,k,flush=True)
                raise
            if count and count%50==0:
                self.db.commit()
                if count%250==0:print(self.date,count,len(bytile),time.monotonic()-start,flush=True)
        self.db.commit()
        print(self.date,len(rows),len(bytile),count,round(time.monotonic()-start,1),flush=True)
        if (self.dst/'attributes.parquet').exists() and len(rows)==json.loads((self.dst/'manifest.json').read_text())['records']:
            self.finish()
            return True
        return False
    def finish(self):
        area=np.zeros_like(self.wet)
        rows=[]
        for k,blob,m in self.db.execute('select tile,weights,metrics from tiles'):
            area[section(k)]=np.frombuffer(blob,dtype='f8').reshape(20,20)
            rows+=json.loads(m)
        np.save(self.dst/'area.npy',area)
        metrics=pd.DataFrame(rows,columns=['kind','label','km2','observed_km2','hours']).groupby(['kind','label'],as_index=False)[['km2','observed_km2','hours']].sum()
        metrics['density']=metrics.hours/metrics.km2.where((metrics.km2>0)&(metrics.observed_km2>0))
        metrics.loc[metrics.observed_km2==0,'hours']=np.nan
        metrics['observed_pct']=100*metrics.observed_km2/metrics.km2.where(metrics.km2>0)
        metrics[metrics.kind!='site'].to_csv(private/f'groups_{self.date}.csv',index=False)
        if self.primary:
            attr=pd.read_parquet(self.dst/'attributes.parquet').query("classification=='eligible'")
            site=attr.groupby('site').agg({'NAME':splitnames,'ISO3':splitnames,'IUCN_CAT':splitnames,'NO_TAKE':splitnames,'pid':'nunique'}).reset_index()
            rank=site.merge(metrics[metrics.kind=='site'],left_on='site',right_on='label',how='left')
            rank['rank_hours']=rank.hours.rank(ascending=False,method='min')
            rank['rank_density']=rank.density.rank(ascending=False,method='min')
            rank['small_or_sparse']=(rank.km2<100)|(rank.observed_pct<50)
            rank.sort_values('rank_hours').to_csv(private/'site_rankings.csv',index=False,encoding='utf-8-sig')
        wet=self.wet
        frac=np.divide(area,wet,out=np.zeros_like(area),where=wet>0)
        annual=self.calculate(self.grid,area,frac)
        assert abs(annual['inside']-metrics[(metrics.kind=='status')&(metrics.label=='eligible')].hours.iloc[0])<.00001
        monthly=np.load(folder/'months.npy',mmap_mode='r')
        t=[]
        for i in range(13):
            t.append(dict(period='2023-12' if not i else f'2024-{i:02}',**self.calculate(monthly[i],area,frac)))
        df=pd.DataFrame(t)
        df.to_csv(private/f'monthly_{self.date}.csv',index=False)
        assert abs(df.inside.iloc[1:].sum()-annual['inside'])<.00001
        seasons=[]
        for i,k in enumerate(['DJF','MAM','JJA','SON']):
            three=monthly[3*i:3*i+3]
            g=np.nansum(three,axis=0)
            g[~np.isfinite(three).any(axis=0)]=np.nan
            seasons.append(dict(period=k,**self.calculate(g,area,frac)))
        pd.DataFrame(seasons).to_csv(private/f'seasons_{self.date}.csv',index=False)
        annual['snapshot']=self.date
        pd.DataFrame([annual]).to_csv(private/f'annual_{self.date}.csv',index=False)
        print('PASS',self.date,annual,flush=True)
    def calculate(self,h,area,frac):
        observed=np.isfinite(h)
        total=float(np.nansum(h))
        inside=np.nansum(frac*h)
        outside=np.nansum(np.where(self.wet>0,1-frac,0)*h)
        unassigned=np.nansum(h[self.wet==0])
        residual=inside+outside+unassigned-total
        assert abs(residual)<.00001
        return dict(total=total,inside=inside,inside_pct=100*inside/total,outside=outside,unassigned=unassigned,residual=residual,inside_km2=area.sum(),outside_km2=self.wet.sum()-area.sum(),observed_inside_km2=area[observed].sum(),observed_outside_km2=self.wet[observed].sum()-area[observed].sum(),inside_density=inside/area.sum(),outside_density=outside/(self.wet.sum()-area.sum()))
if __name__=='__main__':
    pending=[Compute(date) for date in (sys.argv[1:] or ['202412','202312'])]
    for cycle in range(300):
        for c in pending.copy():
            if c.run():pending.remove(c)
        if not pending:break
        time.sleep(30)

