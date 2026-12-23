"""Cut recesses at the closed end stops without adding any new surface."""
import numpy as np,json,sys,subprocess
from mathutils.bvhtree import BVHTree
from pathlib import Path
def trim(n,python):
    folder=Path('series12/7274IS'+n)
    raw=np.load(folder/'raw.npz')
    B=json.loads(str(raw['links']))
    def priority(k):
        if k.startswith(('Carrier','Arm181','LTI_','Seat ')):return 100
        if 'eye' in k or 'pin' in k:return 85
        if 'tyre' in k or 'wheel cap' in k or 'helmet' in k:return 75
        if 'frame' in k:return 1
        return 20
    names=sorted(B,key=priority)
    trees=[];tri=[];hits=[];labels=[];offsets=[];count=0
    for i,k in enumerate(names):
        v,f=raw['v'+k],raw['f'+k]
        tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
        for b,start in trees:
            hits.extend((a+start,j+count) for a,j in b.overlap(tree))
        trees.append((tree,count))
        tri.append(v[f]);labels.extend([i]*len(f));offsets.append(np.zeros(3))
        count+=len(f)
    print(n,'split faces',len(hits),count,flush=True)
    np.savez(folder/'stock.npz',names=names,labels=labels,offsets=offsets,triangles=np.vstack(tri),hits=hits)
    subprocess.run([python,'slot.py',str(folder)],check=True)
args=sys.argv[sys.argv.index('--')+1:]
for n in args[1:]:trim(n,args[0])
