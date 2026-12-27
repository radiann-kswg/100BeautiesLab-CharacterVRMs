"""Reduce the actual closed VRMs to nested convex PhysX hulls."""
from rigid import *
from scipy.spatial import ConvexHull

def reduce(m,row):
    phi=np.deg2rad(row['phi'])
    B=np.array([[np.sin(phi),0,np.cos(phi)],[0,1,0],[-np.cos(phi),0,np.sin(phi)]])
    v=(m.points(1)-[0,174.7,0])@B.T
    assert abs(np.linalg.norm(v,axis=1).max()-row['maxRadius'])<.001
    v=v[ConvexHull(v).vertices]
    t=np.arange(1440)*np.pi/720
    dirs=[];weights=[]
    for tilt,weight,step in [(0,1,1),(3,.9,2),(10,.65,4),(25,.44,8),(45,.31,12),(67,.24,24),(90,.2,1440)]:
        x=t[::step]
        for a in ([tilt,-tilt] if tilt else [0]):
            c,s=np.cos(np.deg2rad(a)),np.sin(np.deg2rad(a))
            dirs.extend(np.stack([np.sin(x)*c,-np.cos(x)*c,np.full_like(x,s)],1))
            weights.extend([weight]*len(x))
    d=np.asarray(dirs)
    best=np.concatenate([(z@v.T).argmax(1) for z in np.array_split(d,20)])
    height=(d*v[best]).sum(1)
    idx=[];fit=np.full(len(d),-1e3);out=[]
    # Include the actual nadir, then spend vertices on the largest support error.
    for k in range(120):
        j=best[np.argmax((height-fit)*weights)] if k else best[0]
        idx.append(j)
        fit=np.maximum(fit,d@v[j])
        if k not in (79,119) and max(height-fit)>1e-6:continue
        p=v[idx]; h=ConvexHull(p);tri=h.simplices.copy()
        a,b,c=p[tri].transpose(1,0,2)
        flip=(np.cross(b-a,c-a)*h.equations[:,:3]).sum(1)<0
        tri[flip]=tri[flip,::-1]
        assert len(tri)<=250
        err=height-fit
        out.append(dict(id=m.n,sha=digest(m.path),mass=row['mass'],phi=row['phi'],
            cg=(np.array(row['CG'])@B.T).ravel().round(7).tolist(),
            xyz=p.ravel().round(7).tolist(),tri=tri.ravel().tolist(),
            budget=80 if k<80 else 120,err=float(err[:1440].max()),bank=float(err[:2880].max()),
            allDirs=float(err.max()),original=int(len(v))))
        if max(err)<1e-6:
            if k<80:out.append(dict(out[0],budget=120))
            break
    return out
if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'Models'
    data=[]
    for r in read(base/'rollCheck.json'):
        m=Model(r['id'],root)
        data.extend(reduce(m,r))
        print(m.n,len(data[-1]['xyz'])//3,round(data[-1]['err'],3),flush=True)
    save(Path(__file__).with_name('Physics')/'hulls.json',dict(hulls=data))


