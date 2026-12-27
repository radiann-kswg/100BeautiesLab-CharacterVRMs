"""Geometry, motion data and unchanged reference checks. No generated Unity assets."""
from fitlib import *
import support_check, shape_check
from edge_geometry import risk
from guard_hulls import basis
from scipy.spatial import ConvexHull

def verify(n,ctx):
    p=V.Rig(original(n)); r=V.Rig(edited(n))
    changes=read(FIT/(n+'-fit.json'))
    assert (p.sha,r.sha)==(changes['source'],changes['sha'])
    assert r.b[:len(p.b)]==p.b
    assert r.d['accessors'][:len(p.d['accessors'])]==p.d['accessors']
    assert r.d['bufferViews'][:len(p.d['bufferViews'])]==p.d['bufferViews']
    for k in p.d:
        if k not in ['meshes','buffers','bufferViews','accessors']:assert p.d[k]==r.d[k],k
    assert 'VRMC_vrm' in p.d['extensions']
    assert len(r.parts)==len(p.parts)==len(r.d['meshes'])
    changed=[]
    for i,(a,b) in enumerate(zip(p.parts,r.parts)):
        assert (a['bone'],a['name'],a['mat'])==(b['bone'],b['name'],b['mat'])
        if any(not np.array_equal(a[k],b[k]) for k in ('v','n','f')):changed.append(a['name'])
    assert set(changed)==set(changes['changes'])
    clips={}
    for clip in r.d['animations']:
        keys=0
        for c in clip['channels']:
            samp=clip['samplers'][c['sampler']]
            for k in ['input','output']:
                ix=samp[k]
                assert np.array_equal(r.acc(ix),p.acc(ix))
            keys+=len(r.acc(samp['input']))
        clips[clip['name']]=dict(channels=len(clip['channels']),keys=keys)
    assert set(clips)=={'CoreDeploy','CoreBalance','CoreRest','CoreForward','CoreReverse'}
    sha={}
    for old in original(n).parent.glob('*.json'):
        new=edited(n).parent/old.name
        a=read(old);b=read(new)
        if 'trial' in a:
            assert a['trial']==p.sha
            a['trial']=r.sha
        assert a==b
        sha[old.name]=digest(new)
    assert len(sha)==5
    def bounds(m):
        sk=m.skin(m.interpolate(T))
        floor=m.floor(sk)
        h=m.hull(sk,np.searchsorted(T,88))
        return floor,[float(h[:,1].min()),float(h[:,1].max())]
    a,ah=bounds(p);b,bh=bounds(r)
    report=dict(prior=p.sha,sha=r.sha,clips=clips,rigid=len(p.parts),changed=changed,sidecars=sha,
                floorMinMm=[float(x.min()) for x in (a,b)],belowMinus001mm=[int((x<-.001).sum()) for x in (a,b)],
                maxFloorDeltaMm=float(np.abs(a-b).max()),heightRange88=[ah,bh])
    # Compare identical sets of the original 120k support directions. Hull vertices also checked both ways.
    t=np.arange(120000)+.5;y=1-2*t/len(t);q=t*2.39996322972865;rad=np.sqrt(1-y*y)
    d=np.c_[rad*np.cos(q),y,rad*np.sin(q)]
    def height(v):return 4*sample(ctx,v[ConvexHull(v).vertices]/4,d)[0]
    report['gpu']=ctx.info['GL_RENDERER']
    for F in [1,88,118,205]:
        u=xyz(p,F);v=xyz(r,F)
        x=np.vstack(list(u.values()));z=np.vstack(list(v.values()))
        delta=height(x)-height(z)
        report[str(F)]=dict(maxSupportDeltaMm=float(abs(delta).max()),changedAbove001mm=int((abs(delta)>.001).sum()),
            maxHullVertexDistanceMm=max(float(cKDTree(j).query(i[ConvexHull(i).vertices])[0].max()) for i,j in [(x,z),(z,x)]))
        if F in (1,205):
            report[str(F)]['radius']=[float(np.linalg.norm(k,axis=1).max()) for k in (x,z)]
        if F==1 and n in ('27','30'):
            hs=[h for h in read(SD/'Confirm/hulls.json')['hulls'] if h['id'].startswith(n+'_')]
            tree=cKDTree(z@basis(hs[0]['phi']).T)
            report['physicsVertexDelta']=max(float(tree.query(np.array(o['xyz']).reshape(-1,3))[0].max()) for h in hs for o in [h]+h.get('extra',[]))
        if F==1 and n!='27':
            report['riskMarginMm']=[]
            for model in (u,v):
                prot,outer=[np.vstack([a for k,a in model.items() if risk(n,k)==flag]) for flag in [True,False]]
                report['riskMarginMm'].append(float((height(outer)-height(prot)).min()))
    print(n,{k:v for k,v in report.items() if k not in ['sidecars','clips','changed']})
    save(FIT/(n+'-verify.json'),report)
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for n in sys.argv[1:] or UNITS:verify(n,ctx)
    ctx.release()
