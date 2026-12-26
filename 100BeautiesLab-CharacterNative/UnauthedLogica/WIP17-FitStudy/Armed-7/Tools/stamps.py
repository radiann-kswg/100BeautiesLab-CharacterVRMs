from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parents[1]/'Maker-logo'),str(here.parents[1]/'WIP10')]
from paths import master,read,contours,sh,np
from shapely import affinity as af

work=Path(sys.argv[1])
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
def glyphs(src,prefix,n):
    items=row(src,prefix+'1'+n[1:])
    if n.startswith('3'):
        old=items[-3]
        three=row(src,prefix.replace('RU','')+'30')[-2]
        t=(old.bounds[3]-old.bounds[1])/(three.bounds[3]-three.bounds[1])
        three=af.scale(three,t,t,origin=(0,0))
        items[-3]=af.translate(three,old.bounds[2]-three.bounds[2],old.bounds[1]-three.bounds[1])
        items[:-3]=[af.translate(j,items[-3].bounds[0]-old.bounds[0]) for j in items[:-3]]
    return items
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

src=json.loads((work/'type.json').read_text())
def lettering(t):
    geos=sh.polygons(np.asarray(src[t]))
    return sh.union_all(geos).simplify(.012)
out={}
for n in ('82','89','93','124','189','225','280'):
    for side in (1,-1):
        body=sh.box(-73,-43,73,43)
        if side>0:
            sect=[(place(mark,0,11,80,56),.60,.16,1),(place(lettering('АМ-ЛГ 7274ИС'+n),0,-30,136,17),.42,.085,1),(sh.box(-66,-20,66,-19),.25,.1,3)]
        else:
            sect=[(sh.union_all([place(lettering('72'),-46,15,37,27),place(lettering('74'),-46,-15,37,27),place(lettering(n),21,0,92,57)]),.5,.14,1)]
        out[n+str(side)]=mesh_parts(body,sect)[0]
(work/'stamps.json').write_text(json.dumps(out))
