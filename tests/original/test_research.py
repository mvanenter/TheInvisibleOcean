from Python_Scripts.spatial import *
from Python_Scripts.pipeline import clean,connect,validate,report,months
import pytest,json
from pathlib import Path
import pandas as pd

def test_overlap():
    a=box(0,0,10,10)
    assert fraction(a,[box(0,0,6,10),box(4,0,8,10)])==.8
    assert density(0,10)==0 and np.isnan(density(np.nan,10)) and np.isnan(density(1,0))
def test_distance():
    a=box(-250000,0,250000,1000)
    from shapely.geometry import LineString
    r=list(bands(a,box(-250000,0,0,1000),LineString([(0,0),(0,1000)])))
    assert sum(q.area for k,q,p in r)==200000000
    assert r[0][2].area==10000000
    assert 111000<local_projection(0,0,'aeqd')(s.Point(1,0)).x<112000
def test_spatial():
    for lat in [-90,0,90]:
        for r in (3,4,5):
            key=h3.latlng_to_cell(lat,179.999,r)
            geom=cell_polygon(key)
            assert h3.is_valid_cell(key) and geom.is_valid and geom.area<500 and geom.covers(s.Point(179.999,lat))
    with pytest.raises(ValueError):conserve(1,2)
def test_stats():
    assert np.allclose(fdr([.01,.2]),[.02,.2])
    vals=dict(zip(sorted(h3.grid_disk(h3.latlng_to_cell(1,2,4),2)),range(19)))
    assert hotspots(vals,99)==hotspots(vals,99) and len(hotspots(vals,99))==19
    assert not hotspots({k:0 for k in vals})
def test_project():
    a=json.loads(Path('Documentation/audit.json').read_text())
    assert len(a['layers'])==9 and not a['broken'] and all(Path(p).parent.exists() for rows in a['layers'].values() for p in rows)
def test_pipeline(tmp_path,monkeypatch):
    # Isolated arithmetic fixtures, never used as observations
    monkeypatch.chdir(tmp_path)
    for d in ('Logs','Data/Interim','Results','Charts'):Path(d).mkdir(parents=True)
    c=dict(keys=['a','b','g'],columns=dict(lat='a',lon='b',effort='w',gear='g'),anchor='SW',version='3',unit='apparent fishing hours',step=.1,years=[2022,2023,2024],files={})
    for k in ('documentation','quality','release','license','product','classification'):c[k]='test'
    with pytest.raises(ValueError):validate(c)
    dates=months(c['years'])
    c['files']=dict(zip(dates,dates))
    validate(c)
    db=connect()
    f=Path('weights.csv')
    for body in ('0,0,1,x\n0,0,1,x','0,0,,x','90,0,1,x','0,.04,2,x'):
        f.write_text('a,b,w,g\n'+body)
        with pytest.raises(ValueError):clean(db,c,dates[0],f)
    f.write_text('a,b,w,g\n0,0,0,x\n0,0,2,y')
    for m in dates:clean(db,c,m,f)
    report(db,dates)
    assert pd.read_csv('Results/annual.csv').hours.tolist()==[24]*3
    assert pd.read_csv('Results/season.csv').hours.tolist()==[6]*11
    assert pd.read_csv('Results/change.csv').delta.iloc[0]==0
    assert len(list(Path('Charts').glob('*.png')))==4

def test_tile():
    from Python_Scripts.overlay import allocate
    water=box(0,0,100000,10000)
    t=allocate(water,[(water,100)],{'a':box(0,0,40000,10000),'b':box(20000,0,60000,10000)},{'joint':box(0,0,50000,10000)},{'EEZ':s.LineString([(50000,0),(50000,10000)])})
    assert t[t.family=='PA'].hours.tolist()==[60,40]
    assert t[t.family=='site'].hours.sum()==80
    assert t[t.family=='EEZ_outer'].hours.iloc[0]==10
    assert t[t.family=='EEZ_inner'].hours.iloc[0]==10
    assert t[t.family=='EEZ'].hours_per_marine_km2.iloc[0]==.1

