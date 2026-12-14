"""Fractional allocation of the 0.1 degree GFW grid, preserving measured zeros."""
from pathlib import Path as P
import time,sys,json,numpy as np,pandas as pd
import rasterio as rio
from pyproj import Transformer
import duckdb
root=P('Phase3')
data=root/'Data'
out=root/'Results'
zones=['Unmatched','EEZ single 200NM','Joint regime','Overlapping claim','Multiple EEZ polygons','High seas','EEZ-high seas conflict']
band_names=['0-10','10-25','25-50','50-100','100-200','200+']
def source():
    file=data/'grid.npy'
    if not file.exists():
        db=duckdb.connect(config={'threads':2,'memory_limit':'430MB','temp_directory':'Phase3/Temp/duck','preserve_insertion_order':'false'})
        q=db.sql("""select ix,iy,sum(effort) as hrs from 'Data/Processed/v3/2024-*.parquet' group by ix,iy""").fetchnumpy()
        g=np.full((1800,3600),np.nan)
        g[899-q['iy'],q['ix']+1800]=q['hrs']
        assert abs(np.nansum(g)-pd.read_csv('Results/annual.csv').hours.iloc[-1])<1e-5
        np.save(file,g)
        print('observed, positive, total',np.isfinite(g).sum(),(g>0).sum(),np.nansum(g),flush=True)
        db.close()
    return np.load(file,mmap_mode='r')
def rows_area():
    tr=Transformer.from_crs(4326,'+proj=cea +lat_ts=30 +datum=WGS84 +units=m +type=crs',always_xy=True)
    x,y=tr.transform(np.full(18001,.01),np.linspace(90,-90,18001))
    return (-np.diff(y)*x[:-1]/1e6).reshape(1800,10)
def readstripe(src,row):
    return src.read(1,window=rio.windows.Window(0,row*10,36000,100)).reshape(10,10,3600,10).transpose(0,2,1,3).copy()
def stripe(inputs,row):
    eez,multi,hs,land=[readstripe(f,row) for f in inputs]
    assert (eez<=3).all() and ((multi>0)==(eez>0)).all()
    eez[multi>1]=4
    eez[(hs==1)&(eez>0)]=6
    eez[(hs==1)&(eez==0)]=5
    return eez,land==0
def inputs():
    return [rio.open(data/(n+'.tif')) for n in ('code','count','high','land')]
def bins(code,weight,n):
    return np.bincount(code.ravel(),weights=weight.ravel(),minlength=n)
def sides(kind,z):
    return ('inside' if z==(1 if kind=='eez' else 5) else 'outside' if z==(5 if kind=='eez' else 1) else 'separate')
def main():
    start=time.monotonic()
    grid=source()
    files=inputs()
    for f in files:assert f.shape==(18000,36000) and f.crs.to_epsg()==4326 and f.bounds==(-180,-90,180,90)
    areas=rows_area()
    print('surface area km2',areas.sum()*36000)
    assert abs(areas.sum()*36000-510065621.724)<1
    reg=np.zeros((2,18*36,7,6,3))
    spatial=np.zeros((7,4))
    diag=np.zeros((2,7,6))
    dry=0.
    dry_count=0
    col=np.arange(3600,dtype='i4')[None,:,None,None]//100
    for row in range(0,1800,10):
        h=grid[row:row+10]
        obs=np.isfinite(h)
        h=np.nan_to_num(h)
        z,water=stripe(files,row)
        a=areas[row:row+10,None,:,None]
        all_area=np.broadcast_to(a,water.shape)
        wet=water*a
        denom=wet.sum(axis=(2,3))
        dry+=h[denom==0].sum()
        dry_count+=np.sum((denom==0)&(h>0))
        density=np.divide(h,denom,out=np.zeros_like(h),where=denom>0)
        effort=density[:,:,None,None]*wet
        observed=wet*obs[:,:,None,None]
        np.testing.assert_allclose(effort.sum(axis=(2,3)),np.where(denom>0,h,0),atol=1e-8)
        spatial[:,0]+=bins(z,h[:,:,None,None]*all_area/all_area.sum(axis=(2,3),keepdims=True),7)
        for k,w in enumerate((effort,wet,observed)):spatial[:,k+1]+=bins(z,w,7)
        for j,kind in enumerate(('eez','high')):
            band=np.load(data/kind/f'{row:04}.npz')['code']
            code=(col*7+z)*6+band
            for k,w in enumerate((effort,wet,observed)):
                reg[j,row//100*36:row//100*36+36,:,:,k]+=bins(code,w,36*42).reshape(36,7,6)
            # Sensitivity: assign each source cell to a band by its centre while retaining fractional zone shares.
            center=np.load(data/kind/f'{row:04}.npz')['centroid'].reshape(10,3600,1,1)
            diag[j]+=bins(z*6+center,effort,42).reshape(7,6)
        if row%100==0:print(row,time.monotonic()-start,flush=True)
    np.save(data/'regional.npy',reg)
    comp=pd.DataFrame(spatial,index=zones,columns=['whole_cell_hours','wet_hours','marine_km2','observed_km2'])
    comp['center_hours']=pd.read_csv('Results/jurisdiction_screen.csv').set_index('category').hours.reindex(zones,fill_value=0)
    comp['whole_minus_center']=comp.whole_cell_hours-comp.center_hours
    comp['wet_minus_center']=comp.wet_hours-comp.center_hours
    comp['density']=comp.wet_hours/comp.marine_km2
    comp.loc['No mapped water',['wet_hours','wet_minus_center']]=[dry,dry]
    comp.to_csv(out/'jurisdiction.csv',index_label='zone')
    print(comp.to_string())
    total=float(np.nansum(grid))
    for k in ['whole_cell_hours','center_hours','wet_hours']:assert abs(comp[k].sum()-total)<.0001
    rows=[]
    for j,kind in enumerate(('eez','high')):
        global_=reg[j].sum(axis=0)
        assert abs(global_[:,:,0].sum()+dry-total)<.0001
        np.testing.assert_allclose(global_.sum(axis=1),spatial[:,1:],rtol=1e-9,atol=1e-5)
        np.testing.assert_allclose(diag[j].sum(axis=1),spatial[:,1],rtol=1e-9,atol=1e-5)
        for region,matrix in enumerate([global_]+list(reg[j]),start=-1):
            for z,k in zip(*np.nonzero(matrix[:,:,1])):
                e,a,o=matrix[z,k]
                rows.append((kind,region,zones[z],sides(kind,z),band_names[k],e,a,o,e/a,e/o if o>0 else np.nan,diag[j,z,k] if region==-1 else np.nan))
    t=pd.DataFrame(rows,columns=['boundary','region','zone','side','km','hours','marine_km2','observed_km2','hours_km2','hours_observed_km2','center_band_hours'])
    t[t.region>=0].to_csv(out/'regional_bands.csv',index=False)
    t[t.region<0].to_csv(out/'global_bands.csv',index=False)
    summary=dict(total=total,dry_hours=float(dry),dry_positive_cells=int(dry_count),observed=int(np.isfinite(grid).sum()),zero=int((grid==0).sum()),water_km2=float(spatial[:,2].sum()),observed_km2=float(spatial[:,3].sum()),seconds=time.monotonic()-start)
    (out/'balance.json').write_text(json.dumps(summary,indent=2))
    print(summary,flush=True)
if __name__=='__main__':main()

