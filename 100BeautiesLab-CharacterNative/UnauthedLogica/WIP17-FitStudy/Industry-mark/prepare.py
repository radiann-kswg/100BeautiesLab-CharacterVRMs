"""Convert the actual SVG and the author's GLB letters into recessed plate faces.
The source WIP17 armor lives outside this checkout. No model is rebuilt here.
"""
from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'Maker-logo'),str(here.parents[1]/'WIP10')]
from paths import master,read,contours,sh,np
from shapely import affinity as af
import crowns as cr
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
plate=sh.Polygon([(253.02,14.3),(253.02,70.6277),(454.2331,204.16),(542.52,204.16),(542.52,14.3)])
data={}
for n in ('181','182','381','382'):
    code=glyphs(cr.models,'ModelRU',n)
    no=glyphs(cr.numerals,'Brand',n)
    assert len(code)==14 and len(no)==3
    identity=place(sh.union_all(code),404,43,242,27)
    emblem=place(mark,469,127,118)
    line=sh.box(283,66,525,67.6)
    data[n+'+']=mesh_parts(plate,[(emblem,.60,.22,1),(identity,.42,.13,1),(line,.25,.11,3)])
    num=place(sh.union_all(no),0,82,118,68)
    num=af.translate(num,-444-num.bounds[0])
    a=place(combine(code[5:7],.55),-486,108,56)
    b=place(combine(code[7:9],.55),-486,58,57)
    data[n+'-']=mesh_parts(af.scale(plate,-1,1,origin=(0,0)),[(sh.union_all([a,b,num]),.50,.2,1)])
    print(n,[(k,len(data[n+k][0]),data[n+k][1]) for k in '+-'])
# Analytic handles for the editable tool, no font or raster embedding.
lines={}
for k,c in read(master):
    lines[k]=[[op,pts.tolist()] for op,pts in c]
tool=[list(s.exterior.coords)[:-1] for s in place(mark,0,0,100).geoms]
(work/'recess.json').write_text(json.dumps({'curves':lines,'panels':data,'tool':tool}),encoding='utf8')
