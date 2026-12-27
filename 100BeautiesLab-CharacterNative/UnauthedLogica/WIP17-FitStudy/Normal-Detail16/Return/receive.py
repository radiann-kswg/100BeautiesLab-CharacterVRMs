"""Read-only inspection of one Clear-755 candidate against the exact Stability/Settle handoff."""
from mask import *
from contact import sweep
from inspect16 import intervals
def check_keys(a,b):
    f=b.path.parent
    file,=f.glob('*-motion.json')
    roll,=f.glob('*-roll.json')
    m=read(file)
    assert m['frames']==205 and m['fps']==24
    assert digest(next(a.path.parent.glob('*-roll.json')))==digest(roll)
    local={(v['bone'],v['rotation']):np.array(v['data']) for v in m['tracks']}
    delta=0.
    for (i,k),v in b.tracks.items():
        r=k=='rotation'
        values=v(np.arange(1,206)).as_quat() if isinstance(v,Slerp) else v
        if len(values)==1:continue
        name=b.nodes[i]['name']
        expected=values*([1,-1,-1,1] if r else [-1,1,1])
        stored=local.pop((name,r)).reshape(expected.shape)
        if r:stored*=np.where((expected*stored).sum(1,keepdims=True)<0,-1,1)
        delta=max(delta,float(abs(expected-stored).max()))
    assert delta<1e-6 and not local,(delta,len(local))
    q=np.r_[1,88:119,205]
    x,y=a.fk(q),b.fk(q)
    hi=float(abs(x-y).max())
    raw=True
    for v,w in zip(a.doc['animations'][0]['samplers'],b.doc['animations'][0]['samplers'],strict=True):
        u=a.get(v['output']);z=b.get(w['output'])
        raw&=np.array_equal(u if len(u)==1 else u[q-1],z if len(z)==1 else z[q-1])
    return dict(motion=digest(file),roll=digest(roll),maxKeyDelta=delta,unchangedEndKeys=bool(raw),
        endMatrixMaxDelta=hi,unchangedEnds=bool(raw and hi<1e-8))

def inspect(directory,n):
    assert n in ('LR3','ID1','LD1','LE2','LR1')
    candidate,=(directory/n).glob('*.vrm')
    originalSHA=digest(candidate)
    a,b=original(n),Model(n,directory)
    assert b.path==candidate
    assert a.doc['skins']==b.doc['skins'] and a.j==b.j
    result=dict(id=n,sha=originalSHA,reference=digest(a.path),baselineOnly=originalSHA==digest(a.path))
    result.update(check_keys(a,b))
    if result['baselineOnly']:
        assert result['motion']==digest(next(a.path.parent.glob('*-motion.json')))
    meta=candidate.parent/'retime.json'
    result['retime']=None
    if meta.is_file() and read(meta)['vrm']==originalSHA:
        result['retime']=digest(meta)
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
    compare.__globals__['standby']=ctx.framebuffer(color_attachments=[ctx.texture((16,16),1,dtype='f1')])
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
    if result['retime']:
        assert digest(meta)==result['retime']
        note=read(meta)
        result['authorTransient']=note['transient_pairs']
        assert note['source']==result['reference']
        result['authorPairs']=note['pairs']
        result['sameChange']=bool(note['pairs'][1]-note['pairs'][0]==len(new)-len(old))
    basePairs=scan(n)
    result['pairs']=[len(prior),len(prior)+len(new)-len(old)]
    result['transient']=[basePairs['transient'],basePairs['transient']+len(new)-len(old)] if result['unchangedEnds'] else None
    print(n,originalSHA[:12],result['masks'],len(result['cleared']),len(result['added']),len(result['longer']),drift)
    if '--selftest' not in sys.argv:
        dest=folder/'Incoming';dest.mkdir(exist_ok=True)
        save(dest/(n+'-'+originalSHA[:12]+'.json'),result)
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    inspect(Path(sys.argv[1]),sys.argv[2])
