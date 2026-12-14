"""Distance to nearest sampled maritime limit on the authalic sphere. Densify every chord to <=1km."""
from pathlib import Path as P
import math,numpy as np,time,json
from scipy.spatial import cKDTree
import shapely as s,pyogrio
R=6371.0071809
root=P('Phase3')
src=P('GIS_Ready/Vectors')
cuts=np.array([10.,25.,50.,100.,200.])
def xyz(x,y):
    x=np.radians(x)
    y=np.radians(y)
    return np.stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)],axis=-1)*R
def sample(kind):
    if kind=='eez':
        a=pyogrio.read_dataframe(src/'eez_boundaries_v12.gpkg')
        lines=a.loc[~a.LINE_TYPE.str.lower().str.contains(r'baseline|connection|\(land\)')].geometry
    elif kind=='high':
        lines=pyogrio.read_dataframe(src/'high_seas.gpkg').boundary
    else:raise ValueError(kind)
    geom=s.get_parts(s.get_parts(lines.values))
    # Reduce redundant fine vertices before 1-km sampling. At most ~56 m angular tolerance.
    geom=s.simplify(geom,.0005,preserve_topology=False)
    xy,idx=s.get_coordinates(geom,return_index=True)
    good=idx[1:]==idx[:-1]
    if kind=='high':
        edge=np.isclose(np.abs(xy[:,0]),180,rtol=0,atol=1e-7)
        good&=~(edge[1:]&edge[:-1])
        good&=np.abs(np.diff(xy[:,0]))<180
        good&=~((xy[1:,1]>89.999999)&(xy[:-1,1]>89.999999))
    vec=xyz(*xy.T)
    left=vec[:-1][good]
    right=vec[1:][good]
    n=np.maximum(1,np.ceil(np.linalg.norm(right-left,axis=1)/.999)).astype(int)
    assert n.max()<1500,n.max()
    a=np.repeat(left,n,axis=0)
    f=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n))/np.repeat(n,n)
    v=a+(np.repeat(right,n,axis=0)-a)*f[:,None]
    v*=R/np.linalg.norm(v,axis=1)[:,None]
    print(kind,len(lines),len(v),n.max(),flush=True)
    return np.vstack((v,right))
def great(tree,pts):
    chord=tree.query(pts,workers=4,distance_upper_bound=210)[0]
    return 2*R*np.arcsin(np.minimum(chord/(2*R),1.))
def compute(kind):
    start=time.monotonic()
    dest=root/'Data'/kind
    dest.mkdir(exist_ok=True)
    tree=cKDTree(sample(kind),leafsize=12)
    # First query 0.1 degree cells. Maximum distance centre to any subcell <7.1 km.
    subx=np.tile(np.arange(10)*.01-.045,10)
    suby=np.repeat(.045-np.arange(10)*.01,10)
    for row in range(0,1800,10):
        name=dest/f'{row:04}.npz'
        if name.exists():continue
        x=np.tile(np.arange(3600)/10-179.95,10)
        y=np.repeat(89.95-np.arange(row,row+10)/10,3600)
        d=great(tree,xyz(x,y))
        block=np.broadcast_to(np.searchsorted(cuts,d,side='right')[:,None],(36000,100)).astype('u1')
        changes=np.where(np.min(abs(d[:,None]-cuts),axis=1)<=7.2)[0]
        for k in range(0,len(changes),512):
            q=changes[k:k+512]
            nearest=great(tree,xyz(x[q,None]+subx,y[q,None]+suby))
            block[q]=np.searchsorted(cuts,nearest,side='right')
        np.savez_compressed(name,code=block.reshape(10,3600,10,10),centroid=np.searchsorted(cuts,d,side='right').astype('u1'))
        if row%100==0:print(kind,row,len(changes),time.monotonic()-start,flush=True)
    print(kind,'done',time.monotonic()-start,flush=True)
if __name__=='__main__':
    for kind in ['high','eez']:compute(kind)

