"""Supplementary 30 tests on unchanged hinge load transfer, plus thickness through each cut."""
from door import *
from adjust import gaps
def evaluate(a,b,s):
    k=doorname(s)
    before,after=a.mesh(k),b.mesh(k)
    chain=a.same('Pin hinge pin '+s)
    checks={}
    for name in chain+keys(a,s)[1:]:
        assert np.array_equal(a.p[name]['v'],b.p[name]['v']) and np.array_equal(a.p[name]['f'],b.p[name]['f'])
        v=[tm.boolean.intersection([m,a.mesh(name)]).volume for m in [before,after]]
        assert abs(v[1]-v[0])<.01
        checks[name]=v
    # Both pin/rail geometry and load footprint are unchanged. Solve once at
    # the common reference load, then scale by the actual moving mass as well.
    members=[a.mesh(h) for h in chain]
    x,t,V=mesh(members,.12)
    mid=x[t].mean(1)
    fix=abs(x[:,0])<abs(x[:,0]).min()+1.5
    w=seats(x,t)
    pressure=np.zeros(len(x))
    for lv in a.levels:
        lo,hi=a.mesh('Pin door knuckle '+s+' '+lv).bounds[:,1]
        pressure+=.5*weighted(w,(x[:,1]>lo)&(x[:,1]<hi))
    F=force('30',s)
    load=pressure[:,None,None]*np.eye(3)[:,:2]*F
    vm,u,vol,err,eq=solve(x,t,fix,load)
    data=[]
    for label,shape in zip(chain,members):
        mask=inside(shape,mid)&(abs(mid[:,0])>abs(x[:,0]).min()+2.5)
        peak=vm[mask].max()
        data.append(dict(part=label,before=peak,after=peak,ratio=1.,case='pin reaction XY',force_N=F,
                         elements=int(mask.sum()),residual=err.max()))
    through=[]
    for y in [-41.65,48.35]:
        X=73.5 if s=='L' else -73.5
        rays=[]
        for m in [before,after]:
            p=m.ray.intersects_location([[X,y,-180.]],[[0.,0.,1.]])[0]
            assert len(p)==2
            rays.append(float(np.ptp(p[:,2])))
        through.append(dict(x=X,y=y,z_before_mm=rays[0],z_after_mm=rays[1],loss_mm=rays[0]-rays[1]))
    distances=gaps(a,s,after)
    assert min(z[0] for z in distances.values())>0
    return dict(stress=data,through_Z=through,gap_mm_frame=distances,
            hinge_intersection_mm3=checks,volume_mm3=[before.volume,after.volume])
