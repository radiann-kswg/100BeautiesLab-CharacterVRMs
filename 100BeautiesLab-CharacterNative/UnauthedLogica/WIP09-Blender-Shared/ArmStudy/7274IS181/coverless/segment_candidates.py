# belt segment (cover) x body bone: if the segment rode on that bone instead of its Pivot, how deep does it clash, 1..88
import sys;sys.path.insert(0,'bl')
import numpy as np,trimesh,fk,pickle,collections
R=fk.Rig('bl/core/rig181.pkl');C=np.array([0,-1.9,172.8])
piv=sorted(b for b in R.objs if b.endswith('Pivot'));body=[b for b in R.objs if not b.endswith('Pivot')]
nm={b:R.bm[b][0][0] for b in body}
def merged(b):
    V=[];T=[];k=0
    for n,v,t in R.bm[b]: V.append(v);T.append(t+k);k+=len(v)
    return trimesh.Trimesh(np.vstack(V),np.vstack(T),process=False)
M={b:merged(b) for b in R.objs}
FR=list(range(1,89,3))+[88];XF={f:R.xf(f) for f in FR};X1=XF[1]
CM={}
for f in FR:
    cm=trimesh.collision.CollisionManager()
    for b in body: cm.add_object(b,M[b],transform=XF[f][b])
    CM[f]=cm
from scipy.spatial import cKDTree
def W(b,f):
    return (XF[f][b]@np.c_[M[b].vertices,np.ones(len(M[b].vertices))].T).T[:,:3]
KD={b:cKDTree(W(b,1)) for b in body}
res={}
for p in [q for q in piv if q in sys.argv[1].split(",")]:
    P1=W(p,1);d=P1-C;ph=np.degrees(np.arctan2(d[:,2],-d[:,1]))%360;r=np.linalg.norm(d,axis=1)
    print(f"\n{p}: x[{P1[:,0].min():.0f},{P1[:,0].max():.0f}] r[{r.min():.0f},{r.max():.0f}] z[{P1[:,2].min():.0f},{P1[:,2].max():.0f}] y[{P1[:,1].min():.0f},{P1[:,1].max():.0f}] parts {[n for n,_,_ in R.bm[p]]}")
    rows=[]
    for b in body:
        gap=float(KD[b].query(P1[::7])[0].min())
        if gap>float(sys.argv[2]): continue
        tot=0;worst=0;wf=0;wo='';inv1=np.linalg.inv(X1[b])
        for f in FR:
            T=XF[f][b]@inv1@X1[p]
            hit,names,data=CM[f].in_collision_single(M[p],transform=T,return_names=True,return_data=True)
            dd=collections.defaultdict(float)
            for c in data:
                o=[x for x in c.names if x in R.bm]
                if not o or o[0]==b: continue
                dd[o[0]]=max(dd[o[0]],c.depth)
            for o,v in dd.items():
                if v>=1: tot+=v
                if v>worst: worst,wf,wo=v,f,o
        T88=XF[88][b]@inv1;c88=(T88@np.r_[P1.mean(0),1])[:3]
        rows.append((b,gap,tot,worst,wf,wo,c88))
    res[p]=rows
    for b,gap,tot,worst,wf,wo,c88 in sorted(rows,key=lambda r:r[2]*5+r[1])[:int(sys.argv[3])]:
        print(f"   {nm[b][:22]:22s} {b:18s} gap {gap:5.1f} clashsum {tot:6.1f} worst {worst:5.1f}@{wf} vs {nm.get(wo,wo)[:18]:18s} centre@88 ({c88[0]:.0f},{c88[1]:.0f},{c88[2]:.0f})")

