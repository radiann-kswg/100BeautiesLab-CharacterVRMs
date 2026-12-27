from guards import *
from edge_geometry import risk
from control import OUT,BASE,RUN
from check import bounds,fcl
from guard_hulls import sample,moderngl, basis
from stats5 import read as csvrows
import re

def xyz(m,f):
    s=m.skin({k:v[f-1:f] for k,v in m.raw.items()})
    return {p['name']:base(p,s)[:,:3] for p in m.parts}

def measure(n,source,prior=False,times=None,directory=OUT):
    r=V.Rig(V.path(n,source))
    if times is None:
        times=np.unique(np.r_[np.arange(1,6.01,1/32),np.arange(6,200.01,.25),np.arange(200,205.01,1/32)])
    names=[p['name'] for p in r.parts]
    def active(k):
        return k.startswith('Edge') or (k=='V2_visor' if n=='273' else risk(n,k) and (n!='30' or k.startswith('Rail door rod')))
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
    print(n,len(times),len(hits),flush=True)
    save(directory/(n+('-prior' if prior else '')+'-pairs.json'),dict(sha=r.sha,poses=len(times),pairs=result))
    # Compare the original subassemblies. A split face is not a new mechanism.
    grouped=defaultdict(set)
    for key,frames in hits.items():
        a,b=key.split(' / ')
        def family(name):
            if not active(name):return name
            if n=='273':return 'visor'
            if name.startswith('Edge'):return name.split()[0][-4:]
            return name.split()[-2]+name[-3:]
        a,b=family(a),family(b)
        if a!=b:grouped[' / '.join(sorted((a,b)))].update(frames)
    return grouped
if __name__=='__main__':
    for n in sys.argv[1:]:
        before=measure(n,BASE/'Models',True)
        after=measure(n,OUT/'Sources')
        out={k:[len(before[k]),len(after[k]),len(after[k]-before[k])] for k in sorted(before.keys()|after.keys())}
        save(OUT/(n+'-compare.json'),out)
        print(n,len(before),len(after),[(k,v) for k,v in out.items() if v[2]][:5],flush=True)
