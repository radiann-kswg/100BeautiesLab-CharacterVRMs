"""Blender, run from project root after check.py. Detect unsupported new shells."""
from mathutils.bvhtree import BVHTree
from pathlib import Path
from itertools import combinations
import numpy as np
import json

def tree(x):
    return BVHTree.FromPolygons(x.reshape(-1,3).tolist(),np.arange(len(x)*3).reshape(-1,3).tolist(),all_triangles=True)
def test(pick):
    with np.load(Path('.cache/stance-id1')/(pick+'.npz')) as data:
        trees={k:tree(v) for k,v in data.items()}
    adj={k:set() for k in trees}
    for a,b in combinations(trees,2):
        if trees[a].overlap(trees[b]):
            adj[a].add(b);adj[b].add(a)
    done=set()
    todo=['base']
    while todo:
        k=todo.pop()
        if k not in done:
            done.add(k)
            todo.extend(adj[k]-done)
    missing=sorted(set(trees)-done)
    print(pick,len(trees)-1,'components, unsupported:',missing)
    return dict(panels=len(trees)-1,unsupported=missing)

results={p:test(p) for p in ('A','B')}
assert not any(r['unsupported'] for r in results.values())
Path(__file__).with_name('ID1-support.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
