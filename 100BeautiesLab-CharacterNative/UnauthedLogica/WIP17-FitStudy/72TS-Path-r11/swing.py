"""Enclose a continuous X rotation in 32 interval boxes, then bound per-face separation."""
import sys,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from route import PIVOT,FULL,rx,write_once,cos


def prove(leaf,static,pivot,steps=32):
    # If every pair has a positive separating coordinate, the mesh
    # surfaces stay apart throughout each interval, not only at keys.
    vertices=np.vstack(list(leaf.values()))
    radius=np.linalg.norm(vertices[:,:,1:],axis=2).max()
    err=float(radius*(1-cos(FULL/(steps*2))))
    angles=np.linspace(0,FULL,steps+1)
    lower=[]
    upper=[]
    old=vertices+pivot
    delta=[0,err,err]
    for angle in angles[1:]:
        new=vertices@rx(-angle).T+pivot
        lower.append(np.minimum(old,new).min(1)-delta)
        upper.append(np.maximum(old,new).max(1)+delta)
        old=new
    mins=np.stack(lower)
    maxs=np.stack(upper)
    result={}
    for name,t in static.items():
        def gap(a,b,l,u):
            return np.maximum(a-u,l-b).max(-1)
        lo=t.min(1)
        hi=t.max(1)
        # Only need the lower bound up to 10 mm.
        keep=gap(mins.min((0,1)),maxs.max((0,1)),lo,hi)<10
        if not keep.any():
            result[name]=10.
            continue
        lo,hi=lo[keep],hi[keep]
        mask=gap(mins.min(0),maxs.max(0),lo.min(0),hi.max(0))<10
        a,b=mins[:,mask,:],maxs[:,mask,:]
        best=10.
        for l,u in zip(lo,hi):
            m=gap(a.min(0),b.max(0),l,u)<best
            if m.any():
                best=min(best,float(gap(a[:,m,:],b[:,m,:],l,u).min()))
        result[name]=best
    return dict(intervals=steps,max_radius=float(radius),sag=err,capped_axis_bounds=result)


if __name__=='__main__':
    from ramp import geometry,hull,SRC,ROUGH,HULL
    path=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv and sys.argv[-1]!='--' else SRC
    door=geometry(path)[0]
    result=prove(door,hull(),PIVOT+[0,45,0])
    print(result)
    result.update(rough=ROUGH,hull=HULL)
    write_once('4060-swing.json',(json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
