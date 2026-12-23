# check a plan: cover segment -> body bone. clash (vs body and vs other moved segments) and lowest z, frames 1..88
import sys;sys.path.insert(0,'bl')
import numpy as np,trimesh,fk,json,collections
R=fk.Rig('bl/core/rig181.pkl')
plan=json.loads(sys.argv[1])  # {"belt3":"Guide001",...} or {"Lbelt4":"Guide009"}
piv=sorted(b for b in R.objs if b.endswith('Pivot'));body=[b for b in R.objs if not b.endswith('Pivot')]
nm={b:R.bm[b][0][0] for b in body}
def tgt(p):
    k=p[:-5]
    if k in plan: return plan[k]
    v=plan[k[1:]]
    if isinstance(v,list): return v[0] if k[0]=='L' else v[1]
    return v
def merged(b):
    V=[];T=[];k=0
    for n,v,t in R.bm[b]: V.append(v);T.append(t+k);k+=len(v)
    return trimesh.Trimesh(np.vstack(V),np.vstack(T),process=False)
M={b:merged(b) for b in R.objs};X1=R.xf(1);out=collections.defaultdict(dict);minz={p:(1e9,0) for p in piv}
for f in range(1,89):
    X=R.xf(f);cm=trimesh.collision.CollisionManager()
    for b in body: cm.add_object(b,M[b],transform=X[b])
    for p in piv:
        b=tgt(p);T=X[b]@np.linalg.inv(X1[b])@X1[p];cm.add_object(p,M[p],transform=T)
        z=(T@np.c_[M[p].vertices,np.ones(len(M[p].vertices))].T).T[:,2].min()
        if z<minz[p][0]: minz[p]=(z,f)
    hit,data=cm.in_collision_internal(return_data=True)
    for c in data:
        a,b=sorted(c.names)
        if not(a.endswith('Pivot') or b.endswith('Pivot')): continue
        if (a.endswith('Pivot') and tgt(a)==b) or (b.endswith('Pivot') and tgt(b)==a): continue
        if a.endswith('Pivot') and b.endswith('Pivot') and tgt(a)==tgt(b): continue
        if c.depth>=1: out[(a,b)][f]=max(out[(a,b)].get(f,0),c.depth)
print('plan',{p[:-5]:nm[tgt(p)] for p in piv})
print('pairs',len(out),'pair-frames',sum(len(v) for v in out.values()),'at1',sum(1 in v for v in out.values()),'at88',sum(88 in v for v in out.values()))
for (a,b),fr in sorted(out.items(),key=lambda kv:-max(kv[1].values())):
    fs=sorted(fr);print(f"  {nm.get(a,a)[:20]:20s} x {nm.get(b,b)[:20]:20s} max {max(fr.values()):5.1f} frames {fs[0]}-{fs[-1]} n {len(fs)}")
print('lowest z',{p[:-5]:(round(z,1),f) for p,(z,f) in minz.items() if z<-0.5})
