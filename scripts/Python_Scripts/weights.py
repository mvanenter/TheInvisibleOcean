"""2024 area sensitivity: spherical equal-area midpoint quadrature over each positive 0.1-degree source polygon."""
from Python_Scripts.effort import *
import numpy as np,pandas as pd,math
from collections import defaultdict
def run():
    db=connect()
    assert len(list(base.glob('2024-*.parquet')))==12
    data=db.sql("""select iy,ix,sum(effort) as e from 'Data/Processed/v3/2024-*.parquet' where effort>0 group by iy,ix order by iy,ix""").fetchnumpy()
    db.close()
    total=math.fsum(data['e'])
    conserve(total,sum(json.loads(f.read_text())['fishing_hours'] for f in P('Logs').glob('v3-2024-??.json')))
    summary=[]
    print(len(data['e']),total,flush=True)
    latrows={}
    for y in set(data['iy'].tolist()):
        low,high=map(lambda x:math.sin(math.radians(x)),[y/10,(y+1)/10])
        latrows[y]=[math.degrees(math.asin(low+(high-low)*(i+.5)/4)) for i in range(4)]
    for res in (4,3,5):
        start=time.perf_counter()
        center=defaultdict(float)
        weighted=defaultdict(float)
        retained=0
        assign=hi.latlng_to_cell
        for y,x,e in zip(data['iy'].tolist(),data['ix'].tolist(),data['e'].tolist()):
            k=assign((y+.5)/10,(x+.5)/10,res)
            center[k]+=e
            # Screen the corners of the source rectangle before subcell quadrature
            if all(assign(a,b,res)==k for a in (y/10,(y+1)/10) for b in (x/10,(x+1)/10)):
                retained+=e
                weighted[k]+=e
                continue
            longs=[(x+(i+.5)/4)/10 for i in range(4)]
            for lat in latrows[y]:
                for lon in longs:
                    j=assign(lat,lon,res)
                    weighted[j]+=e/16
                    if j==k:retained+=e/16
        conserve(total,math.fsum(center.values()))
        conserve(total,math.fsum(weighted.values()))
        keys=sorted(set(center)|set(weighted))
        df=pd.DataFrame(dict(h3_id=[hi.int_to_str(k) for k in keys],center=[center.get(k,0.) for k in keys],weighted=[weighted.get(k,0.) for k in keys],km2=[hi.cell_area(k,'km^2') for k in keys]))
        df['cent_density']=df.center/df.km2
        df['area_density']=df.weighted/df.km2
        df.to_parquet(out/f'weighted_r{res}.parquet',index=False)
        n=math.ceil(len(center)*.01)
        common=len(set(df.nlargest(n,'cent_density').h3_id)&set(df.nlargest(n,'area_density').h3_id))
        summary.append(dict(resolution=res,source_cells=len(data['e']),centroid_cells=len(center),weighted_cells=len(weighted),hours=total,weighted_hours=math.fsum(weighted.values()),retained_pct=100*retained/total,net_moved_pct=50*(df.center-df.weighted).abs().sum()/total,top1pct_overlap=100*common/n,seconds=time.perf_counter()-start))
        print(summary[-1],flush=True)
        pd.DataFrame(summary).to_csv(out/'allocation.csv',index=False)
        del df,center,weighted,keys
if __name__=='__main__':run()

