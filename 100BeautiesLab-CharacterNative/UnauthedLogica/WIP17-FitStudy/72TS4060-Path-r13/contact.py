"""GPU readback of the actual lite payload at the two handovers and return."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.path[:0]=[str(HERE),str(W/'72TS-Path-r12/Feed')]
from diagnose import *
from roller import gpu,probe,sweep,Dock,BASE
from measure import runlength

def stats(t,err,mask):
    ids=np.where(mask)[0]
    i,j=ids[err[ids].argmin()],ids[err[ids].argmax()]
    return dict(count=len(ids),min=float(err[i]),max=float(err[j]),low_frame=float(t[i]),
                high_frame=float(t[j]),over=int((abs(err[ids])>.001).sum()))

def side(d,g,b,paths,s):
    normal=f'Support__{s}'
    wheel=f'Follower__{s}'
    feed=f'Feed__{s}_3'
    node=g['nodes'][h.names(g)[wheel]]
    tread=np.vstack([v[f] for v,f,m in h.mesh(g,b,node) if g['materials'][m['material']]['name']=='IS TS Gold bright']).astype(float)*1000
    full=paths[CORE,'translation'][0].astype(float)*24
    assert np.array_equal(full,paths[CORE,'rotation'][0].astype(float)*24)
    out={}
    for kind,start,end,n,axis in [('wheel',0,151,wheel,2),('rail',151,265,normal,1)]:
        t,x,m=paths[n,'translation']
        t=t.astype(float)*24
        aux=np.r_[t,(t[1:]+t[:-1])/2,full]
        first,last=max(0,start-1),end+(2 if kind=='wheel' else 1)
        near=np.minimum(aux,600-aux)
        grid=np.arange(first*256,last*256+1)/256.
        times=np.unique(np.r_[grid,600-grid,aux[(near>=first-.00005)&(near<=last+.00005)]])
        pos=np.interp(times,full,np.arange(601))
        mirrored=np.minimum(pos,600-pos)
        active=(mirrored>=start-.00005)&(mirrored<=end+.00005)
        stroke=np.interp(times,t,x[:,axis].astype(float)*1000)
        if kind=='wheel':
            err=probe(d,full,feed,tread,times)-stroke
        else:
            err=sweep(d,s,pos)+stroke
        hand=np.isin(times,full[[151,449]])
        use=np.isin(times,full[[265,335]])
        out[kind]=dict(contact=stats(pos,err,active),handover=stats(pos,err,hand),
                       release=float(err[~active].min()),stored=len(t))
        if kind=='rail':out[kind]['ground_handover']=stats(pos,err,use)
        print(s,kind,out[kind],flush=True)
        assert not out[kind]['contact']['over'] and err.min()>-.001
    return out

def check(root,src):
    dock=root/'4060/dock.glb'
    vrm=dock.with_name('72TS4060-Armored-WIP.vrm')
    old=W/'72TS4060-BodyDock-r12/4060/dock.glb'
    orig,raw=h.unpack(old)
    g,b=h.unpack(dock)
    v,vb=h.unpack(vrm)
    assert h.names(g)==h.names(orig)
    clips=h.paths(g,b)
    vp=h.paths(dict(v,animations=v['animations'][:1]),vb)
    base=h.paths(orig,raw)
    assert clips.keys()==base.keys()
    for key,row in clips.items():
        assert all(np.array_equal(a,z) for a,z in zip(row,base[key])),key
        if key[0].startswith(('Transfer','Ramp','Feed','Support','Follower')):
            assert all(np.array_equal(a,z) for a,z in zip(row,vp[key])),key
    d=Dock(BASE)
    ref=h.paths(*h.unpack(BASE))
    for key in [(CORE,'rotation'),(CORE,'translation'),('Ramp__Leaf','rotation'),
                ('Ramp__Slide','translation'),('Feed__-1_3','translation'),('Feed__1_3','translation')]:
        assert all(np.array_equal(a,z) for a,z in zip(ref[key],clips[key])),key
    for name in [CORE,'Ramp__Leaf','Support__-1','Support__1']:
        item=g['nodes'][h.names(g)[name]]
        tri=np.vstack([v[f] for v,f,m in h.mesh(g,b,item)]).astype(float)*1000
        if name==CORE:d.tri[name]=tri
        else:assert np.array_equal(d.tri[name],tri),name
    origin,obs=anchor(dock)
    hold=h.read(HERE/'hold.json')
    assert hold['original']==h.sha(old)
    assert np.max(abs(origin-hold['origin_mm']))<1e-6
    assert abs(max(t[:,:,1].max() for t in obs.values())-hold['projection_body_max'])<1e-6
    print('payload',len(d.tri[CORE]),flush=True)
    report=dict(dock=h.sha(dock),vrm=h.sha(vrm),full=GLB,normal=VRM,gpu=gpu.dev,origin=origin.tolist(),
        sides={str(s):side(d,g,b,clips,s) for s in (-1,1)})
    # Include the actual root height in the transferred ball floor ordinate.
    u=np.unique(d.tri[CORE].reshape(-1,3),axis=0)
    poses=np.concatenate([d.xyz[:,None,:],d.R[CORE].transpose(0,2,1)],1)
    raw,_=gpu.transform({CORE:(u,None)},poses[:,None,:,:])
    z=raw[:,0,2]
    report['touch']=runlength(abs(z)<.001)
    report['floor_key_mm']=float(abs(z[265:336]).max())
    report['return_xyz_mm']=float(abs(d.xyz-d.xyz[::-1]).max())
    report['return_R']=float(abs(d.R[CORE]-d.R[CORE][::-1]).max())
    assert z.min()>-.001 and report['floor_key_mm']<.001 and report['return_xyz_mm']<.001 and report['return_R']<1e-6
    times,bounds=envelopes(src)
    parts={}
    transforms=[]
    for name,(lo,hi,r,p,points) in bounds.items():
        parts[name]=(points,None)
        a=np.zeros((len(times),4,3))
        a[:,0,:]=p+origin
        a[:,1:,:]=r.transpose(0,2,1)
        transforms.append(a)
    raw,_=gpu.transform(parts,np.stack(transforms,axis=1))
    ground=raw[:,:,2].min(1)
    margin=raw[:,:,1].min(1)-origin[1]-hold['projection_body_max']+300
    stand=np.searchsorted(times,4.25,'right')-1
    shoes={s:float(raw[stand,[i for i,n in enumerate(parts) if n.startswith(s)],2].min()) for s in ['Track-1','Track1']}
    report.update(poses=len(times),standing=shoes,deploy_ground=[float(ground.min()),float(ground.max())],
                  projection_min=float(margin.min()),critical_frame=float(times[margin.argmin()]*24))
    print('normal',report['deploy_ground'],shoes,report['projection_min'],flush=True)
    assert abs(ground).max()<.001 and margin.min()>15.
    store('contacts.json',report)

if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root,folder=sys.argv[sys.argv.index('--')+1:]
    sys.argv=[sys.argv[0],folder]
    check(Path(root),source())
