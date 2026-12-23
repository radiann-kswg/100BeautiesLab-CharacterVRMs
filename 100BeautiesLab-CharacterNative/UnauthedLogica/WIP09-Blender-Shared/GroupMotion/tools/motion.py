# per-bone motion summary: window (1..88), displacement, rotation, size; rigid-together groups
import sys,numpy as np,collections
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
u=sys.argv[1];R=Rig(f'bl/grp/rig{u}.pkl');F=range(1,89)
X={f:R.xf(f) for f in F}
info={}
for bn in R.objs:
    V=np.vstack([v for _,v,_ in R.bm[bn]]);h=np.c_[V,np.ones(len(V))]
    P={f:(h@X[f][bn].T)[:,:3] for f in F}
    mv=[f for f in range(2,89) if np.abs(P[f]-P[f-1]).max()>0.02]
    d=P[88].mean(0)-P[1].mean(0)
    Rr=X[88][bn][:3,:3]@np.linalg.inv(X[1][bn][:3,:3]);ang=np.degrees(Ro.from_matrix(Rr).magnitude())
    ext=P[88].max(0)-P[88].min(0)
    info[bn]=dict(win=(mv[0]-1,mv[-1]) if mv else None,d=d,ang=ang,ext=ext,diag=np.linalg.norm(ext),c88=P[88].mean(0),c1=P[1].mean(0),names=[n for n,_,_ in R.bm[bn]],nv=len(V))
# rigid groups: relative transform constant over all frames
objs=list(R.objs);par={b:b for b in objs}
def find(a):
    while par[a]!=a: a=par[a]
    return a
for i,a in enumerate(objs):
    for b in objs[i+1:]:
        ok=True
        for f in (1,12,24,30,36,44,52,58,62,70,76,82,88):
            if np.abs(np.linalg.inv(X[f][a])@X[f][b]-np.linalg.inv(X[1][a])@X[1][b]).max()>0.02: ok=False;break
        if ok: par[find(b)]=find(a)
G=collections.defaultdict(list)
for b in objs: G[find(b)].append(b)
print(f'== {u}: bones with mesh {len(objs)}, independent bodies {len(G)}')
rows=[]
for g,l in G.items():
    diag=np.linalg.norm(np.ptp(np.vstack([np.vstack([info[b]["c88"]+info[b]["ext"]/2,info[b]["c88"]-info[b]["ext"]/2]) for b in l]),axis=0))
    i=info[l[0]];rows.append((diag,l,i))
rows.sort(key=lambda r:r[0])
for diag,l,i in rows:
    nm=','.join(sum([info[b]['names'] for b in l],[]))[:70]
    print(f"{diag:6.0f}mm win={str(i['win']):10s} move=({i['d'][0]:6.0f},{i['d'][1]:6.0f},{i['d'][2]:6.0f}) rot={i['ang']:5.0f} bones={len(l):2d} {l[0]:14s} {nm}")
import pickle;pickle.dump(dict(info=info,G=dict(G)),open(f'bl/grp/motion{u}.pkl','wb'))
