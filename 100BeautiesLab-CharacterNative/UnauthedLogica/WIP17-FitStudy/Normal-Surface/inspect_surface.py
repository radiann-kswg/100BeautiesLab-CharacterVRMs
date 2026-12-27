"""Independent read-back of the trial, comparing it with the matching Ground-5 file."""
from clearance import checks
from surface_frame import *
# rig adds other helper directories with a different verify.py.
sys.path.insert(0,str(HERE))
from verify import masks,angles,gl,stats

def rolling(n,m):
    tr=m.skin({k:v[:1] for k,v in m.raw.items()})
    allv=m.hull(tr,0)
    x,y,z=(allv-C).T
    flat=np.c_[x*np.sin(ANGLES[n])+z*np.cos(ANGLES[n]),-y]
    vv=flat[ConvexHull(flat).vertices]
    t=np.arange(-180,180,.025)
    dot=vv@np.stack([np.sin(np.deg2rad(t)),np.cos(np.deg2rad(t))])
    h=dot.max(0)
    step=np.linalg.norm(np.roll(vv,-1,axis=0)-vv,axis=1)
    return dict(bottom=h[len(h)//2],span10=np.ptp(h[abs(t)<=10]),span32=np.ptp(h[abs(t)<=32]),spanFull=np.ptp(h),
                peakStep=step.max(),minimum=h.min(),maximum=h.max())

def clear_panel(a,m):
    # Compare the changed plate to the old plate in the same frames, including
    # co-moving parts. This is separate from testing the travelling sliders.
    frames=1+np.arange(87*4+1)/4
    def scan(rig):
        p=Probe(rig)
        i=next(i for i,k in enumerate(p.nn) if k.startswith('Armour pelvis G'))
        s=rig.skin(rig.interpolate(frames))
        rel=np.linalg.inv(s[p.j[i]])
        fixed=fcl.CollisionObject(p.b(i))
        out={}
        for k,name in enumerate(p.nn):
            if k==i or name.startswith('Runner'):continue
            u=rel@s[p.j[k]]
            d=u[:,:3,:3]@p.mid[k]+u[:,:3,3]-p.mid[i]
            overlap=(abs(d)<=abs(u[:,:3,:3])@p.half[k]+p.half[i]+1e-4).all(1)
            contact=[]
            for j in np.flatnonzero(overlap):
                y=fcl.CollisionObject(p.b(k),fcl.Transform(u[j,:3,:3],u[j,:3,3]))
                if fcl.collide(fixed,y,fcl.CollisionRequest(),fcl.CollisionResult()):
                    contact.append(float(frames[j]))
            if contact:out[name]=contact
        return out
    before=scan(a);after=scan(m)
    add={k:sorted(set(v)-set(before.get(k,[]))) for k,v in after.items()}
    return dict(samples=len(frames),before=len(before),after=len(after),
                extra={k:v for k,v in add.items() if v},newPairs=sorted(set(after)-set(before)))

def validate(n,ctx):
    folder=OUT/'Models'
    a=Rig(path(n,HERE/'Models'))
    m=Rig(path(n,folder))
    def meta(key):
        return json.loads(next(m.src.parent.glob('*-'+key+'.json')).read_bytes())
    data=meta('surface')
    assert m.sha==data['trial'] and a.sha==data['source']
    assert a.d['materials']==m.d['materials'][:-1]
    assert len(m.d['materials'])==len(a.d['materials'])+1
    for p,q in zip(a.parts,m.parts):
        assert p['name']==q['name'] and p['bone']==q['bone']
        if p['name'].startswith('Armour pelvis G'):continue
        assert all(np.array_equal(p[j],q[j]) for j in ('v','f','n','ibm'))
        if q['mat']!=p['mat']:assert q['name'] in data['trim']
    tracks=meta('motion')['tracks']
    assert len(tracks)==len(m.raw)
    for tr in tracks:
        rot=tr['rotation']
        k=(m.ids[tr['bone']],'rotation' if rot else 'translation')
        v=m.raw[k]
        assert np.max(abs(np.reshape(tr['data'],v.shape)*([1,-1,-1,1] if rot else [-1,1,1])-v))<1e-8
        assert np.array_equal(v[:88],v[::-1][:88])
        if k in a.raw:
            assert np.array_equal(a.raw[k][16:189],v[16:189])
            if k!=(m.root,'translation'):assert np.array_equal(a.raw[k],v)
    rest=next(x for x in m.d['animations'] if x['name']=='CoreRest')
    for ch in rest['channels']:
        q=rest['samplers'][ch['sampler']]
        v=m.acc(q['output'])
        k=(ch['target']['node'],ch['target']['path'])
        assert np.max(abs(v[0]-m.raw[k][0]))<1e-6
        if len(v)>1:
            assert k==(m.root,'translation')
            assert np.max(abs((v[:,1].astype(float)-v[0,1])*1000-meta('rest')['offsetMm']))<.0001
    from scipy.ndimage import binary_fill_holes
    delta=[];outer=[]
    for x,y in zip(masks(ctx,a,88),masks(ctx,m,88)):
        d=int(np.unpackbits(x^y).sum())
        delta.append(d)
        def solid(img):return binary_fill_holes(np.unpackbits(img).reshape(2048,2048))
        outer.append(int(np.count_nonzero(solid(x)^solid(y))) if d else 0)
    def bounds(r):
        v=r.hull(r.skin({k:j[87:88] for k,j in r.raw.items()}),0)
        return np.r_[v.min(0),v.max(0)]
    old=rolling(n,a);new=rolling(n,m)
    size=abs(bounds(a)-bounds(m)).max()
    print(n,'mask',sum(delta),max(delta),'size',size,'roll',old,new,flush=True)
    t=1+np.arange(87*64+1)/64
    floor=np.concatenate([m.floor(m.skin(m.interpolate(f))) for f in np.array_split(t,8)])
    report=dict(source=a.sha,trial=m.sha,tracks=len(tracks),primitives=len(m.parts),
                triangles=sum(len(p['f']) for p in m.parts),renderer=ctx.info['GL_RENDERER'],
                directions=angles,deltaPixels=delta,perimeterPixels=outer,boundsDeltaMm=size,before=old,after=new,
                step=1/64,floor=stats(floor,t),restHeight=floor[0]+meta('rest')['offsetMm'][-1])
    report['sliders']=checks(n,folder,16 if n=='30' else 8)
    report['panel']=clear_panel(a,m)
    assert size<.001 and report['sliders']['radius']<175
    assert not report['sliders']['pairs'] and not report['panel']['extra']
    assert abs(report['restHeight'])<.001 and floor.min()>-.001
    assert new['spanFull']<old['spanFull'] and new['peakStep']<=old['peakStep']+.001
    print(n,'panel',str(report['panel'])[:210],report['floor'],flush=True)
    (OUT/('metrics-'+n+'.json')).write_text(json.dumps(report,indent=1)+'\n')

if __name__=='__main__':
    ctx=gl.create_standalone_context()
    for n in sys.argv[1:] or IDS:validate(n,ctx)
