"""Stratified integration for a disjoint nearest-edge partition with exact parent-cell marine allocations."""
from aggregate import *
import os
src=data/'Restricted'/'202412'
def reconcile(wt,g,target):
    est=wt.sum(axis=(2,3))
    norm=np.divide(target,est,out=np.zeros_like(target),where=est>0)
    values=wt*norm[:,:,None,None]
    unresolved=np.where(est==0,target,0)
    np.testing.assert_allclose(values.sum(axis=(2,3))+unresolved,target,atol=1e-8)
    return values,unresolved
def main():
    grid=np.load(data/'grid.npy',mmap_mode='r')
    wet=np.load(data/'wet.npy',mmap_mode='r')
    area=np.load(src/'area.npy',mmap_mode='r')
    land=rio.open(data/'land.tif')
    areas=rows_area()
    col=np.arange(3600,dtype='i4')[None,:,None,None]//100
    result=np.zeros((648,2,6,4))
    fallback=np.zeros((2,2))
    for row in range(0,1800,10):
        ss=slice(row,row+10)
        h=grid[ss]
        observed=np.isfinite(h)
        a=area[ss]
        w=wet[ss]
        factor=np.divide(np.nan_to_num(h),w,out=np.zeros_like(w),where=w>0)
        mask=np.load(src/'mask'/f'{row//20:02}.npz')['m']
        protected=mask[(row%20)*10:(row%20)*10+100].reshape(10,10,3600,10).transpose(0,2,1,3).astype(bool)
        sub=(readstripe(land,row)==0)*areas[ss,None,:,None]
        file=np.load(src/'Data'/'pa'/f'{row:04}.npz')
        band=file['code']
        cent=file['centroid'].reshape(10,3600)
        for i,(side,target) in enumerate(((protected,a),(~protected,w-a))):
            wt,missing=reconcile(sub*side,band,target)
            fallback[i]+=[missing.sum(),(missing*factor).sum()]
            # When no quadrature point resolves a fragment, use its source-centre distance.
            c=col*6+band
            key=col[:,:,0,0]*6+cent
            targetrow=result[row//100*36:row//100*36+36,i,:,:]
            for j,scale in enumerate((factor,np.ones_like(h),observed)):
                agg=bins(c,wt*scale[:,:,None,None],216)+bins(key,missing*scale,216)
                targetrow[:,:,j]+=agg.reshape(36,6)
            targetrow[:,:,3]+=bins(key,target*factor,216).reshape(36,6)
        if row%200==0:print(row,flush=True)
    np.save(src/'regional_pa.npy',result)
    totals=result.sum(axis=0)
    ref=pd.read_csv(out/'Restricted/annual_202412.csv').iloc[0]
    np.testing.assert_allclose(totals.sum(axis=1)[:,0],[ref.inside,ref.outside],rtol=1e-9)
    np.testing.assert_allclose(totals.sum(axis=1)[:,1],[ref.inside_km2,ref.outside_km2],rtol=1e-9)
    r=[]
    for k,values in enumerate([totals]+list(result),start=-1):
        for i,side in enumerate(['inside','outside']):
            for j,name in enumerate(band_names):
                e,w,o,cen=values[i,j]
                if w:r.append((k,side,name,e,w,o,e/w,e/o if o else np.nan,cen))
    q=pd.DataFrame(r,columns=['region','side','km','hours','marine_km2','observed_km2','hours_km2','hours_observed_km2','center_band_hours'])
    q[q.region<0].to_csv(out/'Restricted/pa_bands.csv',index=False)
    q[q.region>=0].to_csv(out/'Restricted/regional_pa.csv',index=False)
    print(q[q.region<0].to_string())
    print('Unresolved subpixel area km2, hours',fallback)
    np.savetxt(out/'Restricted/band_fallback.csv',fallback,delimiter=',',header='km2,hours')
    print('PASS')
if __name__=='__main__':main()

