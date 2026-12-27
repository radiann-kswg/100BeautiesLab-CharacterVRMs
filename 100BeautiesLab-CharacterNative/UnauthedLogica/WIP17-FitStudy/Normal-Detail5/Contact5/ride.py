"""Bake two review-only playback clips from a real Unity reference trial. No feedback to PhysX."""
from supports import *
import shutil
from scipy.spatial.transform import Slerp

HZ=1440
REST=HZ//2
PICK={'11':2,'273':11,'27':3,'30':3,'280':21}

def continuous(q):
    q=q.as_quat()
    sign=np.where((q[1:]*q[:-1]).sum(1)<0,-1,1)
    return q*np.cumprod(np.r_[1,sign])[:,None]

def bake(n,ctx,data,hs):
    tag='7274IS'+n
    h=hs[n+'_A_'+str(PICK[n])]
    phi=h['phi'];B=basis(phi)
    m,p,_=geometry(n,phi)
    src=V.path(n,SRC/'Models')
    assert m.sha==h['sourceSha']==V.digest(src)
    target=HERE/'Models'/tag
    target.mkdir(exist_ok=True,parents=True)
    file=V.File(src)
    play=dict(model=tag,fps=24,sub=HZ//24)
    log=dict(source=m.sha,reference=h['id'],projection={})
    def root(name,default):
        key=(m.root,name)
        return m.raw[key][0] if key in m.raw else m.nodes[m.root].get(name,default)
    baseT=np.asarray(root('translation',[0.,0.,0.]))*1000
    baseQ=R.from_quat(root('rotation',[0,0,0,1]))
    poses=[]
    for key,suffix in [('forward','_f'),('reverse','_b')]:
        native=data[h['id']+suffix].astype(float)
        assert native.shape==(2970,7)
        # Subdivide the measured motion, without changing the horizontal trajectory or rotation.
        native=np.vstack(([0.,native[0,1],0.,0.,0.,0.,1.],native))
        t0=np.arange(len(native))
        ticks=np.arange(1,4*(len(native)-1)+1)/4
        dense=Slerp(t0,R.from_quat(native[:,3:]))(ticks)
        native=np.column_stack([np.interp(ticks,t0,x) for x in native[:,:3].T]+[dense.as_quat()])
        # Lower from the original dock before the first PhysX step, with the core closed.
        simQ=R.from_quat(np.vstack(([0,0,0,1],native[:,3:])))
        actual=sample(ctx,p,-simQ.as_matrix()[:,1,:])[0]
        delta=actual[1:]-1000*native[:,1]
        x=np.arange(REST+1)/REST
        ease=x**3*(10+x*(-15+6*x))
        center=np.zeros((REST+1+len(native),3))
        center[:REST+1,1]=V.C[1]+(actual[0]+.004-V.C[1])*ease
        center[REST+1:]=native[:,:3]@B*1000
        center[REST+1:,1]=actual[1:]+.004
        q=R.from_matrix(np.concatenate((np.repeat(np.eye(3)[None],REST,0),B.T@simQ.as_matrix()@B)))
        off=center-q.apply(V.C)
        play[key]=dict(position=(off*[-.001,.001,.001]).round(10).ravel().tolist(),
                       rotation=(continuous(q)*[1,-1,-1,1]).round(10).ravel().tolist())
        clip=dict(name='Core'+key.title(),channels=[],samplers=[])
        t=np.arange(len(off))/HZ
        clock=file.put(t,bounds=True)
        one=file.put([0.],bounds=True)
        def channel(j,prop,v):
            clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=j,path=prop)))
            clip['samplers'].append(dict(input=clock if len(v)>1 else one,output=file.put(v),interpolation='LINEAR'))
        for (j,prop),v in m.raw.items():
            if j!=m.root:channel(j,prop,v[:1])
        channel(m.root,'translation',(q.apply(baseT)+off)*.001)
        channel(m.root,'rotation',continuous(q*baseQ))
        file.doc['animations'].append(clip)
        poses.append((q,off))
        log['projection'][key]=dict(samples=len(t),seconds=t[-1],maxLiftMm=float(delta.max()+.004),maxDropMm=float(-delta.min()-.004))
    result=target/src.name
    file.write(result)
    uid=V.digest(result)
    for ext in ('surface','balance','rest','motion'):
        path=src.parent/(tag+'-'+ext+'.json')
        d=read(path)
        if 'trial' in d:
            assert d['trial']==m.sha
            d['trial']=uid
            save(target/path.name,d)
        else:shutil.copyfile(path,target/path.name)
    play['trial']=uid
    save(target/(tag+'-ride.json'),play)
    old,new=V.File(src),V.File(result)
    assert old.bin==new.bin[:len(old.bin)]
    assert old.doc['animations']==new.doc['animations'][:-2]
    for field in ('nodes','meshes','skins','materials','extensions'):
        assert old.doc[field]==new.doc[field]
    for clip,(q,off) in zip(new.doc['animations'][-2:],poses):
        ch={(c['target']['node'],c['target']['path']):new.get(clip['samplers'][c['sampler']]['output']) for c in clip['channels']}
        for k,val in m.raw.items():
            if k[0]!=m.root:assert np.array_equal(ch[k],val[:1])
        rot=R.from_quat(ch[(m.root,'rotation')])*baseQ.inv()
        dt=ch[(m.root,'translation')]*1000.-rot.apply(baseT)
        assert (rot*q.inv()).magnitude().max()<1.e-6 and abs(dt-off).max()<.001
        # Test the encoded glTF root interpolation halfway between consecutive keys.
        mid=Slerp(np.arange(len(q)),rot)(np.arange(len(q)-1)+.5)
        tr=ch[(m.root,'translation')].astype(float)*1000
        y=((tr[1:]+tr[:-1])*.5+mid.apply(V.C-baseT))[REST:,1]
        floor=y-sample(ctx,p,-(mid.as_matrix()[REST:,1,:]@B.T))[0]
        log['projection'][clip['name'][4:].lower()].update(minInterpolatedMm=float(floor.min()),maxInterpolatedMm=float(floor.max()))
    log['trial']=uid
    print(tag,uid[:12],log['reference'],[round(d['minInterpolatedMm'],6) for d in log['projection'].values()],flush=True)
    return log

if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    logs={}
    for n,num in PICK.items():
        group='Damp' if num>=10 else 'Trim' if n=='30' and num!=5 else 'Final'
        hs={h['id']:h for h in read(HERE/group/'hulls.json')['hulls']}
        with np.load(HERE/group/'reference.npz') as data:
            logs[n]=bake(n,ctx,data,hs)
    save(HERE/'bake.json',logs)
    ctx.release()
