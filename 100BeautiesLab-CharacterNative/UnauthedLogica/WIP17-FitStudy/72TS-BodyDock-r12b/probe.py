"""Recompute the r12 first-touch test on the exported r12b geometry."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
prev=here.parent/'72TS-BodyDock-r12'
sys.path.insert(0,str(prev))
from contact import h,W,CORE,gpu,SH,DIV,np

def solve(k,root):
    src=root/k/'dock.glb'
    g,b=h.unpack(src)
    faces=np.vstack([v[f] for v,f,p in h.mesh(g,b,g['nodes'][h.names(g)[CORE]])]).astype(float)*1000
    faces=faces[np.linalg.norm(faces,axis=2).max(1)>171.]
    q=h.paths(g,b)[CORE,'rotation'][1].astype(float)
    q/=np.linalg.norm(q,axis=1,keepdims=True)
    f=np.arange(92*DIV+1)/DIV
    i=f.astype(int);a=q[i];b=q[i+1]
    b=np.where((a*b).sum(1,keepdims=True)<0,-b,b)
    theta=np.arccos(np.clip((a*b).sum(1,keepdims=True),-1,1))
    t=(f-i)[:,None]
    v=a*(1-t)*np.sinc(theta*(1-t)/np.pi)+b*t*np.sinc(theta*t/np.pi)
    v/=np.linalg.norm(v,axis=1,keepdims=True)
    r,inv=np.unique(v,axis=0,return_inverse=True)
    matrices=np.zeros((len(r),3,4))
    matrices[:,:,:3]=h.mat(r)
    p=gpu.up(matrices)
    data=gpu.up(np.column_stack([faces.reshape(-1,3),np.ones(3*len(faces))]))
    angle=np.arange(-10,11)*np.pi/20
    rim=gpu.up(np.column_stack([8*np.sin(angle),8*np.cos(angle),np.zeros((21,2))]))
    hits=gpu.up(np.full(4*((len(r)+1)//2),10.,'f'))
    groups=(len(faces)+63)//64
    for i in range(0,len(r),96):
        count=min(96,len(r)-i)
        jobs=np.zeros((count,groups,4),'I')
        jobs[:,:,0]=64*np.arange(groups)
        jobs[:,:,1]=len(faces)
        jobs[:,:,2]=i+np.arange(count)[:,None]
        gpu.run(SH,count*groups,tri=data,poses=p,rim=rim,jobs=gpu.up(jobs,'UINT'),hits=hits)
    stroke=gpu.raw(hits).view('f')[:len(r)*2].reshape(-1,2)[inv.reshape(-1)].astype(float)-4
    print(k,gpu.dev,len(faces),len(r),stroke.min(0),stroke.max(0),flush=True)
    assert stroke.min()>-3 and stroke.max()<3
    assert np.hypot(102,152.5-stroke.max())-8>171
    ref=np.loadtxt(prev/(k+'-contact.csv'),delimiter=',')
    shift=float(abs(ref[:,1:]-stroke).max())
    assert shift<.00005,shift
    doc,data=h.unpack(src)
    tracks=h.paths(doc,data)
    times=tracks[CORE,'rotation'][0]
    gaps={}
    for j,s in enumerate((-1,1)):
        t,v,_=tracks['LowerKeeper__'+str(s),'translation']
        err=np.hstack([stroke[:,j]-152.5-1000*np.interp(np.interp(a,np.arange(601),times),t,v[:,2]) for a in (f,600-f)])
        gaps[str(s)]={'samples':len(err),'minMm':float(err.min()),'maxMm':float(err.max())}
        assert abs(err).max()<.001
    with (root/k/'contact.json').open('x') as out:
        json.dump(dict(glb=h.sha(src),device=gpu.dev,div=DIV,poses=len(r),testedTriangles=len(faces),
            deltaVsR12Mm=shift,clearance=gaps),out,indent=2)
if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    for k in ('4030','4052'):solve(k,Path(sys.argv[sys.argv.index('--')+1]))
