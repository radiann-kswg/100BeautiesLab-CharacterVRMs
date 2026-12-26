"""Retile existing stamp surfaces, preserving every parent. WIP10 numerals by RadianN_kswg (CC BY 4.0)."""
from pathlib import Path
import sys
U=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(U/'WIP10'))
import crowns as cr, shapely as sh, numpy as np
from shapely import affinity
src=cr.open_model(U/'WIP16/series16/7274IS181/7274IS181-WIP.vrm')
poses=cr.posed(src,88)
def tris(k):
    p=src.doc['meshes'][src.nodes[k]['mesh']]['primitives'][0]
    v,f=src.part(p)
    return cr.vworld(v,poses[k][1])[f]
def letters(s,key):
    g=cr.face(s,next(n['mesh'] for n in s.doc['nodes'] if n.get('name')==key))
    return sorted([v for v in sh.get_parts(g) if v.area>.05], key=lambda v:v.bounds[0])
def compose(s,prefix):
    glyphs=letters(s,prefix+'181')
    three=letters(s,prefix+'30')[-2]
    old=glyphs[-3]
    shift=three.bounds[2]-old.bounds[2]
    return sh.union_all(
        [affinity.translate(x,three.bounds[0]-old.bounds[0]-shift) for x in glyphs[:-3]]+
        [affinity.translate(three,-shift)]+glyphs[-2:])
def place(g,x,y,w,h):
    l,b,r,t=g.bounds
    a=min(w/(r-l),h/(t-b))
    return affinity.affine_transform(g,[a,0,0,a,x-(l+r)*a/2,y-(b+t)*a/2])
number=compose(cr.numerals,'Brand')
model=compose(cr.models,'Model')
logo=cr.face(cr.maker,0)
badges=sh.union_all([place(logo,-26,-37,32,34),place(number,18,-37,46,27)])
out={}
def cut(t,layout,mask,proj):
    kept,ink=cr.split(t@proj,layout,mask)
    return kept@proj.T,ink@proj.T
I=np.eye(3)
front=I[:,[0,2,1]]*[1,1,-1]
helmet='V2_helmet A'
t=np.concatenate([tris(helmet),tris('LTI_'+helmet)])
t,out['LTI_'+helmet]=cut(t,badges,t[:,:,2].mean(1)>560,I)
strips=sh.union_all([sh.LineString([(x,531),(x+4.6,544),(x+4.6,548)]).buffer(1.75,quad_segs=4) for x in [30,38,46]])
out[helmet],out['Select S0 S1 S2']=cut(t,strips,t[:,:,1].mean(1)<-85,front)
pauldron='Arm181.L.pauldron 0'
t=np.concatenate([tris(pauldron),tris('LTI_'+pauldron)])
out[pauldron],out['LTI_'+pauldron]=cut(t,place(model,166,-30.5,67,7.5),t[:,:,2].mean(1)>393,I)
# Map the new number to the existing raised ceramic seat.
t=tris('Seat no 181')
out['Seat no 381'],out['V2_no 381']=cut(t,place(number,4.4,537.5,34.8,20.4),np.ones(len(t),bool),front)
for k,v in out.items():print(k,len(v),np.round(v.min((0,1)),2),np.round(v.max((0,1)),2))
with Path(sys.argv[1]).open('xb') as f:np.savez(f,**out)
