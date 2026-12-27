"""Independent mesh/transform readback, visibility masks, runner and pelvis inspection."""
from common5 import *
from verify import gl,angles,masks,stats
from clearance import checks
from inspect_surface import clear_panel
from scipy.spatial.transform import Slerp
from scipy.ndimage import binary_fill_holes

def closed(m,n):
    f=File(m.src)
    clip,=[a for a in f.doc['animations'] if a['name']=='CoreBalance']
    raw={}
    for channel in clip['channels']:
        j=channel['target']['node']; prop=channel['target']['path']
        sam=clip['samplers'][channel['sampler']]
        v=f.get(sam['output']).astype(float)
        if j!=m.root:
            assert len(v)==1 and np.array_equal(v[0],m.raw[j,prop][0])
        else:
            t=f.get(sam['input']).ravel()
            assert len(v)==1153 and np.max(abs(t-np.arange(len(v))/384))<.00001
            raw[prop]=v
    assert len(clip['channels'])==len(set(m.raw)|{(m.root,'translation'),(m.root,'rotation')})
    data=read(name(n,'balance'))
    assert data['trial']==m.sha==read(name(n,'surface'))['trial']
    offset=np.reshape(data['position'],(-1,3))*[-1000,1000,1000]
    q=R.from_quat(np.reshape(data['rotation'],(-1,4))*[1,-1,-1,1])
    base=m.world({k:x[:1] for k,x in m.raw.items()})[m.root][0]
    dist=np.linalg.norm(offset+q.apply(base[:3,3])-raw['translation']*1000,axis=1)
    err=(R.from_quat(raw['rotation']).inv()*q*R.from_matrix(base[:3,:3])).magnitude()
    assert dist.max()<.0001 and err.max()<1.e-6
    t=np.arange(4609)*.25
    vertices=m.hull(m.skin({k:x[:1] for k,x in m.raw.items()}),0)
    pts=(vertices-base[:3,3])@base[:3,:3]
    pts=pts[vertices[:,1]<54.7]
    qs=Slerp(np.arange(1153),R.from_quat(raw['rotation']))(t)
    y=np.interp(t,np.arange(1153),raw['translation'][:,1]*1000)
    low=y+np.concatenate([(pts@b[:,1].T).min(0) for b in np.array_split(qs.as_matrix(),32)])
    return dict(samples=len(t),minimum=float(low.min()),maximumOnFloor=float(low[(t>=192)&(t<=960)].max()),
                offsetErrorMm=float(dist.max()),angleErrorRad=float(err.max()),returnMm=float(np.linalg.norm(offset[-1])))

def main(n,ctx):
    a=Rig(ground(n));m=Rig(path(n,MODELS))
    origin=Rig(path(n,OUT.parent/'Deploy-35/Models' if n=='280' else sf.SOURCE))
    assert len(m.d['materials'])==len(a.d['materials'])+2
    assert m.d['materials'][:-2]==a.d['materials']
    assert [c['name'] for c in m.d['animations']]==['CoreDeploy','CoreRest','CoreBalance']
    meta=read(name(n,'surface'))
    for b,p in zip(a.parts,m.parts):
        assert b['name']==p['name'] and b['bone']==p['bone']
        if b['name'].startswith('Armour pelvis G'):continue
        for k in ['v','n','f','ibm']:assert np.array_equal(b[k],p[k])
        if b['mat']!=p['mat']:assert b['name'] in meta['trim']
    tracks=read(name(n,'motion'))['tracks']
    assert len(m.raw)==len(tracks)
    for tr in tracks:
        q=tr['rotation']
        key=m.ids[tr['bone']],'rotation' if q else 'translation'
        v=m.raw[key]
        assert np.max(np.abs(np.reshape(tr['data'],v.shape)*([1,-1,-1,1] if q else [-1,1,1])-v))<1e-7
        assert np.array_equal(v[87],v[117]) and np.array_equal(v[:88],v[::-1][:88])
    result=dict(vrm=m.sha,source=origin.sha,tracks=len(tracks),triangles=sum(len(p['f']) for p in m.parts),
                balance=closed(m,n),renderer=ctx.info['GL_RENDERER'],angles=angles)
    print(n,result['balance'],flush=True)
    before=list(masks(ctx,origin,88));after=list(masks(ctx,m,88))
    change=[];border=[]
    def filled(a):return binary_fill_holes(np.unpackbits(a).reshape(2048,2048))
    for v,w in zip(before,after):
        changed=int(np.unpackbits(v^w).sum())
        change.append(changed)
        border.append(int((filled(v)^filled(w)).sum()) if changed else 0)
    result.update(pixels=change,perimeter=border)
    f=1+np.arange(87*64+1)/64
    yy=np.concatenate([m.floor(m.skin(m.interpolate(t))) for t in np.array_split(f,20)])
    result['deploy']=stats(yy,f)
    print(n,'mask',sum(change),sum(border),result['deploy'],flush=True)
    result['runners']=checks(n,MODELS,16 if n=='30' else 8)
    result['pelvis']=clear_panel(a,m)
    save(OUT/f'check-{n}.json',result)
    print(n,'pelvis',result['pelvis']['before'],result['pelvis']['after'],len(result['pelvis']['extra']),flush=True)
    assert not result['runners']['pairs'] and not result['pelvis']['extra']
    assert yy.min()>=-.001 and result['runners']['radius']<175
if __name__=='__main__':
    context=gl.create_standalone_context()
    for unit in sys.argv[1:] or IDS:main(unit,context)
