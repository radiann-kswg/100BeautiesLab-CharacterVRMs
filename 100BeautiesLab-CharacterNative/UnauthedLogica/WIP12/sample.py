import sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
for p in sorted(Path(sys.argv[-1]).glob("7274IS*")):
    if p.name=="7274IS181":p=Path("series11/7274IS181")
    x=Capture(p)
    D={}
    D['links']=json.dumps({k:x.nodes[i]['name'] for k,i in x.bind.items()})
    D['colors']=json.dumps(x.color)
    ids=list(x.mats(0))
    D['bones']=np.array([x.nodes[i]['name'] for i in ids])
    R=np.array(x.conversion)
    D['motion']=np.array([[R@m[i]@R.T for i in ids] for m in (x.mats(j) for j in range(88))])
    for k in x.bind:
        D['v'+k]=x.rest[k];D['f'+k]=x.F[k]
    np.savez('pose'+p.name[6:]+'.npz',**D)
    print(p.name,flush=True)
