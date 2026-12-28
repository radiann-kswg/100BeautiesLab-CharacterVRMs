"""Project rod endpoints into the sleeve's F1 frame at each pose, in mm."""
from pathlib import Path
from build30 import V,base,np,save
root=Path(__file__).resolve().parent
def measure(name):
    m=V.Rig(V.path('30',root.parent/name/'Models'))
    t=np.arange(1,205.01,.25)
    sk=m.skin(m.interpolate(t))
    out={'sha':m.sha}
    for side in 'LR':
        rod,sleeve=[next(p for p in m.parts if p['name']==s+side+' 490') for s in ['Rail door rod ','Shoe rod sleeve ']]
        a,b=[sk[p['bone']] for p in (rod,sleeve)]
        rel=b[0]@np.linalg.inv(b)@a
        q=rod['v']*1000@rel[:,:3,:3].transpose(0,2,1)+rel[:,None,:3,3]-V.C
        z=base(sleeve,sk)[:,2]
        spans=np.minimum(q[:,:,2].max(1),z.max())-np.maximum(q[:,:,2].min(1),z.min())
        out[side]=dict(minimumMm=float(spans.min()),frame=float(t[spans.argmin()]),closedMm=float(spans[0]),travelMm=float(np.ptp(rel[:,2,3])))
    return out
if __name__=='__main__':
    save(root/'engagement.json',{n:measure(n) for n in ('ServiceLite','SeatBrake','Cradle30')})
