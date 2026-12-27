from bore import *
from edge_geometry import risk
from scipy.spatial.transform import Rotation
def check(n,ctx):
    prior=V.Rig(source(n))
    current=V.Rig(V.path(n,HERE/'Models'))
    assert all(np.array_equal(a,current.raw[k]) for k,a in prior.raw.items())
    result=dict(sha=current.sha,prior=prior.sha,device=ctx.info['GL_RENDERER'])
    a=np.arange(120000)+.5;y=1-2*a/len(a);q=a*2.39996322972865;r=np.sqrt(1-y*y)
    d=np.c_[r*np.cos(q),y,r*np.sin(q)]
    def support(p,axis=d):
        return 4*sample(ctx,p[ConvexHull(p).vertices]/4,axis)[0]
    for F in [1,88,118,205]:
        p=np.vstack(list(xyz(prior,F).values()))
        x=xyz(current,F)
        b=np.vstack(list(x.values()))
        result['delta'+str(F)]=float(abs(support(p)-support(b)).max())
        if F!=1:continue
        result['radius']=float(np.linalg.norm(b,axis=1).max())
        if n!='27':
            z,u=[np.vstack([v for k,v in x.items() if risk(n,k)==flag]) for flag in [True,False]]
            gap=support(u)-support(z)
            result['margin']=float(gap.min())
            result['unprotected']=int((gap<=.001).sum())
        if n in ('27','30'):
            hs=read(HERE/'Confirm/hulls.json')['hulls']
            X=b@basis(next(h['phi'] for h in hs if h['id'].startswith(n+'_'))).T
            tree=cKDTree(X)
            error=max(float(tree.query(np.array(o['xyz']).reshape(-1,3))[0].max()) for h in hs if h['id'].startswith(n+'_') for o in [h]+h.get('extra',[]))
            result['physicsVertexDelta']=error
    print(n,result,flush=True)
    save(HERE/(n+'-support.json'),result)
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for n in sys.argv[1:]:check(n,ctx)
    ctx.release()
