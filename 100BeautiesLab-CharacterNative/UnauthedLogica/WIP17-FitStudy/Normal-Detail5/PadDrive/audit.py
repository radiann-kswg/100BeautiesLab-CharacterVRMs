"""Actual rigid skinned surfaces at F1, independent contact directions and 8 second replays."""
from pads import *
import re
from supports import sample as dispatch,moderngl,basis,ConvexHull
def sample(ctx,P,D):
    # Keep readbacks small when another Unity client shares the device.
    pieces=[]
    for offset in range(0,len(D),4096):
        directions=D[offset:offset+4096]
        try:pieces.append(dispatch(ctx,P,directions)[0])
        except moderngl.Error as exc:
            print(str(exc),'CPU block',offset,flush=True)
            pieces.append(np.concatenate([(d@P.T).max(1) for d in np.array_split(directions,32)]))
    return np.concatenate(pieces),None
from report import RUN,rows
def xyz(m,frame):
    sk=m.skin({k:v[frame-1:frame] for k,v in m.raw.items()})
    def posed(p):
        a=sk[p['bone']][0]
        return p['v']@a[:3,:3].T*1000+a[:3,3]-V.C
    return {p['name']:posed(p) for p in m.parts}
def reduce(pts):
    return pts[ConvexHull(pts).vertices]
def compute(n,ctx,dirs):
    src=V.Rig(V.path(n,BASE/'Models'))
    model=V.Rig(V.path(n,OUT/'Models'))
    assert len(set(p['name'] for p in model.parts))==len(model.parts)
    for k,v in src.raw.items(): assert np.array_equal(model.raw[k][87:118],v[87:118])
    reset=max(float(abs(v[0]-v[-1]).max()) for v in model.raw.values())
    result=dict(sha=model.sha,source=src.sha,frames=205,returnKeyMax=reset)
    if n in ['27','30']:
        assert all(np.array_equal(v,model.raw[k]) for k,v in src.raw.items())
        assert src.d['meshes']==model.d['meshes']
        return result
    def protected(k):
        return bool(re.match('(?:V2_|Seat )[LR] (pin|connector)',k)) if n!='280' else k.startswith(('280 Cell','280 Pilot lamp','280 Bus'))
    old=xyz(src,88);new=xyz(model,88)
    p,q=[np.vstack(list(v.values())) for v in (old,new)]
    result['normalBoundsDeltaMm']=float(max(abs(p.min(0)-q.min(0)).max(),abs(p.max(0)-q.max(0)).max()))
    result['normalSupportDeltaMm']=float(abs(sample(ctx,reduce(p),dirs[:4096])[0]-sample(ctx,reduce(q),dirs[:4096])[0]).max())
    files=rows(OUT/'Support/scan.csv')
    raw=np.fromfile(RUN/'Support/poses.bin',dtype='<f4').reshape(-1,9)
    seq=[raw[int(t['start']):int(t['end'])] for t in files if t['id'].startswith(n+'_')]
    h=next(h for h in read(OUT/'Support/hulls.json')['hulls'] if h['id'].startswith(n+'_'))
    live=-R.from_quat(np.vstack(seq)[:,1:5]).as_matrix()[:,1,:]@basis(h['phi'])
    for key,m in zip(['before','after'],[src,model]):
        parts=xyz(m,1)
        t=reduce(np.vstack([x for k,x in parts.items() if protected(k)]))
        safe=reduce(np.vstack([x for k,x in parts.items() if not protected(k)]))
        v=dict(radiusMm=float(np.linalg.norm(np.vstack([t,safe]),axis=1).max()))
        for group,axes in [('sphere',dirs),('sameRunDirections',live)]:
            height=sample(ctx,safe,axes)[0]-sample(ctx,t,axes)[0]
            v[group]=dict(minMm=float(height.min()),samples=len(height),atRisk=int(sum(height<.001)))
        result[key]=v
    print(n,result['normalBoundsDeltaMm'],result['normalSupportDeltaMm'],result['before'],result['after'],flush=True)
    return result

if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    a=(np.arange(90000)+.5);y=1-2*a/len(a);phi=a*2.39996322972865;rho=np.sqrt(1-y*y)
    dirs=np.c_[rho*np.cos(phi),y,rho*np.sin(phi)]
    np.random.default_rng(73).shuffle(dirs)
    save(OUT/'support-check.json',dict(device=ctx.info['GL_RENDERER'],models={n:compute(n,ctx,dirs) for n in ['11','273','280','27','30']}))
    ctx.release()
