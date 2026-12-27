"""Read-only inspection of one Clear-755 candidate against the exact Stability/Settle handoff."""
from mask import *
from contact import sweep
from inspect16 import intervals
def inspect(directory,n):
    assert n in ('LR3','ID1','LD1','LE2','LR1')
    candidate,=(directory/n).glob('*.vrm')
    originalSHA=digest(candidate)
    a,b=original(n),Model(n,directory)
    assert b.path==candidate
    assert a.doc['skins']==b.doc['skins'] and a.j==b.j
    result=dict(id=n,sha=originalSHA,reference=digest(a.path),baselineOnly=originalSHA==digest(a.path))
    if result['baselineOnly'] and '--selftest' not in sys.argv:raise ValueError('Unmodified baseline')
    if set(a.geom)!=set(b.geom):raise ValueError('Reconcile renamed or split parts before pair comparison')
    f=np.arange(4,821)/4
    fixed=protect(a)
    names=lambda o:[o.nodes[k]['name'] for k in o.j]
    assert names(a)==names(b)
    indices=[i for i,v in enumerate(names(a))if v in fixed]
    changed=set()
    drift=0.
    for k,(j,p,t) in a.geom.items():
        z,q,u=b.geom[k]
        if z!=j or not np.array_equal(p,q) or not np.array_equal(t,u):changed.add(k)
    for i in range(0,len(f),80):
        times=f[i:i+80]
        x,y=a.fk(times),b.fk(times)
        hot=np.flatnonzero((x!=y).any((0,2,3)))
        changed.update(k for k,(j,_,_)in b.geom.items() if j in hot)
        if indices:drift=max(drift,float(np.max(abs(x[:,indices]-y[:,indices]))))
    result.update(fixedTransformDelta=drift,changed=sorted(changed))
    ctx=moderngl.create_standalone_context(require=430)
    ctx.scissor=None
    # The renderer releases framebuffers only after a persistent fallback is bound.
    compare.__globals__['standby']=ctx.simple_framebuffer((1,1))
    result['renderer']=ctx.info['GL_RENDERER']
    result['masks']={}
    for t in (1,88,118,205):
        data=compare(ctx,a,b,t)
        result['masks'][t]=dict(pixels=sum(i+j for _,_,i,j in data),directions=len(data))
    ctx.release()
    prior=intervals(scan(n),'contacts',4)
    old={k:len(v) for k,v in prior.items() if changed.intersection(k)}
    new={tuple(sorted(k)):len(v) for k,v in sweep(b,changed,f).items()} if changed else {}
    result.update(cleared=sorted(old.keys()-new.keys()),added=sorted(new.keys()-old.keys()),
        longer=[[*k,old[k],new[k]]for k in sorted(old.keys()&new.keys())if new[k]>old[k]],
        before=sum(old.values()),after=sum(new.values()))
    assert digest(candidate)==originalSHA
    print(n,originalSHA[:12],result['masks'],len(result['cleared']),len(result['added']),len(result['longer']),drift)
    if not result['baselineOnly']:
        dest=folder/'Incoming';dest.mkdir(exist_ok=True)
        save(dest/(n+'-'+originalSHA[:12]+'.json'),result)
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    inspect(Path(sys.argv[1]),sys.argv[2])
