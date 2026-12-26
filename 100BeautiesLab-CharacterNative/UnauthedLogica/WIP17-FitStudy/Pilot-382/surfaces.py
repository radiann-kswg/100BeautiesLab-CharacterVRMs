"""Retile existing stamp surfaces, preserving every parent. WIP10 numerals by RadianN_kswg (CC BY 4.0)."""
from pathlib import Path
import sys
U=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(U/'WIP10'))
import crowns as cr, shapely as sh, numpy as np
from shapely import affinity
src=cr.open_model(U/'WIP16/series16/7274IS182/7274IS182-WIP.vrm')
poses=cr.posed(src,88)
def tris(k):
    p=src.doc['meshes'][src.nodes[k]['mesh']]['primitives'][0]
    v,f=src.part(p)
    return cr.vworld(v,poses[k][1])[f]
def letters(s,key):
    g=cr.face(s,next(n['mesh'] for n in s.doc['nodes'] if n.get('name')==key))
    return sorted([v for v in sh.get_parts(g) if v.area>.05], key=lambda v:v.bounds[0])
def compose(s,prefix):
    glyphs=letters(s,prefix+'182')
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
out={}
def put(k,n,layout,proj,min_depth=-1e5,merge=False):
    t=tris(k)
    if merge:t=np.concatenate((t,tris(n)))
    q=t@proj
    keep,ink=cr.split(q,layout,q[:,:,2].mean(1)>min_depth)
    out[k]=keep@proj.T
    out[n]=ink@proj.T
I=np.eye(3)
front=I[:,[0,2,1]]*[1,1,-1]
brow=sh.union_all([place(logo,-28,-64,30,31),place(number,18,-64,52,27)])
put('V2_brow','LTI_V2_brow',brow,I,492,True)
plate=affinity.rotate(place(model,172,0,81,9.4),90,origin=(172,0))
put('Armour L pod G029','LTI_V2_L pod',plate,I,425,True)
put('Seat no 182','V2_no 182',place(number,.4,336.2,40,21),front)
for s,k in [(1,'L'),(-1,'R')]:
    put('V2_'+k+' pod window','V2_'+k+' no',place(number,s*166,391,37,17),front)
    side=I[:,[1,2,0]]*[s,1,s]
    put('V2_temple plate'+str(s),'V2_temple no'+str(s),place(number,s*(15+5*s),476.5,37,16),side)
# Segmented carry bus inlaid into the hip sleeves and three independent rear supports.
# Each part follows its original bone. No beam bridging independently moving knees.
def band(k,proj,y,depth):
    t=tris(k)@proj
    keep,ink=cr.split(t,sh.box(-260,y-4,260,y+4),t[:,:,2].mean(1)>depth)
    out[k]=keep@proj.T
    out['Cbus '+k]=ink@proj.T
for i in range(4):
    side=1 if i in (1,3) else -1
    band('V2_group%d hip ring'%i,I[:,[1,2,0]]*[side,1,side],214,126)
# Carry continues inside the waist, not across the free sweep of a foot.
t=tris('V2_hip beam')
for s in [-1,1]:
    proj=I[:,[1,2,0]]*[s,1,s]
    q=t@proj
    keep,track=cr.split(q,sh.box(-90,210,90,218),q[:,:,2].mean(1)>35)
    out['Cbus rail '+str(s)]=track@proj.T
    t=keep@proj.T
out['V2_hip beam']=t
for key in ('Bar LH','Prow R','Bar RH'):
    band(key+' | V2_hip beam',I[:,[0,2,1]]*[-1,1,1],214,91)
for k,v in out.items():print(k,len(v),np.round(v.min((0,1)),2),np.round(v.max((0,1)),2))
with Path(sys.argv[1]).open('xb') as f:np.savez(f,**out)
