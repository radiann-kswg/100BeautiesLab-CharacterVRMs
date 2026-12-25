"""Broad phase + triangle BVHs for the new assembly against parts on other bones."""
import sys,bpy,json,numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'WIP13'))
from capture import Capture
dest,folder,*numbers=sys.argv[sys.argv.index('--')+1:]
out=Path(dest)
for n in numbers:
    c=Capture(Path(folder)/('7274IS'+n))
    keys=list(c.bind)
    selected=[k for k in keys if (k.startswith(n+' ') and 'face ID' not in k) or k.startswith('Rail display rod')]
    assert selected
    groups=sorted(set(c.bind.values()))
    idx=np.array([groups.index(c.bind[k]) for k in keys])
    probes=[keys.index(k) for k in selected]
    b=[]
    for k in keys:
        v=c.V[k]
        b.append(np.array(np.meshgrid(*zip(v.min(0),v.max(0)))).reshape(3,-1).T)
    b=np.array(b)
    times=list(range(1,89))
    hits={};intervals={}
    for f in times:
        D=c.mats(f-1)
        M=np.array([D[j] for j in groups])[idx]
        a=b@M[:,:3,:3].transpose(0,2,1)+M[:,None,:3,3]
        lo,hi=a.min(1),a.max(1)
        trees={}
        def tree(i):
            if i not in trees:
                k=keys[i]
                v=c.V[k]@M[i,:3,:3].T+M[i,:3,3]
                trees[i]=BVHTree.FromPolygons(v.tolist(),c.F[k],all_triangles=True)
            return trees[i]
        for i in probes:
            for j in np.flatnonzero((idx!=idx[i]) & (lo<=hi[i]).all(1) & (hi>=lo[i]).all(1)):
                if j in probes and j<i:continue
                if tree(i).overlap(tree(j)):
                    label=keys[i]+' / '+keys[j]
                    spans=intervals.setdefault(label,[])
                    if not spans or spans[-1][1]!=f-1:spans.append([f,f])
                    else:spans[-1][1]=f
                    v=hits.setdefault(label,[f,f,0])
                    v[1]=f;v[2]+=1
    data=dict(sha256=c.source,probes=selected,frames=[1,88],pairs=len(hits),F1=sum(a==1 for a,b,k in hits.values()),F88=sum(b==88 for a,b,k in hits.values()),details=hits,intervals=intervals)
    print(n,len(hits),data['F1'],data['F88'],list(hits)[:3],flush=True)
    (out/(n+'-contacts.json')).write_text(json.dumps(data,indent=2)+'\n')
