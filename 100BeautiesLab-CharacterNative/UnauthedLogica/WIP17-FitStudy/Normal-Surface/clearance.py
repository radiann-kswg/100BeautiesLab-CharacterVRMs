"""Sample the two new sliders against all surfaces, including the machined parent."""
from surface_frame import *
from collections import defaultdict

def checks(n,folder,k):
    a=Rig(path(n,folder))
    probe=Probe(a)
    add=[i for i,name in enumerate(probe.nn) if name.startswith('Runner')]
    first=add[0]
    f=1+np.arange(87*k+1)/k
    s=a.skin(a.interpolate(f))
    rel=np.linalg.inv(s[a.parts[first]['bone']])
    v=np.stack([rel@s[j] for j in sorted(s)],axis=1)
    H=v[:,np.searchsorted(sorted(s),probe.j)]
    mid=(H[:,:,:3,:3]@probe.mid[None,:,:,None])[...,0]+H[:,:,:3,3]
    extent=(abs(H[:,:,:3,:3])@probe.half[None,:,:,None])[...,0]
    bad=defaultdict(list)
    tests=0
    for j in add:
        p=probe.nn[j]
        cand=(abs(mid[:,:j]-mid[:,j:j+1])<=extent[:,:j]+extent[:,j:j+1]+.001).all(2)
        for i in np.flatnonzero(cand.any(0)):
            if i>=first and probe.j[i]==probe.j[j]:continue
            # Include the modified parent with its integrated stationary liner.
            for t in np.flatnonzero(cand[:,i]):
                def obj(o):
                    m=H[t,o]
                    return fcl.CollisionObject(probe.b(o),fcl.Transform(m[:3,:3],m[:3,3]))
                tests+=1
                if fcl.collide(obj(i),obj(j),fcl.CollisionRequest(),fcl.CollisionResult()):
                    bad[p+' / '+probe.nn[i]].append(f[t])
    r={p:[float(min(v)),float(max(v)),len(v)] for p,v in bad.items()}
    y=a.floor(s)
    V=a.hull(s,0)
    print(n,'floor',round(y.min(),5),round(f[y.argmin()],3),'F88',round(y[-1],4),'R',round(np.max(np.linalg.norm(V-C,axis=1)),4),'hits',len(r),str(r)[:590],flush=True)
    return dict(trial=a.sha,checks=tests,samples=len(f),newComponents=len(add),minY=y.min(),frameMin=f[y.argmin()],radius=np.max(np.linalg.norm(V-C,axis=1)),pairs=r)

if __name__=='__main__':
    for n in sys.argv[1:] or IDS:
        checks(n,OUT/'Models',16 if n=='30' else 8)
