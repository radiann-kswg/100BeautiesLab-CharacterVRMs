"""Find an interior edge-face intersection as a witness, not a collision count."""
from location import *

def cross(a,b):
    # Non-coplanar intersection strictly inside the segment and opposing face.
    lo,hi=b.min(1),b.max(1)
    for j,t in enumerate(a):
        use=np.flatnonzero(((t.max(0)>lo)&(t.min(0)<hi)).all(1))
        if not len(use):continue
        tri=b[use]
        e,f=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
        for i in range(3):
            d=t[(i+1)%3]-t[i]
            h1=np.cross(d,f)
            det=np.sum(h1*e,axis=1)
            u=t[i]-tri[:,0]
            h2=np.cross(u,e)
            values=np.stack([(h2@d),np.sum(u*h1,1),np.sum(f*h2,1)],1)/np.where(abs(det)>1e-12,det,1)[:,None]
            values=np.c_[values,1-values[:,:2].sum(1)]
            ok=np.flatnonzero((abs(det)>1e-9)&(values.min(1)>1e-5)&(values.max(1)<.99999))
            if len(ok):
                k=int(ok[0])
                return dict(face_a=j,face_b=int(use[k]),edge=i,weights=values[k].tolist(),
                            point=(t[i]+values[k,2]*d).tolist(),first=t.tolist(),second=tri[k].tolist())

def witness(src,times,bounds,bodies):
    g,b=h.unpack(src)
    lookup=h.names(g)
    for part in ['Ramp__Leaf','Support__1','4060_TS_deck_1']:
        target=bodies[part]
        low,high=target.min(1),target.max(1)
        for frame in [34,30,25,38,28,32,36,42,50,65,72,80,84,89,102]:
            j=np.searchsorted(times,frame/24,'right')-1
            for name,(lo,hi,r,p,v) in bounds.items():
                if not name.startswith(('Armor__Coil','Armor__Deck','Arm__deck','Armor__Hull')):continue
                if lo[j,1]>high[:,1].max():continue
                ids=np.flatnonzero(((lo[j]<high)&(hi[j]>low)).all(1))
                if not len(ids):continue
                tri=np.vstack([v[f] for v,f,m in h.mesh(g,b,g['nodes'][lookup[name]])])
                tri=tri.astype(float)@r[min(j,len(r)-1)].T*1000+p[min(j,len(p)-1)]
                result=cross(target[ids],tri)
                if result:
                    result.update(body=part,normal=name,frame=frame,key_seconds=float(times[j]),face_a=int(ids[result['face_a']]))
                    return result
    raise ValueError('No witness found in selected samples')

def store(name,report):
    data=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    path=HERE/name
    if not path.exists():
        with path.open('xb') as f:f.write(data)
    assert path.read_bytes()==data

if __name__=='__main__':
    src=source()
    dock=W/'72TS4060-BodyDock-r12/4060/dock.glb'
    origin,bodies,times,bounds,checks=boxes(src,dock)
    test=witness(src,times,bounds,bodies)
    near=min(v[0][:,1].min() for v in bounds.values())
    far=max(t[:,:,1].max() for t in bodies.values())
    report=dict(glb=GLB,normal_vrm=VRM,original=h.sha(dock),origin_mm=origin.tolist(),
                samples=len(times),projection_normal_min=float(near),projection_body_max=float(far),
                extra_shift=300,projection_after_shift=float(near-far+300),example=test)
    print(report)
    store('hold.json',report)
