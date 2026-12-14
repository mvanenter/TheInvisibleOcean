"""Native GDAL via the isolated environment's pyogrio library. No global GDAL installation."""
from pathlib import Path as P
import os,pyogrio,ctypes as c,time,json
import geopandas as gp
out=P('Phase3/Data')
start=time.monotonic()
lib=next(P(pyogrio.__file__).parents[1].joinpath('pyogrio.libs').glob('gdal-*.dll'))
g=c.CDLL(str(lib.resolve()))
ptr=c.c_void_p
string=c.c_char_p
def bind(name,res,*args):
    fun=getattr(g,name)
    fun.argtypes=args
    fun.restype=res
    return fun
open_ds=bind('GDALOpenEx',ptr,string,c.c_uint,ptr,ptr,ptr)
options=bind('GDALRasterizeOptionsNew',ptr,c.POINTER(string),ptr)
raster=bind('GDALRasterize',ptr,string,ptr,ptr,ptr,c.POINTER(c.c_int))
close=bind('GDALClose',c.c_int,ptr)
free=bind('GDALRasterizeOptionsFree',None,ptr)
bind('GDALSetCacheMax64',None,c.c_longlong)(140000000)
def burn(file,name,extra,step=.01):
    target=out/(name+'.tif')
    if target.exists():return
    tmp=out/(name+'_tmp.tif')
    argv=['-of','GTiff','-ot','Byte','-te','-180','-90','180','90','-tr',str(step),str(step),'-co','COMPRESS=DEFLATE','-co','TILED=YES','-co','SPARSE_OK=YES','-optim','RASTER']+extra
    opts=options((string*(len(argv)+1))(*[a.encode() for a in argv],None),None)
    assert opts
    src=open_ds(str(file).encode(),4,None,None,None)
    assert src
    err=c.c_int()
    ds=raster(str(tmp).encode(),None,src,opts,c.byref(err))
    assert ds and not err.value
    assert close(ds)==0
    close(src)
    free(opts)
    tmp.replace(target)
    print(name,target.stat().st_size,time.monotonic()-start,flush=True)
if __name__=='__main__':
    src=P('GIS_Ready/Vectors')
    burn(src/'high_seas.gpkg','high',['-burn','1'])
    burn(src/'v10m_land.shp','land',['-burn','1'])
