"""Two discretisations of the actual F1 hull. Never a sphere collider."""
from body5 import *
from scan import rotate
YAW={'11':0,'273':72.75,'30':90,'27':0,'280':5.5}
def alternate(m,main):
    phi=np.deg2rad(main['phi'])
    B=np.array([[np.sin(phi),0,np.cos(phi)],[0,1,0],[-np.cos(phi),0,np.sin(phi)]])
    raw=(m.P-C)@B.T
    v=raw[ConvexHull(raw).vertices]
    groups=[];weights=[]
    for beta,w,count in [(0,1.,1440),(2,1.,720),(5,.98,720),(15,.76,360),(30,.54,180),(60,.26,60),(90,.25,1)]:
        for sign in ([1,-1] if beta else [1]):
            t=np.arange(count)*2*np.pi/count
            c,s=np.cos(np.deg2rad(beta)),np.sin(np.deg2rad(beta))*sign
            groups.append(np.c_[c*np.sin(t),-c*np.cos(t),np.full_like(t,s)])
            weights.extend([w]*count)
    d=np.vstack(groups)
    support=np.concatenate([(a@v.T).argmax(1) for a in np.array_split(d,30)])
    h=np.sum(d*v[support],axis=1)
    def errors(p):
        return h-np.max(d@np.asarray(p).T,axis=1)
    def err(p):
        e=errors(p)
        return [round(float(x.max()),5) for x in (e[:1440],e[:4320],e)]
    main['sampleErrorMm']=err(np.reshape(main['xyz'],(-1,3)))
    out=[v[support[0]]]
    for _ in range(119):
        k=np.argmax(errors(out)*weights)
        if errors(out)[k]<1.e-7:break
        out.append(v[support[k]])
    p=np.array(out);hull=ConvexHull(p);tri=hull.simplices.copy()
    a,b,c=p[tri].transpose(1,0,2)
    flip=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(1)<0
    tri[flip]=tri[flip,::-1]
    assert len(tri)<=250 and len(p)==120
    return dict(id=m.n+'_alt',sha=m.rig.sha,mass=main['mass'],phi=main['phi'],budget=len(p),cg=main['cg'],
                xyz=p.ravel().round(7).tolist(),tri=tri.ravel().tolist(),sampleErrorMm=err(p))
def setup():
    existing=read(WORK/'Physics/hulls.json')['hulls']
    data=[]
    for n in IDS:
        m=RigidCore(n,WORK/'Models')
        orig=next(x for x in existing if x['id']==n and x['budget']==120)
        assert orig['sha']==m.rig.sha
        a=rotate(orig,YAW[n]);a['id']=n
        for k in ('err','bank','allDirs'):a.pop(k,None)
        b=alternate(m,a)
        data.extend([a,b])
        if n=='11':
            x=hulls.reduce(m,dict(phi=0,CG=read(WORK.parent/'support-11.json')['center'],mass=18,maxRadius=np.linalg.norm(m.P-C,axis=1).max()))[-1]
            alternate(m,x)
            x['id']='11_refit'
            data.append(x)
        print(n,a['sampleErrorMm'],b['sampleErrorMm'],flush=True)
    dump(WORK/'Physics/drive.json',dict(hulls=data))
if __name__=='__main__':setup()