"""Optional 2023 tile preparation while 2024 is running. No results are finalised here."""
from overlay import *
import overlay
class StripGrid(Grid):
    def areas(self,g):
        if s.get_num_coordinates(g)<1000:return super().areas(g)
        a=np.zeros((20,20))
        for i in range(20):
            strip=s.clip_by_rect(g,self.x[0]-1.,self.y[i+1],self.x[-1]+1.,self.y[i])
            if strip.is_empty:continue
            for j in range(20):
                a[i,j]=s.clip_by_rect(strip,self.x[j],self.y[i+1]-.1,self.x[j+1],self.y[i]+.1).area*1e-6
        if abs(a.sum()-g.area*1e-6)>max(.00001,g.area*1e-13) or (a-self.full).max()>.0001:
            return super().areas(g)
        return a
if __name__=='__main__':
    overlay.Grid=StripGrid
    class Cache(Compute):
        def finish(self):print('Independent 2023 tile cache ready')
        def one(self,k,keys):
            if (private/'annual_202412.csv').exists():
                self.db.commit()
                raise SystemExit('Handing remaining tiles to primary process')
            return super().one(k,keys)
    if not (private/'annual_202412.csv').exists():Cache('202312').run()

