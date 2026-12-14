"""Dissolved protected-area edge samples and inside subcell mask. Private storage only."""
from water import *
from scan import events
from distance import xyz,R
import distance
import os
src=base/'202412'
def prepare():
    start=time.monotonic()
    db=sqlite3.connect(src/'overlay.sqlite')
    dest=src/'mask'
    dest.mkdir(exist_ok=True)
    edge=[]
    for row in range(90):
        blocks=np.zeros((200,36000),dtype='u1')
        for k,wkb,lines in db.execute('select tile,union_wkb,border from tiles where tile>=? and tile<? and union_wkb is not null',(row*180,(row+1)*180)):
            geom=s.from_wkb(wkb)
            poly=s.transform(geom,inverse.transform,interleaved=False)
            v=events(poly).reshape(-1,2)
            for a,b in v:
                y,col=divmod(int(a),36001)
                if y//200==row:blocks[y-row*200,col:int(b%36001)]=1
            boundary=s.from_wkb(lines)
            if boundary.is_empty:continue
            lines2=s.get_parts(s.get_parts(boundary))
            lines2=lines2[s.get_type_id(lines2)==1]
            if not len(lines2):continue
            xy,ids=s.get_coordinates(s.simplify(lines2,.001,preserve_topology=False),return_index=True)
            valid=(ids[1:]==ids[:-1])&(np.abs(np.diff(xy[:,0]))<180)
            if not valid.any():continue
            v=xyz(*xy.T)
            a=v[:-1][valid]
            b=v[1:][valid]
            n=np.maximum(1,np.ceil(np.linalg.norm(b-a,axis=1)/.999)).astype(int)
            f=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n))/np.repeat(n,n)
            q=np.repeat(a,n,axis=0)+np.repeat(b-a,n,axis=0)*f[:,None]
            points=np.vstack((q,b))
            points*=R/np.linalg.norm(points,axis=1)[:,None]
            # Thin clusters to a single point per 250 m Cartesian cube.
            _,ind=np.unique(np.floor(4*points).astype('i4'),axis=0,return_index=True)
            edge.append(points[ind].astype('f4'))
        np.savez_compressed(dest/f'{row:02}.npz',m=blocks)
        if row%10==0:print('row',row,round(time.monotonic()-start,1),flush=True)
    a=np.vstack(edge)
    print('edge samples',len(a),time.monotonic()-start,flush=True)
    np.save(src/'edge.npy',a)
if __name__=='__main__':
    if not (src/'edge.npy').exists():prepare()
    distance.sample=lambda kind:np.load(src/'edge.npy',mmap_mode='r')
    distance.root=src
    (src/'Data').mkdir(exist_ok=True)
    distance.compute('pa')

