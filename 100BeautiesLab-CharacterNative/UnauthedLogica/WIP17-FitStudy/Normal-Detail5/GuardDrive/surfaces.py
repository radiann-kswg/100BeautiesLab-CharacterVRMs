from guards import *
from check import bounds,fcl
from guard_hulls import sample,moderngl, basis
from stats5 import read as csvrows
import re

def xyz(m,f):
    s=m.skin({k:v[f-1:f] for k,v in m.raw.items()})
    return {p['name']:base(p,s)[:,:3] for p in m.parts}

def gpu(n,ctx,before,m):
    def risk(k):
        if n=='11':return k in ('Seat eye','V2_eye','V2_visor')
        if n=='280':return k.startswith(('280 Cell','280 Bus','280 Pilot lamp','280 Display housing'))
        return k.startswith(('Rail hinge rod','Pin hinge pin'))
    a=np.arange(90000)+.5
    y=1-2*a/len(a);q=a*2.39996322972865;r=np.sqrt(1-y*y)
    directions=np.c_[r*np.cos(q),y,r*np.sin(q)]
    def height(P,d):
        pts=P[ConvexHull(P).vertices]
        return np.concatenate([sample(ctx,pts,k)[0] for k in np.array_split(d,32)])
    res={}
    for key,obj in [('before',before),('after',m)]:
        parts=xyz(obj,1)
        P,Q=[np.vstack([x for k,x in parts.items() if risk(k)==b]) for b in (True,False)]
        res[key]=dict(radius=float(np.linalg.norm(np.vstack([P,Q]),axis=1).max()))
        for group,path in [('sphere',None),('pad',RUN.parent/'pad-drive'),('guard',RUN)]:
            if path is None:d=directions
            else:
                if group=='guard' and not (OUT/'Support/scan.csv').exists():continue
                data=(OUT if group=='guard' else PAD)/'Support'
                h=next(x for x in read(data/'hulls.json')['hulls'] if x['id'].startswith(n+'_'))
                f=np.fromfile(path/'Support/poses.bin','<f4').reshape(-1,9)
                arr=[f[int(t['start']):int(t['end'])] for t in csvrows(data/'scan.csv') if t['id'].startswith(n+'_')]
                d=-R.from_quat(np.vstack(arr)[:,1:5]).as_matrix()[:,1,:]@basis(h['phi'])
            diff=height(Q,d)-height(P,d)
            res[key][group]=[len(diff),int((diff<.001).sum()),float(diff.min())]
    old,new=[height(np.vstack(list(xyz(t,88).values())),directions[:4096]) for t in [before,m]]
    res['normalMaxMm']=float(np.max(abs(old-new)))
    print(n,res,flush=True)
    return res

def measure(n,source,prior=False):
    r=V.Rig(V.path(n,source))
    times=np.unique(np.r_[np.arange(1,11.01,1/32),np.arange(12,89),np.arange(195,205.01,1/32)])
    names=[p['name'] for p in r.parts]
    def active(k):
        return k.startswith(('Guard','Rail display rod 524'))
    moved=[i for i,k in enumerate(names) if active(k)]
    req=fcl.CollisionRequest(num_max_contacts=1)
    verts,obs=bounds(r,r.skin({k:v[:1] for k,v in r.raw.items()}))
    corners=np.stack([np.where(np.indices((2,2,2)).reshape(3,-1).T,x.min(0),x.max(0)) for x in verts])
    hits=defaultdict(list)
    for ts in np.array_split(times,16):
        sk=r.skin(r.interpolate(ts))
        for t,z in zip(ts,np.stack([sk[p['bone']] for p in r.parts],1)):
            clouds=corners@z[:,:3,:3].transpose(0,2,1)+z[:,None,:3,3]
            lo=clouds.min(1);hi=clouds.max(1)
            done=set()
            for i in moved:
                for j in np.flatnonzero(((lo<=hi[i])&(hi>=lo[i])).all(1)):
                    if j==i or (j in moved and j<i):continue
                    for k in (i,j):
                        if k not in done:
                            obs[k].setTransform(fcl.Transform(z[k,:3,:3].copy(),z[k,:3,3].copy()))
                            done.add(k)
                    if fcl.collide(obs[i],obs[j],req,fcl.CollisionResult()):hits[names[i]+' / '+names[j]].append(float(t))
    result={k:[len(v),v[0],v[-1]] for k,v in hits.items()}
    print(n,len(times),len(hits),list(result.items())[:10],flush=True)
    save(OUT/(n+('-prior' if prior else '')+'-pairs.json'),dict(sha=r.sha,poses=len(times),pairs=result))
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for n in sys.argv[1:] or ['280','273','11']:
        prev=V.Rig(V.path(n,PAD/'Models'))
        m=V.Rig(V.path(n,OUT/'Sources'))
        save(OUT/(n+'-gpu.json'),gpu(n,ctx,prev,m))
        if n=='280':measure(n,PAD/'Models',True)
        measure(n,OUT/'Sources')
    ctx.release()
