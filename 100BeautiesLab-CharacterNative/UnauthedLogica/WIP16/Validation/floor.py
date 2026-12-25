"""Read normal VRM skin vertices at all 205 authored frames in Blender."""
from pathlib import Path
import sys,json,numpy as np
W=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(W.parent/'WIP13'))
from capture import Capture
out=[]
for root in sorted((W/'series16').glob('7274IS*')):
    cap=Capture(root);groups={}
    for k,j in cap.bind.items():groups.setdefault(j,[]).append(cap.V[k])
    V={j:np.concatenate(group).astype(float) for j,group in groups.items()}
    lo=[];hi=[]
    for t in range(205):
        D=cap.mats(t)
        ranges=[]
        for j,v in V.items():
            Y=D[j][1];y=np.einsum('ij,j->i',v,Y[:3])+Y[3]
            ranges.append((y.min(),y.max()))
        lo.append(float(min(p[0] for p in ranges)*1000));hi.append(float(max(p[1] for p in ranges)*1000))
    n=root.name[6:]
    out.append(dict(unit=n,sha256=cap.source,min_floor_mm=min(lo),min_frame=lo.index(min(lo))+1,
                    floor88=lo[87],height88=hi[87]-lo[87],lowest_mm=lo))
    print(n,round(min(lo),4),lo.index(min(lo))+1,round(lo[87],4),flush=True)
(W/'Validation/floor.json').write_text(json.dumps(out,indent=1)+'\n')
