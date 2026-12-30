"""All 4052 link segments against the 4 full-turn wheel envelopes from r11.
Negative bounds are candidates only. Distances in mm.
"""
from anchors import W,np,norm,read,hashlib,json
from pathlib import Path
import argparse


def check(source):
    study=read(W/'72TS-ArmorCore-r11/4052/study.json')
    raw=source.read_bytes()
    rows=json.loads(raw)
    # All 21 poses from the fully deployed tread through the return.
    poses=np.r_[np.arange(92,103),np.arange(101,91,-1)]
    groups=[]
    for row in rows:
        points=np.array(row['points'])[poses]
        for j in range(points.shape[1]-1):
            groups.append((row['plate'],j,points[:,j],points[:,j+1],row['radius']))
    a=np.array([x[2] for x in groups])
    b=np.array([x[3] for x in groups])
    radius=np.array([x[4] for x in groups])[:,None]
    length=norm(b-a)
    results={}
    for j,u in enumerate(([1,0],[0,1],[-1,0],[0,-1])):
        rot=np.array([[u[0],-u[1],0],[u[1],u[0],0],[0,0,1]])
        # The r11 envelopes use the tread midplane (Y=-5), not the tyre node.
        center=a@rot-[212,-5,69]
        delta=(b-a)@rot
        result={}
        for kind,part in study['swept_envelopes'][j].items():
            left,right=part['y_mm']
            def dist(t):
                p=center+delta*t[:,:,None]
                dr=np.hypot(p[:,:,0],p[:,:,2])-part['radius_mm']
                axial=np.maximum(p[:,:,1]-right,left-p[:,:,1])
                return np.hypot(np.maximum(dr,0),np.maximum(axial,0))
            lo=np.zeros_like(length)
            hi=np.ones_like(length)
            # Convex distance to a solid cylinder on a line segment.
            # Keep both extrema if the sampled values are tied.
            for _ in range(36):
                x=lo+(hi-lo)/3
                y=hi-(hi-lo)/3
                f,g=dist(x),dist(y)
                lo,hi=np.where(g<=f,x,lo),np.where(f<=g,y,hi)
            lower=dist((lo+hi)*.5)-length*(hi-lo)*.5-radius
            def record(i,f):
                return dict(plate=groups[i][0],segment=groups[i][1],frame=92+int(f),bound_mm=float(lower[i,f]))
            result[kind]=dict(closest=record(*np.unravel_index(lower.argmin(),lower.shape)),
                candidates=[record(i,row.argmin()) for i,row in enumerate(lower) if row.min()<=0])
        results[j]=result
    return dict(route_sha=hashlib.sha256(raw).hexdigest(),frames=[92,112],segments=len(groups),wheels=results)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=W/'72TS-ArmorCore-r12/4052/mounts.json')
    print(json.dumps(check(parser.parse_args().input),indent=2))
