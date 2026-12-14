"""Display-only band footprints from cached subcell calculations."""
from aggregate import *
from rasterio.features import shapes
from rasterio.transform import from_origin
import geopandas as gp,shapely as s
from shapely.geometry import shape
gis=P('Phase3/GIS_Ready/Private')
gis.mkdir(parents=True,exist_ok=True)
def publish_layer(kind):
    openfiles=inputs()
    dest=gis/f'{kind}_bands.gpkg'
    ras=np.zeros((1800,3600),'u1')
    for row in range(0,1800,10):
        path=(data/'Restricted/202412/Data/pa' if kind=='pa' else data/kind)
        with np.load(path/f'{row:04}.npz') as f:band=f['centroid'].reshape(10,3600)
        idx=row//20
        if kind=='pa':
            m=np.load(data/'Restricted/202412/mask'/f'{idx:02}.npz')['m']
            z=m[5+row%20*10:100+row%20*10:10,5::10]
            w=readstripe(openfiles[3],row)[:,:,5,5]==0
            side=np.where(z,1,2)*w
        else:
            def point(f):return f.read(1,window=rio.windows.Window(0,row*10,36000,100))[5::10,5::10]
            eez,multi,hs,dry=map(point,openfiles)
            first=(eez==1)&(multi==1)&(hs==0)
            second=(hs==1)&(eez==0)
            if kind=='high':first,second=second,first
            side=np.where(first,1,np.where(second,2,0))*(dry==0)
        ras[row:row+10]=np.where((side>0)&(band<5),band+1+5*(side-1),0)
    for f in openfiles:f.close()
    transform=from_origin(-180,90,.1,.1)
    with rio.open(gis/f'{kind}_distance.tif','w',driver='GTiff',width=3600,height=1800,count=1,dtype='uint8',nodata=0,crs=4326,transform=transform,compress='deflate') as tif:tif.write(ras,1)
    geoms=[];codes=[]
    for geom,val in shapes(ras,mask=ras!=0,transform=transform):
        geoms.append(shape(geom))
        codes.append(int(val))
    classes=pd.DataFrame({'code':codes})
    classes['side']=np.where(classes.code<=5,'inside','outside')
    classes['band_km']=[band_names[(j-1)%5] for j in codes]
    classes['max_km']=[(10,25,50,100,200)[(j-1)%5] for j in codes]
    g=gp.GeoDataFrame(classes,geometry=geoms,crs=4326)
    if not g.is_valid.all():
        g.geometry=g.make_valid(method='structure',keep_collapsed=False)
    g.to_file(dest,layer=kind+'_bands',promote_to_multi=True,index=False)
    print(kind,len(g),g.is_valid.all(),flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:publish_layer(k)

