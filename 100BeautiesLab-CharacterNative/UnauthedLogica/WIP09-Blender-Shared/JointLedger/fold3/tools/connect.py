# Is the machine in one piece on every frame?  Bodies (one per bone, members included) are joined when their surfaces are within GAP mm; everything is compared with the pelvis' piece.
# usage: connect.py <rig.pkl> [step]
import sys,numpy as np,trimesh,collections
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial import cKDTree
R=Rig(sys.argv[1]);st=int(sys.argv[2]) if len(sys.argv)>2 else 4;GAP=3.0;rng=np.random.default_rng(0);PT={}
for b in R.objs:
    V=np.vstack([v[np.asarray(t)].reshape(-1,3) for _,v,t in R.bm[b]]);m=trimesh.Trimesh(V,np.arange(len(V)).reshape(-1,3),process=False);n=int(min(12000,max(300,m.area/2.0)));p,_=trimesh.sample.sample_surface(m,n,seed=1);PT[b]=np.vstack([p,V[rng.choice(len(V),min(len(V),1500),replace=False)]])
mem=('Rail','Shoe','Pin','Link');lab=lambda b:next((n for n,_,_ in R.bm[b] if n.split(' ')[0] not in mem),R.bm[b][0][0]).replace('V2_','')
bones=list(PT);tot=collections.defaultdict(list)
for f in sorted(set(range(1,89,st))|{88}):
    X=R.xf(f);P={b:PT[b]@X[b][:3,:3].T+X[b][:3,3] for b in bones};T={b:cKDTree(P[b]) for b in bones};lo={b:P[b].min(0) for b in bones};hi={b:P[b].max(0) for b in bones};D={}
    for i,a in enumerate(bones):
        for c in bones[i+1:]:
            g=np.maximum(0,np.maximum(lo[a]-hi[c],lo[c]-hi[a]));
            if np.linalg.norm(g)>150: continue
            s,l=(a,c) if len(P[a])<len(P[c]) else (c,a);D[a,c]=float(T[l].query(P[s],distance_upper_bound=150)[0].min())
    root={'Guide021'};best={b:0 for b in root}   # Prim: the gap that must be bridged to reach each body
    left=set(bones)-root;br={}
    while left:
        d,b,a=min((D.get((a,b),D.get((b,a),999)),b,a) for a in root for b in left);root.add(b);left.discard(b);br[b]=(d,a)
    bad=[(round(d),lab(b),lab(a)) for b,(d,a) in br.items() if d>GAP]
    for d,b,a in bad: tot[b].append((f,d))
    print('f%d pieces %d'%(f,1+len(bad)),sorted(bad,reverse=True)[:7])
print('--- detached frames per piece');[print(' ',b,len(l),'max gap',max(d for _,d in l),'f',l[0][0],'-',l[-1][0]) for b,l in sorted(tot.items(),key=lambda x:-len(x[1]))]
