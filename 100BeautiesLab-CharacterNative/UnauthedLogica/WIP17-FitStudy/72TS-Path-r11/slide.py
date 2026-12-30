"""Isolate the effect of a 45 mm hinge stroke on the original bevelled door."""
import sys,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ramp import geometry,hull,gpu,SRC,ROUGH,HULL
from route import PIVOT,FULL,rx,route,write_once,cos,sin


def slide(src):
    leaf,opened,plates=geometry(src)
    h=hull()
    travel=np.array([0.,45.,0.])
    axis=PIVOT+travel
    move=gpu.crossing(leaf,h,PIVOT,travel)
    assert not move['pairs'],move['events'][:1]
    # Rotation: for every local vertex evaluate extrema of
    # y' = y cos(a) + z sin(a), z' = z cos(a) - y sin(a).
    # Both endpoints and any interior minimum must be included.
    def low(u,v):
        b=np.minimum(u,u*cos(FULL)+v*sin(FULL))
        angle=np.arctan2(-v,-u)%(2*np.pi)
        return np.where(angle<=FULL,-np.hypot(u,v),b)
    tri=np.vstack(list(leaf.values()))
    x,y,z=tri.transpose(2,0,1)
    lo=np.stack([x,low(y,z),low(z,-y)],axis=2).min(1)+axis
    hi=np.stack([x,-low(-y,-z),-low(-z,y)],axis=2).max(1)+axis
    limits={}
    suspects={}
    for n,t in h.items():
        # Bound each door face against one static face. Skip blocks whose
        # enclosing boxes have a strictly positive separating gap.
        s=t.min(1)
        e=t.max(1)
        def axis_distance(l,u,a,b):
            return np.maximum(l-b,a-u).max(-1)
        sep=axis_distance(lo,hi,s.min(0),e.max(0))
        use=sep<20.
        best=float(sep[~use].min(initial=20.))
        if use.any():
            l,u=lo[use],hi[use]
            mask=axis_distance(l.min(0),u.max(0),s,e)<20.
            for a,b in zip(s[mask],e[mask]):
                gap=axis_distance(l,u,a,b)
                best=min(best,float(gap.min()))
                if gap.min()<=0:
                    suspects[n]=suspects.get(n,0)+1
        limits[n]=best
    samples=[]
    if suspects:
        obs={n:h[n] for n in suspects}
        for degree in np.linspace(0,FULL,127):
            m={n:v@rx(-degree).T for n,v in leaf.items()}
            samples.append(gpu.crossing(m,obs,axis,np.zeros(3))['pairs'])
    points,_,_,info=route(174.9,end=344.)
    points[:,1]+=np.minimum(1.,np.arange(len(points))/120.)*45.
    print('supplied',len(tri),'shift',move['pairs'],min(limits.values()),suspects,'samples',sum(samples))
    return dict(rough=ROUGH,hull=HULL,device=gpu.dev,offset=45.,slide_pairs=move['pairs'],
                static_axis_lower_capped_at_20=limits,uncertain=suspects,sampled_hits=samples,
                y_after_offset=points[[0,120,192,352,416],1].tolist())


if __name__=='__main__':
    data=slide(Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv and sys.argv[-1]!='--' else SRC)
    write_once('4060-slide.json',(json.dumps(data,indent=2,allow_nan=False)+'\n').encode())
