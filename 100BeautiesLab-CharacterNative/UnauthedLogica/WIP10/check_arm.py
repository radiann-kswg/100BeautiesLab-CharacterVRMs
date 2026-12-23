"""Test every integer forward stroke against the arm module. The return uses reversed keys."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
from capture import read_rig,np,BVHTree
folder=Path('ArmStudy/7274IS181')
nodes,b,v,faces,mats=read_rig(folder)
ns=list(v)
x,y=np.triu_indices(len(ns),1)
valid=np.array([(ns[i].startswith(('Arm181.','LTI_Arm181.')) or ns[j].startswith(('Arm181.','LTI_Arm181.'))) and b[ns[i]]!=b[ns[j]] for i,j in zip(x,y)])
x,y=x[valid],y[valid]
hits={}
err=0.
for frame in range(1,89):
    a=mats(frame-1)
    rev=mats(205-frame)
    err=max(err,max(abs(a[i]-rev[i]).max() for i in b.values()))
    g=[(v[k]@a[b[k]][:3,:3].T+a[b[k]][:3,3])*1000 for k in ns]
    lo=np.array([p.min(0) for p in g])
    hi=np.array([p.max(0) for p in g])
    near=((lo[x]+.01<hi[y])&(lo[y]+.01<hi[x])).all(1)
    trees={}
    def tree(i):
        if i not in trees:trees[i]=BVHTree.FromPolygons(g[i].tolist(),faces[ns[i]],all_triangles=True)
        return trees[i]
    for i,j in zip(x[near],y[near]):
        if tree(i).overlap(tree(j)):hits.setdefault(ns[i]+' / '+ns[j],[]).append(frame)
audit=dict(frames=[1,88],max_return_matrix_error=float(err),intersections=hits)
print(audit)
(folder/'arm-travel.json').write_text(json.dumps(audit,indent=2))
