from pathlib import Path
import json,pandas as pd,numpy as np,h3,geopandas as gp
from Python_Scripts.effort import raw,sha,base,connect
def csv(name):return pd.read_csv('Results/'+name+'.csv')
def test_archives():
    t=pd.read_csv('Documentation/gfw_manifest.csv')
    assert len(t)==6
    for r in t.itertuples():
        assert sha(raw/r.name,'md5')==r.md5
def test_valid_months():
    v=csv('validation')
    assert v.period.tolist()==list(pd.period_range('2022-01','2024-12',freq='M').astype(str))
    assert v.passed.all() and (v.rows==v.accepted).all() and v.duplicate_keys.sum()==v.rejected.sum()==0
    np.testing.assert_allclose(v.fishing_hours,csv('monthly').hours,rtol=1e-10)
    for r in (3,4,5):assert v[f'r{r}_delta'].abs().max()<1e-5
def test_annual():
    a=csv('annual')
    raw=csv('independent')
    for r in (3,4,5):
        d=raw[raw.resolution==r].sort_values('year')
        np.testing.assert_array_equal(a.rows,d.rows)
        np.testing.assert_allclose(a.hours,d.source_hours,rtol=1e-11)
    for group in ('gear','quarter'):
        np.testing.assert_allclose(csv(group).groupby('yr').hours.sum(),a.hours)
    assert csv('season').complete.sum()==11
def test_center_and_bounds():
    db=connect()
    for file in sorted(base.glob('20??-??.parquet')):
        sample=db.sql(f"select iy,ix,h3,h4,h5 from '{file.as_posix()}' limit 250").fetchall()
        for y,x,*keys in sample:
            for r,k in enumerate(keys,3):assert h3.latlng_to_cell(y/10+.05,x/10+.05,r)==h3.int_to_str(k)
    db.close()
def test_effort_and_gear():
    d=csv('atlas2024')
    assert d.h3_id.is_unique and d.h3_id.map(h3.is_valid_cell).all()
    np.testing.assert_allclose(d.hours/d.km2,d.density)
    assert ((d.gear=='none')==(d.hours==0)).all()
    db=connect()
    sample=d.nlargest(100,'hours')
    ids=','.join(str(h3.str_to_int(k)) for k in sample.h3_id)
    q=db.sql(f"select h4,gear,sum(effort) as h from 'Data/Processed/v3/h3/2024-*.parquet' where h4 in ({ids}) group by all order by h desc").fetchall()
    lookup={}
    for k,g,v in q:lookup.setdefault(h3.int_to_str(k),g)
    assert (sample.gear==sample.h3_id.map(lookup)).all()
def test_statistics():
    d=csv('atlas2024')
    assert (d.hot==(d.d_q<=.05)).all()
    assert d.loc[d.observed_months<12,'d_q'].isna().all()
    for f in ('hours','density'):
        t=csv('hotspots_'+f).sort_values('p')
        assert t.q.is_monotonic_increasing and t.q.between(0,1).all()
        assert (t.q>=t.p-1e-12).all()
def test_allocations():
    t=csv('allocation')
    assert sorted(t.resolution)==[3,4,5]
    np.testing.assert_allclose(t.weighted_hours,t.hours,rtol=1e-11)
    for r in (3,4,5):
        z=pd.read_parquet(f'Results/weighted_r{r}.parquet')
        np.testing.assert_allclose([z.center.sum(),z.weighted.sum()],t.hours.iloc[0])
def test_gis_and_web():
    folder=Path('WebApp/local')
    meta=json.loads((folder/'atlas.json').read_text())
    values=np.fromfile(folder/'values.bin',dtype='f4').reshape(-1,16)
    ids=(folder/'ids.txt').read_text().splitlines()
    d=csv('atlas2024').sort_values('h3_id')
    assert ids==d.h3_id.tolist() and len(d)==meta['n']
    np.testing.assert_allclose(np.nansum(values[:,4:].astype(float),axis=0),meta['totals'],rtol=1e-6)
    np.testing.assert_allclose(np.nansum(values[:,4:].astype(float),axis=1),d.hours,rtol=1e-6)
    assert np.isnan(values[:,4:]).any() and (values[:,4:]==0).any()
    assert [meta['gears'][int(i)] for i in values[:,3]]==d.gear.tolist()
    g=gp.read_file('GIS_Ready/Vectors/Effort.gpkg',columns=['gear','h3_id','hours'],ignore_geometry=True).sort_values('h3_id')
    np.testing.assert_array_equal(d.gear,g.gear)
    audit=json.loads(Path('Documentation/audit_phase2.json').read_text())
    assert not audit['broken'] and len(audit['layers'])==9 and len(audit['frames'])==4

def test_maritime():
    d=csv('jurisdiction_screen')
    np.testing.assert_allclose(d.hours.sum(),csv('annual').hours.iloc[-1])
    assert d.positive_grid_cells.sum()==csv('allocation').source_cells.iloc[0]
    assert {'Unmatched','Joint regime','Overlapping claim','High seas'}<=set(d.category)
    audit=json.loads(Path('Documentation/final_audit.json').read_text())
    assert not audit['broken'] and audit['time_enabled'] and len(audit['layers'])==9
    assert any('Maritime boundaries' in k for k in audit['layers'])
    full=json.loads(Path('Documentation/eez_source.json').read_text())
    for layer in full['layers']:
        assert sha(Path(layer['file']))==layer['sha256']
    bounds=json.loads(Path('Documentation/high_seas_source.json').read_text())['normalised_extent']
    np.testing.assert_allclose(bounds,[-180,-85.5625,180,90])
def test_coastal_guard():
    wet=csv('coastal')
    assert wet.water_share.between(0,1).all() and wet.loc[wet.water_share<.25,'wet_density'].isna().all()
    np.testing.assert_allclose(wet.wet_km2,wet.water_share*wet.km2,atol=1e-10)

