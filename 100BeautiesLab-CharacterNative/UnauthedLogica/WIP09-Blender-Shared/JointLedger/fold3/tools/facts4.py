import sys,numpy as np,collections,trimesh,json
sys.path.insert(0,'bl');from fk import Rig
A,B=Rig('bl/grp/out13/rig181.pkl'),Rig('bl/jnt/out/rig-fold4.pkl');mem=lambda n:n.split(' ')[0] in('Rail','Shoe','Pin','Link')
XA={f:A.xf(f) for f in (1,88)};XB={f:B.xf(f) for f in range(1,89)}
tri=lambda R:sum(len(t) for b in R.objs for _,v,t in R.bm[b]);print('tris',tri(A),tri(B))
bones=[b for b in A.objs if b in B.objs];turn=[]
for b in bones:
    Ra=XB[1][b][:3,:3]@XB[88][b][:3,:3].T;an=np.degrees(np.arccos(np.clip((np.trace(Ra)-1)/2,-1,1)))
    Rs=XA[1][b][:3,:3]@XA[88][b][:3,:3].T;a0=np.degrees(np.arccos(np.clip((np.trace(Rs)-1)/2,-1,1)))
    if abs(an-a0)>1: turn.append((A.bm[b][0][0],round(a0),round(an)))
print('turned vs source',turn)
def ms(R): return {b:trimesh.Trimesh(np.vstack([v[np.asarray(t)].reshape(-1,3) for n,v,t in R.bm[b] if not mem(n)]),np.arange(sum(len(t)*3 for n,v,t in R.bm[b] if not mem(n))).reshape(-1,3),process=False) for b in R.objs if any(not mem(n) for n,_,_ in R.bm[b])}
M=ms(B);cm=trimesh.collision.CollisionManager();[cm.add_object(b,m) for b,m in M.items()];lab=lambda b:[n for n,_,_ in B.bm[b] if not mem(n)][0]
tot=collections.defaultdict(list)
for f in list(range(1,89,3))+[88]:
    for b in M: cm.set_transform(b,XB[f][b])
    _,d=cm.in_collision_internal(return_data=True);dp=collections.defaultdict(float)
    for c in d: k=tuple(sorted(c.names));dp[k]=max(dp[k],c.depth)
    for k,v in dp.items():
        if v>=1: tot[k].append((f,round(v,1)))
r=sorted(((max(v for _,v in l),lab(k[0]),lab(k[1]),l[0][0],l[-1][0],len(l)) for k,l in tot.items()),reverse=True)
for x in r[:22]: print(x)
print('F1',[(lab(k[0]),lab(k[1]),l[0][1]) for k,l in tot.items() if l[0][0]==1])
