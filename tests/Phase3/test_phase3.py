from pathlib import Path as P
import json,hashlib,sys,sqlite3,math
import numpy as np,pandas as pd,shapely as s
import pytest
sys.path.insert(0,str(P('Phase3/Python_Scripts').resolve()))
from water import Grid,section,folder,base,project,xe,ye
from overlay import union
from aggregate import rows_area
r=P('Phase3/Results')
p=r/'Restricted'
def frame(name):return pd.read_csv(p/(name+'.csv'))
def test_unchanged_phase2():
    manifest=pd.read_csv(r/'phase2_hashes.csv')
    for row in manifest.itertuples():
        f=P(row.file)
        assert f.stat().st_size==row.bytes,str(f)
        with f.open('rb') as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==row.sha256,str(f)
def test_replay():
    j=json.loads((r/'review.json').read_text())
    assert j['density']['n']==538 and j['hours']['n']==533
    assert j['density']['before_pct']<50<j['density']['after_pct']
    assert j['observed']==155143 and j['zero_cells']==47861
    assert j['density']['primary']==465 and j['density']['both']==461
    for stat in ['hours','density']:
        pd.testing.assert_frame_equal(pd.read_csv(r/('robustness_'+stat+'.csv')),pd.read_csv('Results/robustness_'+stat+'.csv'),check_exact=True)
    assert pd.read_csv(r/'h3_check.csv').residual.abs().max()<1e-4
def test_djf():
    m=pd.read_csv('Results/monthly.csv').set_index('period').hours
    comp=pd.read_csv(r/'calendar_check.csv',index_col=0)
    for yr in [2023,2024]:
        assert comp.loc[yr,'season_minus_calendar']==pytest.approx(m[f'{yr-1}-12']-m[f'{yr}-12'])
def test_disjoint_maritime():
    j=pd.read_csv(r/'jurisdiction.csv')
    v=json.loads((r/'balance.json').read_text())
    for col in ['whole_cell_hours','center_hours','wet_hours']:
        assert abs(j[col].sum()-v['total'])<1e-5
    g=pd.read_csv(r/'global_bands.csv')
    assert len(g.boundary.unique())==2
    for kind,t in g.groupby('boundary'):
        assert abs(t.hours.sum()+v['dry_hours']-v['total'])<1e-4
        assert math.isclose(math.fsum(t.marine_km2),v['water_km2'],rel_tol=1e-12,abs_tol=1e-5)
        assert (t.observed_km2<=t.marine_km2+.00001).all()
        assert not t.duplicated(['zone','km']).any()
def test_projection():
    a=rows_area()
    np.testing.assert_allclose(np.outer(a.sum(axis=1),np.full(1,10.)),np.outer(-np.diff(ye),np.diff(xe)[:1])*1e-6,rtol=1e-8)
def test_union_and_fraction():
    g=Grid(8190)
    b=g.box.bounds
    left,bottom,right,top=b
    width=right-left
    poly=union([s.box(left,bottom,left+.4*width,top),s.box(left+.2*width,bottom,left+.752*width,top)])
    weights=g.areas(poly)
    assert weights.sum()==pytest.approx(.752*g.full.sum())
    np.testing.assert_allclose(weights[:,15]/g.full[:,15],.04)
    assert not weights[:,16:].any()
@pytest.mark.parametrize('date',['202412','202312'])
def test_sources(date):
    m=json.loads((base/date/'manifest.json').read_text())
    rows=0
    for file in m['files']:
        path=base/date/file['file']
        assert path.stat().st_size==file['bytes']
        with path.open('rb') as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==file['sha256']
        rows+=file['features']
    a=pd.read_parquet(base/date/'attributes.parquet')
    assert rows==m['records']==len(a)
    assert set(a.MARINE.astype(str))=={'1','2'}
    eligible=a[a.classification=='eligible']
    assert set(eligible.PA_DEF.astype(str))=={'1'} and not eligible.STATUS.isin(['Proposed','Not Reported']).any()
    assert {'WDPAID','WDPA_PID','NAME','MARINE','STATUS','STATUS_YR','IUCN_CAT','NO_TAKE'}<=set(a)
@pytest.mark.parametrize('date',['202412','202312'])
def test_conservation(date):
    a=frame('annual_'+date).iloc[0]
    m=frame('monthly_'+date)
    t=frame('seasons_'+date)
    assert abs(a.total-a.inside-a.outside-a.unassigned)<1e-5
    assert abs(m.inside.iloc[1:].sum()-a.inside)<1e-5
    assert abs(t.inside.iloc[0]-m.inside.iloc[:3].sum())<1e-5
    assert abs(t.inside.sum()-a.inside-m.inside.iloc[0]+m.inside.iloc[-1])<1e-5
    w=np.load(folder/'wet.npy',mmap_mode='r')
    g=np.load(folder/'grid.npy',mmap_mode='r')
    pa=np.load(base/date/'area.npy',mmap_mode='r')
    assert np.min(pa)>=0 and np.max(pa-w)<1e-8
    ok=np.isfinite(g)&(w>0)
    total=math.fsum((g[ok]*pa[ok]/w[ok]).tolist())
    assert abs(total-a.inside)<1e-5
    assert abs(a.inside_density-a.inside/a.inside_km2)<1e-10
def test_intersections_vs_geos():
    wet=np.load(folder/'wet.npy',mmap_mode='r')
    db=sqlite3.connect(base/'202412/overlay.sqlite')
    land=sqlite3.connect(folder/'land.sqlite')
    area=np.load(base/'202412/area.npy',mmap_mode='r')
    count=0
    for k,blob in db.execute('select tile,union_wkb from tiles where union_wkb is not null order by tile'):
        active=(area[section(k)]>0)&(area[section(k)]<wet[section(k)]-.001)
        if not active.any() or len(blob)>200000:continue
        g=s.from_wkb(blob)
        m=Grid(k)
        landblob=land.execute('select shape from land where tile=?',(k,)).fetchone()
        dry=s.from_wkb(landblob[0]) if landblob else s.Polygon()
        for i,j in np.argwhere(active)[:3]:
            rect=s.box(m.x[j],m.y[i+1],m.x[j+1],m.y[i])
            direct=rect.difference(dry).intersection(g).area/1e6
            assert abs(direct-area[section(k)][i,j])<.001
            count+=1
        if count>=150:break
    assert count>=150
def test_pa_gradients():
    d=frame('pa_bands')
    ref=frame('annual_202412').iloc[0]
    for side in ['inside','outside']:
        t=d[d.side==side]
        assert len(t)==6 and not t.km.duplicated().any()
        assert abs(t.hours.sum()-ref[side])<1e-4 and abs(t.marine_km2.sum()-ref[side+'_km2'])<1e-4
        np.testing.assert_allclose(t.hours_km2,t.hours/t.marine_km2)
def test_sites_and_regions():
    t=frame('site_rankings')
    assert t.site.is_unique and len(t)==pd.read_parquet(base/'202412/attributes.parquet').query("classification=='eligible'").site.nunique()
    assert t.hours.sum()>=frame('annual_202412').inside.iloc[0]
    assert 3<=len(frame('cases'))<=4
    assert abs(frame('study_tiles').inside.sum()-frame('annual_202412').inside.iloc[0])<1e-4
def test_project():
    j=json.loads(P('Phase3/Documentation/arcgis_audit.json').read_text())
    assert not j['broken'] and len(j['maps'])==10 and j['time_enabled'] and len(j['layouts'])==2

