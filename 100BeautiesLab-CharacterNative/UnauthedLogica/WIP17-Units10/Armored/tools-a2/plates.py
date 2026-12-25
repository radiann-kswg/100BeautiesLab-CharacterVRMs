from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path.append(str(here.parents[2]/'WIP10'))
from paths import master,read,contours,sh,np
from shapely import affinity as af
import crowns as cr
unit=sys.argv[-1]
assert unit in ['05','06','14']
work=here.parents[4]/'.cache/units10/armed-a2'/unit
work.mkdir(exist_ok=True,parents=True)
src=here.parents[2]/'WIP09-Blender-Shared/Numerals'
digits=cr.open_model(src/'7274-brand-numerals-penchant.glb')
models=cr.open_model(src/'7274-brand-modelnumbers-penchant.glb')
def row(data,key):
    idx=next(n['mesh'] for n in data.doc['nodes'] if n.get('name')==key)
    return sorted((v.simplify(.005) for v in sh.get_parts(cr.face(data,idx)) if v.area>.1),key=lambda v:v.bounds[0])
def place(g,x,z,w,h=1e6):
    l,b,r,t=g.bounds
    u=min(w/(r-l),h/(t-b))
    return af.affine_transform(g,[u,0,0,u,x-(l+r)*u/2,z-(t+b)*u/2])
def combine(items,gap):
    out=[];left=0
    for a in items:
        out.append(af.translate(a,left-a.bounds[0]))
        left=out[-1].bounds[2]+gap
    return sh.union_all(out)
def mesh_parts(face,sections):
    layers=[];chips=[]
    def cap(g,y,mat):
        tri=sh.constrained_delaunay_triangles(g)
        assert abs(tri.area-g.area)<.0001
        for t in sh.get_parts(tri):
            ring=list(sh.orient_polygons(t).exterior.coords)[:3]
            layers.append([mat,[[x,y(x,z) if callable(y) else y,z] for x,z in ring]])
    for geo,d,b,mat in sections:
        bottom=sh.set_precision(geo,.001)
        rim=sh.set_precision(bottom.buffer(b,join_style='mitre',mitre_limit=2),.001)
        assert rim.is_valid and bottom.is_valid and len(sh.get_parts(rim))==len(sh.get_parts(bottom))
        assert face.contains(rim) and rim.distance(face.boundary)>2.0, (rim.bounds,face.bounds)
        assert all(rim.disjoint(g) for g in chips)
        chips.append(rim)
        inner=set(map(tuple,sh.get_coordinates(bottom)))
        cap(bottom,d,mat)
        cap(sh.difference(rim,bottom),lambda x,z:d if (x,z) in inner else 0,2)
    front=sh.difference(face,sh.union_all(chips),grid_size=0)
    cap(front,0,0)
    return layers,round(face.boundary.distance(sh.union_all(chips)),3)
mark=af.scale(contours(master,.22),1,-1,origin=(0,0))

# Local XY drawing coordinates, z up on the panel. Keep the isolated slash of numeral-zero.
prefix=row(models,'ModelRU181')[:11]
digits2=row(digits,'Brand'+unit)
print(len(prefix),len(digits2),[g.bounds for g in digits2])
number=sh.union_all(digits2)
def scaled(g,h):
    return af.scale(g,h/(g.bounds[3]-g.bounds[1]),h/(g.bounds[3]-g.bounds[1]),origin=(0,0))
prefix=sh.union_all(prefix)
h=prefix.bounds[3]-prefix.bounds[1]
num=scaled(number,h)
code=combine([prefix,af.translate(num,0,prefix.bounds[1]-num.bounds[1])],.75)
k={'05':.81,'06':.56,'14':.64}[unit]
face=sh.box(-128,-77,128,77)
emblem=place(mark,0,19,118)
identity=place(code,0,-51,231,26)
line=sh.box(-115,-37,115,-35.4)
right=sh.union_all([place(rowpart,x,z,w,h1) for rowpart,x,z,w,h1 in [
    (sh.union_all(row(models,'ModelRU181')[5:7]),-74,26,65,42),
    (sh.union_all(row(models,'ModelRU181')[7:9]),-74,-26,65,42),
    (number,41,0,132,83)]])
out={'scale':k,'left':mesh_parts(face,[(emblem,.60,.22,1),(identity,.42,.13,1),(line,.25,.11,3)]),
     'right':mesh_parts(face,[(right,.50,.2,1)])}
(work/'plates.json').write_text(json.dumps(out))
