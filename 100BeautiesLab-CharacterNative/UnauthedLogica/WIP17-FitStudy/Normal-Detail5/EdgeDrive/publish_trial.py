"""Only the local trial directory is written. Keep physical and play-time measurements separate."""
from edge_geometry import *
import ride
from scipy.spatial.transform import Rotation

def verify(n,h,ctx):
    m,p,idx=geom(n,h['phi'])
    tag=h['id'].split('_')[0]
    assert n==tag and m.sha==h['sourceSha']
    data=np.fromfile(RUN/'Pads/poses.bin','<f4').reshape(-1,9)
    selected=[t for t in rows(OUT/'Pads/scan.csv') if t['id'].startswith(n+'_')]
    assert len(selected)==8
    raw=np.vstack([data[int(t['start']):int(t['end'])] for t in selected])
    axes=-Rotation.from_quat(raw[:,1:5]).as_matrix()[:,1,:]
    result={'samples':len(raw),'radius':float(np.linalg.norm(p,axis=1).max())}
    if n!='27':
        parts=xyz(m,1)
        a,b=[np.vstack([x for k,x in parts.items() if risk(n,k)==f])@basis(h['phi']).T for f in (True,False)]
        def support(X):
            return sample(ctx,X[ConvexHull(X).vertices],axes)[0]
        margins=support(b)-support(a)
        result.update(minGap=float(margins.min()),hits=int(sum(margins<=.001)))
        assert not result['hits']
    prev=V.Rig(V.path(n,BASE/'Models'))
    model=V.Rig(V.path(n,OUT/'Models'))
    assert all(np.array_equal(z,model.raw[k]) for k,z in prev.raw.items())
    result['sha']=model.sha
    result['closure']=max(float(np.max(abs(z[0]-z[-1]))) for z in model.raw.values())
    return result
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    class Sources:
        def __truediv__(self,s):
            assert s=='Models'
            return OUT/'Sources'
    ride.HERE=OUT
    ride.SRC=Sources()
    ride.geometry=geom
    hs={h['id']:h for h in read(OUT/'Pads/hulls.json')['hulls']}
    logs={}
    results={}
    with np.load(OUT/'Pads/reference.npz') as poses:
        for n in ['11','273','280','27','30']:
            logs[n]=ride.bake(n,ctx,poses,hs)
            results[n]=verify(n,hs[logs[n]['reference']],ctx)
    save(OUT/'bake.json',logs)
    save(OUT/'protection.json',results)
    ctx.release()
