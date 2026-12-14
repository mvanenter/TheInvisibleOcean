"""Compute equivalent rectangular intersections in strips. Fall back to GEOS overlay if a fast clip degenerates."""
from water import *
from overlay import Compute,private
import overlay,sys
class SafeGrid(Grid):
    def areas(self,g):
        try:
            if s.get_num_coordinates(g)<1000:return super().areas(g)
            a=np.zeros((20,20))
            for i in range(20):
                strip=s.clip_by_rect(g,self.x[0]-1.,self.y[i+1],self.x[-1]+1.,self.y[i])
                if strip.is_empty:continue
                for j in range(20):
                    a[i,j]=s.clip_by_rect(strip,self.x[j],self.y[i+1]-.1,self.x[j+1],self.y[i]+.1).area*1e-6
            if abs(a.sum()-g.area*1e-6)<=max(.00001,g.area*1e-13) and (a-self.full).max()<.00001:return a
        except (s.errors.GEOSException,AssertionError) as e:
            print('Full overlay fallback',self.k,type(e).__name__,flush=True)
        boxes=s.box(self.x[None,:-1],self.y[1:,None],self.x[None,1:],self.y[:-1,None])
        a=s.area(s.intersection(boxes,g))*1e-6
        assert abs(a.sum()-g.area*1e-6)<max(.0001,g.area*1e-12)
        return a
overlay.Grid=SafeGrid
if __name__=='__main__':
    if '--cache' in sys.argv:
        class Cache(Compute):
            def finish(self):print('2023 cache ready',flush=True)
            def one(self,k,keys):
                if (private/'annual_202412.csv').exists():
                    self.db.commit()
                    raise SystemExit(0)
                return super().one(k,keys)
        Cache('202312').run()
    else:
        for date in sys.argv[1:] or ['202412','202312']:
            if not (private/('annual_'+date+'.csv')).exists():
                assert Compute(date).run()

