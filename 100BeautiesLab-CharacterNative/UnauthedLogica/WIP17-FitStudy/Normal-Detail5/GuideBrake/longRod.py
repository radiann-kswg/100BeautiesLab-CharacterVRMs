"""Counterfactual only. Place ServiceDrive's longer upper rods in the new pose sequence."""
from relief import *
def test():
    r=V.Rig(V.path('30',ROOT/'Models'));prev=V.Rig(original('30'))
    names=[p['name'] for p in r.parts]
    for s in ['L','R']:
        i=names.index('Rail door rod '+s+' 490')
        p=r.parts[i];q=next(part for part in prev.parts if part['name']==p['name'])
        assert p['bone']==q['bone']
        a,b=[base(t,m.skin({k:v[:1] for k,v in m.raw.items()}))[:,:3] for m,t in [(r,p),(prev,q)]]
        print(s,a.min(0),a.max(0),b.min(0),b.max(0))
        assert np.max(abs(a.min(0)-b.min(0)))<.01 and np.max(abs(a.max(0)[:2]-b.max(0)[:2]))<.01
        r.parts[i]=q
    verts,obs=bounds(r,r.skin({k:v[:1] for k,v in r.raw.items()}))
    corners=np.stack([np.where(np.indices((2,2,2)).reshape(3,-1).T,x.min(0),x.max(0)) for x in verts])
    hits=defaultdict(list)
    req=fcl.CollisionRequest(num_max_contacts=1)
    for ts in np.array_split(T,16):
        sk=r.skin(r.interpolate(ts))
        for t,z in zip(ts,np.stack([sk[p['bone']] for p in r.parts],1)):
            cloud=corners@z[:,:3,:3].transpose(0,2,1)+z[:,None,:3,3]
            lo=cloud.min(1);hi=cloud.max(1)
            for s in ['L','R']:
                i=names.index('Rail door rod '+s+' 490')
                for j in np.flatnonzero(((lo<=hi[i])&(hi>=lo[i])).all(1)):
                    if j==i:continue
                    for k in [i,j]:obs[k].setTransform(fcl.Transform(z[k,:3,:3].copy(),z[k,:3,3].copy()))
                    if fcl.collide(obs[i],obs[j],req,fcl.CollisionResult()):hits[names[i]+' / '+names[j]].append(float(t))
    pairs={k:[len(f),f[0],f[-1]] for k,f in hits.items()}
    print(pairs)
    save(ROOT/'longRod.json',dict(guide=r.sha,rods=prev.sha,poses=len(T),pairs=pairs))
if __name__=='__main__':test()
