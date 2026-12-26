"""Check the rigid carriers on every deployment frame, including sliding clearances."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *
from mathutils.bvhtree import BVHTree

cap=load()
report=json.loads((out/'check.json').read_text())
assert cap.source==report['sha256'][tag+'-WIP.vrm']
assert report['hold_max_mm']==report['reverse_max_mm']==0
C=np.array(cap.conversion)
indices=sorted(set(cap.bind.values()))
points={};faces={}
for i in indices:
    vs=[];fs=[];offset=0
    for k,b in cap.bind.items():
        if b!=i:continue
        vs.append(cap.rest[k])
        fs.append(np.asarray(cap.F[k])+offset);offset+=len(vs[-1])
    points[i]=np.vstack(vs);faces[i]=np.vstack(fs).tolist()
# First try the edges used on the preceding frame.
previous=[]
bad={}
for f in range(1,89):
    mats=cap.mats(f-1)
    tree={};vertices={};bounds={}
    for i in indices:
        m=C@mats[i]@C.T
        p=(points[i]@m[:3,:3].T+m[:3,3])*1000
        vertices[i]=p
        bounds[i]=p.min(0),p.max(0)
    def bvh(i):
        if i not in tree:tree[i]=BVHTree.FromPolygons(vertices[i].tolist(),faces[i],all_triangles=True)
        return tree[i]
    def close(i,j):
        a,b=bounds[i];c,d=bounds[j]
        if np.any(a>d+3) or np.any(c>b+3):return False
        if bvh(i).overlap(bvh(j)):return True
        for x,y in ((i,j),(j,i)):
            p=vertices[x];l,h=bounds[y]
            candidates=p[((p>=l-3)&(p<=h+3)).all(1)]
            if any(bvh(y).find_nearest(v,3)[0] is not None for v in candidates):return True
        return False
    clusters={i:{i} for i in indices}
    edges=[]
    for a,b in previous+[(i,j) for i in indices for j in indices if i<j]:
        if clusters[a] is clusters[b] or not close(a,b):continue
        merged=clusters[a]|clusters[b]
        for i in merged:clusters[i]=merged
        edges.append((a,b))
        if len(merged)==len(indices):break
    previous=edges
    missing=set(indices)-clusters[next(i for i in indices if cap.nodes[i]['name']=='chest')]
    if missing:bad[f]=[cap.nodes[i]['name'] for i in missing]
print(tag,'unconnected carriers',bad,flush=True)
report['carrier_reach']={'frames':[1,88],'step':1,'max_clearance_mm':3,'no_path':bad}
(out/'check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

