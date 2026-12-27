"""Retain every relative transform. Move only world Y of hips, with both neighboring keys covering each dip."""
from locked import *
from contact import Check
from itertools import groupby
def floor(m,F):
    low=[]
    for i in range(0,len(F),152):
        w=Check(m,F[i:i+152]);y=np.full(len(w.F),.5)  # only need the negative minimum
        for u in np.flatnonzero(w.lo[:,:,1].min(0)<.5):
            j,v,_=m.geom[w.keys[u]]
            M=w.T[:,j,1];y=np.minimum(y,(M[:,:3]@v.T).min(1)+M[:,3])
        assert np.isfinite(y).all()
        low.append(y)
    return np.concatenate(low)
def correct(n):
    m=Model(n,dst)
    folder=m.path.parent
    meta=read(folder/'model.json')
    assert 'rootLift' not in meta
    hip=m.j[0];assert hip not in m.parent
    F=np.r_[np.arange(1,88.01,1/32),np.arange(118,205.01,1/32)]
    y=floor(m,F)
    a=np.zeros(89)
    for t,v in zip(np.minimum(F,206-F),y):
        if v<-.0003:
            for u in (int(t),int(np.ceil(t))):
                a[u]=max(a[u],.006-v)
    assert a[1]==a[88]==0
    a[2:88]=np.maximum(a[2:88],.42*np.maximum(a[1:87],a[3:89]))
    assert .001<a.max()<.26
    q=sample(m,m.doc['animations'][0],hip,'translation')
    data=m.get(q['output']);f=np.arange(1,206)
    data[:,1]+=.001*a[np.minimum(88,np.minimum(f,206-f))]
    data=data.astype('<f4')
    q['output']=m.put(data)
    p=next(folder.glob('*-motion.json'));motion=read(p)
    z,=[r for r in motion['tracks']if r['bone']=='hips' and not r['rotation']]
    z['data']=(data.astype(float)*[-1,1,1]).round(10).ravel().tolist()
    save(p,motion)
    m.write(m.path)
    old=meta['sha256']
    meta.update(sha256=digest(m.path),motion=digest(p),rootLift=[[i,float(x)]for i,x in enumerate(a)if x])
    save(folder/'model.json',meta)
    check(folder)
    r=Model(n,dst)
    assert np.array_equal(r.fk([1,88,118,205]),m.fk([1,88,118,205]))
    after=floor(r,F+np.where(F<88,1/64,np.where(F>118,-1/64,0)))
    assert after.min()>=-.001 and min(y+np.interp(np.minimum(F,206-F),np.arange(89),a))>=-.001
    audit=read(folder/'audit.json')
    audit.update(sha=digest(m.path),beforeLift=old,beforeFloor=float(y.min()),offsetMin=float(after.min()),peakLift=float(a.max()))
    save(folder/'audit.json',audit)
    print(n,y.min(),after.min(),a.max(),len(meta['rootLift']))
if __name__=='__main__':correct(sys.argv[1])
