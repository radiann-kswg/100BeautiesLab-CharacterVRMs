"""Compare source and output geometry, RTX orthographic masks and subframe floor motion."""
from rig import *
import moderngl as gl

angles=[(a,e) for e in [-30,0,30] for a in range(0,360,18)]+[(0,90)]
def masks(ctx,a,frame):
    prog=ctx.program(vertex_shader="""#version 330
    in vec3 pos;
    uniform vec3 right, up;
    void main(){gl_Position=vec4(dot(pos,right),dot(pos,up),0,1);}""",
    fragment_shader="""#version 330
    out float val;
    void main(){val=1.;}""")
    pts=np.vstack([v for v,_,_ in a.pose(frame)])
    pts[:,1]-=380
    tris=np.vstack([p['f']+offset for offset,p in zip(np.cumsum([0]+[len(p['v']) for p in a.parts]),a.parts)])
    vb=ctx.buffer(pts.astype('f4').tobytes())
    ib=ctx.buffer(tris.astype('u4').tobytes())
    vao=ctx.vertex_array(prog,[(vb,'3f','pos')],ib)
    # 0.5 mm/px, 1024 mm field. Assert nothing gets clipped.
    target=ctx.simple_framebuffer((2048,2048),components=1)
    target.use()
    for h,p in angles:
        y,x=np.deg2rad([h,p])
        r=np.array([np.cos(y),0,-np.sin(y)])/512
        u=np.array([-np.sin(x)*np.sin(y),np.cos(x),-np.sin(x)*np.cos(y)])/512
        assert np.max(abs(pts@np.array([r,u]).T))<.999
        prog['right'].value=tuple(r)
        prog['up'].value=tuple(u)
        target.use()
        target.clear()
        vao.render()
        data=np.frombuffer(target.read(components=1),np.uint8).reshape(2048,2048)
        assert data.any(),(ctx.error,h,p,vao.vertices,pts.shape,tris.shape)
        yield np.packbits(data)
    for obj in (target,vb,ib,vao,prog):obj.release()

def profile(m,t):
    sk=m.skin(m.interpolate(t))
    return m.floor(sk)

def stats(y,t):
    i=(t>=17)&(t<=76)
    return dict(minimum=float(min(y)),min17_76=float(min(y[i])),max17_76=float(max(y[i])),
                maxAt=float(t[i][y[i].argmax()]),floor88=float(y[-1]))

def check(n,ctx,deploy):
    p=path(n,HERE/'Models');m=Rig(p)
    a=Rig(path(n,deploy if n=='280' else SOURCE))
    origin=json.loads(next(p.parent.glob('*origin.json')).read_bytes())
    j=json.loads(next(p.parent.glob('*motion.json')).read_bytes())
    f=np.array(origin['sourceFrame'])
    assert a.sha==origin['source'] and origin['trial']==m.sha and len(j['tracks'])==len(m.raw)
    assert len(a.parts)==len(m.parts) and a.d['materials']==m.d['materials']
    for l,r in zip(a.parts,m.parts):
        for k in ('v','n','f','ibm','name','bone','mat'):assert np.array_equal(l[k],r[k]),(n,l['name'],k)
    for ch in j['tracks']:
        rot=ch['rotation']
        tr=m.raw[m.ids[ch['bone']],'rotation' if rot else 'translation']
        q=np.reshape(ch['data'],tr.shape)*([1,-1,-1,1] if rot else [-1,1,1])
        assert abs(q-tr).max()<1e-8
        assert np.array_equal(tr[:88],tr[::-1][:88])
    def diff(i):
        return max(float(np.linalg.norm(x[0]-y[0],axis=1).max()) for x,y in zip(m.pose(i),a.pose(i)))
    values=[diff(i) for i in (1,88)]
    assert max(values)<.001
    count=[]
    for x,y in zip(masks(ctx,a,88),masks(ctx,m,88)):
        count.append(int(np.unpackbits(x^y).sum()))
    t=np.arange(1,88.001,1/64)
    raw=profile(a,t)
    test=profile(m,t)
    result=dict(original=a.sha,base=origin['source'],trial=m.sha,gpu=ctx.info['GL_RENDERER'],
                maxVertexDeltaMm=dict(core=values[0],normal=values[1]),directions=len(count),
                differingPixels=count,step=1/64,before=stats(raw,t),after=stats(test,t))
    if n=='280':
        legacy=Rig(path(n))
        result['localOriginal']=legacy.sha
        result['localStats']=stats(profile(legacy,t),t)
        result['localNormalDeltaMm']=max(float(np.linalg.norm(x[0]-y[0],axis=1).max())
                                         for x,y in zip(m.pose(88),legacy.pose(88)))
    if n=='30':
        p0=next(p for p in m.parts if p['name']=='V2_output bubble')
        sel=(np.interp(t,np.arange(1,89),f)>=26.5)&(np.interp(t,np.arange(1,89),f)<=46)
        d=m.skin(m.interpolate(t[sel]))[p0['bone']][:,1]
        gap=(p0['v']*1000@d[:,:3].T).min(0)+d[:,3]-test[sel]
        result['tipMinGapMm']=float(min(gap))
        assert min(gap)>1.45
    if n in ('11','273'):
        start,end=(37,46) if n=='11' else (39,44)
        src=np.interp(t,np.arange(1,89),f)
        keep=(src>=start)&(src<=end)
        result['handoverMaxGapMm']=float(test[keep].max())
        sel=t[keep]
        sk=m.skin(m.interpolate(sel))
        outside={'.1':[],'.5':[]}
        for i,ti in enumerate(sel):
            v=m.hull(sk,i)
            for limit,L in outside.items():
                xz=v[v[:,1]<=v[:,1].min()+float(limit)][:,[0,2]]
                if len(xz)<3 or np.linalg.matrix_rank(xz-xz[0])!=2 or np.max(ConvexHull(xz).equations[:,2])>0:
                    L.append(float(ti))
        result['originOutsideSupport']=outside
    rest=next(x for x in m.d['animations'] if x['name']=='CoreRest')
    for ch in rest['channels']:
        s=rest['samplers'][ch['sampler']]
        b=ch['target']['node'];k=ch['target']['path']
        v=m.acc(s['output'])
        assert np.max(abs(m.raw[b,k][0]-v[0]))<1e-6
        if len(v)>1:
            assert b==m.root and k=='translation' and len(v)==13
            dy=(v[:,1].astype(float)-v[0,1])*1000
            offsets=json.loads(next(p.parent.glob('*rest.json')).read_bytes())['offsetMm']
            assert np.max(abs(dy-offsets))<.0001 and abs(dy[-1]+test[0])<.0001
    print(n,values,sum(count),result['before'],result['after'],result.get('handoverMaxGapMm'),{k:len(v) for k,v in result.get('originOutsideSupport',{}).items()},flush=True)
    (HERE/f'metrics-{n}.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--deploy',type=Path,default=HERE.parent/'Deploy-35/Models')
    ap.add_argument('units',nargs='*')
    args=ap.parse_args()
    ctx=gl.create_standalone_context()
    for n in args.units or IDS:check(n,ctx,args.deploy)
