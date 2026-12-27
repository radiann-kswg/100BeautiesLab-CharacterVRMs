"""273 only. Relieve the hidden face once at authoring time. Keep the original drive replay."""
from contacts import *
from scipy.spatial import cKDTree

dest=OUT/'Relief273'
src=V.path('273',OUT/'Models')
trial=dest/'Models'/src.parent.name
trial.mkdir(exist_ok=True,parents=True)
r=V.Rig(src)
f=V.File(src)
sk=r.skin({k:x[:1] for k,x in r.raw.items()})
info={}
for p,idx in zip(r.parts,[x['mesh'] for x in f.nodes if 'mesh'in x]):
    k=p['name']
    if k not in ('V2_visor','EdgeVisor plate'):continue
    a=f.doc['meshes'][idx]['primitives'][0]['attributes']
    assert np.allclose(f.get(a['POSITION']),p['v'])
    points=base(p,sk)
    y=points[:,1]
    z=points[:,2]-(2 if k.startswith('Edge') else 0)
    interval=np.clip((10-y)/2,0,1)
    dz=.5*np.maximum(0,147-z)*interval
    # Inverse transpose of the local, piecewise depth compression.
    normal=points[:,3:].copy()
    normal[:,2]/=1-.5*(z<147)*interval
    normal[:,1]+=.25*np.maximum(0,147-z)*((y>8)&(y<10))*normal[:,2]
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    Q=sk[p['bone']][0][:3,:3]
    pos=p['v']+dz[:,None]*Q[2,:]*.001
    a['POSITION']=f.put(pos,bounds=True)
    a['NORMAL']=f.put(normal@Q)
    def area(v):
        A,B,C=v[p['f']].transpose(1,0,2)
        return np.cross(B-A,C-A)
    before,after=area(p['v']),area(pos)
    assert np.all((before*after).sum(1)>0)
    info[k]=dict(changed=int(sum(dz>0)),maxShift=float(dz.max()),
                 minAreaRatio=float((np.linalg.norm(after,axis=1)/np.linalg.norm(before,axis=1)).min()))
assert len(info)==2
f.write(trial/src.name)
m=V.Rig(trial/src.name)
for path in src.parent.glob('*.json'):
    data=read(path)
    if 'trial' in data:data['trial']=m.sha
    save(trial/path.name,data)
assert all(np.array_equal(x,m.raw[k]) for k,x in r.raw.items())
# Bidirectional Hausdorff upper bound for the convex hulls.
def hull(model,F):
    a=np.vstack(list(xyz(model,F).values()))
    return a[ConvexHull(a).vertices]
for F in (1,88,118,205):
    x,y=hull(r,F),hull(m,F)
    info[str(F)]=max(float(cKDTree(a).query(b)[0].max()) for a,b in [(x,y),(y,x)])
print(info,flush=True)
save(dest/'shape.json',dict(source=r.sha,trial=m.sha,checks=info))
T=np.arange(1,205.01,1/16)
measure('273',dest/'Models',times=T,directory=dest)
measure('273',OUT/'Models',True,times=T,directory=dest)
