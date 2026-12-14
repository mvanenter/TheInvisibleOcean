"""Tile kernel. Inputs must already be validated, projected and clipped to one disjoint analysis tile."""
import shapely as s
from Python_Scripts.spatial import bands,conserve
import pandas as pd

def allocate(water,grids,sites,zones,edges):
    # grids holds disjoint metric polygons and aggregate weights for ONE period.
    # water covers the complete denominator, including unobserved cells.
    g=list(grids)
    cells=[p.intersection(water) for p,h in g]
    if any(c.area<=0 for c in cells):raise ValueError('Investigate land-only cells')
    tree=s.STRtree(cells)
    rows=[]
    def record(family,name,shape):
        area=shape.area/1e6
        covered=0
        total=0
        for i in tree.query(shape):
            a=shape.intersection(cells[i]).area
            covered+=a
            total+=g[i][1]*a/cells[i].area
        if covered>shape.area+max(.001,shape.area*1e-9):raise ValueError('Overlapping source cells')
        rows.append([family,name,area,covered/1e6,total if covered else None,total/area if covered and area else None])
        return total
    for family,polys in [('PA',sites),('EEZ',zones)]:
        union=s.union_all(list(polys.values()))
        inside=record(family,'inside',water.intersection(union))
        outside=record(family,'outside',water.difference(union))
        conserve(sum(h for p,h in g),inside+outside)
        if family=='PA':
            for key,shape in polys.items():record('site',key,water.intersection(shape))
        if family in edges:
            for km,a,b in bands(water,union,edges[family]):
                record(family+'_inner',km,a)
                record(family+'_outer',km,b)
    return pd.DataFrame(rows,columns=['family','label','marine_km2','observed_km2','hours','hours_per_marine_km2'])

