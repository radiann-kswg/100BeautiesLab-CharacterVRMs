"""Produce a rigid-motion revision separately from the trial by Claude and Mechanics."""
from pathlib import Path
import json,sys,os
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'Mechanics'))
from sweep import weight
from measure import *
from audit import counter
prev=WORK/'Models'
scratch=ROOT/'.cache/control5'
def ref(n):
    bare=path(n,prev)
    if n not in ('11','273'):return bare
    cand=scratch/'sources'/n/bare.name
    if not cand.exists():
        cand=Path(os.environ.get('FUSE_MODELS',OUT.parents[1]/'Fuse-Codex/Models'))/bare.parent.name/bare.name
    meta=read(cand.parent/'fuse.json')
    assert meta['vrm']==digest(cand) and meta['source']==digest(bare)
    return cand

def links(m):
    w=m.world(m.raw)
    keys=sorted(set(p['bone'] for p in m.parts))
    H=np.stack([w[i][:88] for i in keys])
    pairs=[]
    for k in range(len(keys)-1):
        a=np.linalg.inv(H[k])@H[k+1:]
        diff=np.abs(a-a[:,:1])
        fixed=(diff[:,:,:3,:3].max((1,2,3))<5e-5)&(diff[:,:,:3,3].max((1,2))<.02)
        for j in np.flatnonzero(fixed):
            pairs.append((keys[k],keys[k+1+j]))
    return pairs
