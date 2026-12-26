from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path.append(str(here.parents[2]/'WIP10'))
from paths import master,read,contours,sh,np
from shapely import affinity as af
unit=sys.argv[-1]
work=here.parents[4]/'.cache/wip17/detail27'
master=here.parents[2]/'WIP17-Units10/logo/LogicheskiyRomantica_Industry.svg'
def place(g,x,z,w,h=1e6):
    l,b,r,t=g.bounds
    u=min(w/(r-l),h/(t-b))
    return af.affine_transform(g,[u,0,0,u,x-(l+r)*u/2,z-(t+b)*u/2])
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
    return sh.union_all(sh.polygons(np.asarray(src[t]))).simplify(.012)
k={'05':.53,'06':.63,'14':.48,'93':.55,'124':.58,'225':.45,'280':.43,'20':.87,'27':.51,'30':.53,'112':.75,'273':.75}[unit]
faces=dict.fromkeys(('left','right'),[[-122*k,-74*k],[122*k,-74*k],[122*k,78*k],[-122*k,78*k]])
emblem=place(mark,0,19*k,118*k,103*k)
identity=place(lettering('АМ-ЛГ 7274ИС'+unit),0,-51*k,231*k,26*k)
line=sh.box(-115*k,-37*k,115*k,-35.4*k)
right=sh.union_all([place(lettering(text),x*k,z*k,w*k,h*k) for text,x,z,w,h in [
    ('72',-74,26,65,42),('74',-74,-26,65,42),(unit,41,0,132,83)]])
out={'scale':k,'left':mesh_parts(sh.Polygon(faces['left']),[(emblem,.60,.22,1),(identity,.42,.11,1),(line,.25,.11,3)]),
     'right':mesh_parts(sh.Polygon(faces['right']),[(right,.50,.17,1)])}
print([(side,len(out[side][0]),out[side][1]) for side in faces])
(work/(unit+'.json')).write_text(json.dumps(out))
