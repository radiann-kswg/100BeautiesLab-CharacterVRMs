"""Read rigid unit poses from the checked WIP17 VRMs, in mm, including the true last key."""
from pathlib import Path
import sys, json
import numpy as np
sys.dont_write_bytecode=True
U=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(U/'WIP13'))
from capture import Capture,decode
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
for n in sys.argv[sys.argv.index('--')+3:]:
    tag='7274IS'+n
    root=Path(sys.argv[sys.argv.index('--')+2])/tag
    cap=Capture(root)
    doc,_=decode(root/(tag+'-WIP.vrm'))
    assert doc['extensions']['VRMC_vrm']['specVersion']=='1.0'
    assert not any(c['target']['path']=='scale' for c in doc['animations'][0]['channels'])
    assert all('scale' not in k for k in doc['nodes'])
    assert doc['animations'][0]['name']=='CoreDeploy'
    assert not any('targets' in p for m in doc['meshes'] for p in m['primitives'])
    handles=sorted(set(cap.bind.values()))
    names=list(cap.bind)
    bones=[cap.nodes[j]['name'] for j in handles]
    bind=np.array([handles.index(cap.bind[k]) for k in names])
    C=np.asarray(cap.conversion)
    def pose(t):
        T=cap.mats(t)
        A=C@np.asarray([T[j] for j in handles])@C.T
        A[:,:3,3]*=1000
        return A
    T=np.asarray([pose(i/4) for i in range(817)])
    start=np.cumsum([0]+[len(cap.V[k]) for k in names])
    V=np.vstack([cap.rest[k]*1000 for k in names])
    F=np.vstack([np.array(cap.F[k],np.int32)+ofs for k,ofs in zip(names,start)])
    part=np.repeat(np.arange(len(names)),np.diff(start))
    np.savez(dest/(n+'.npz'),model=tag,sha=cap.source,names=names,bones=bones,bind=bind,T=T,start=start,V=V,F=F,part=part)
    print('RIG',n,len(names),len(V),len(bones),flush=True)
