"""Check candidate sections against original neighbours. Units mm. FCL surface tests."""
from pads import *
import fcl
def bounds(m,sk):
    pts=[];obs=[]
    for p in m.parts:
        x=p['v']*1000
        b=fcl.BVHModel()
        b.beginModel(len(p['f']),len(x));b.addSubModel(x,p['f'].astype('i4'));b.endModel()
        obs.append(fcl.CollisionObject(b))
        pts.append(x)
    return pts,obs

def test(n):
    m=V.Rig(V.path(n,OUT/'Sources'))
    old=V.Rig(V.path(n,SRC/'Models'))
    # The motion is reciprocal. Evaluate both ends and the first changing 6 frames densely.
    t=np.r_[np.arange(1,6,.125),np.arange(6,89),np.arange(200,205.01,.125)]
    moved=lambda p:p['name'].startswith(('Pad','280 Bus','280 Cell'))
    active=[i for i,p in enumerate(m.parts) if moved(p)]
    names=[p['name'] for p in m.parts]
    tracks=m.interpolate(t)
    sk=m.skin(tracks)
    print(n,len(active),len(t),'floor',m.floor(sk).min(),flush=True)
    verts,coll=bounds(m,sk)
    hits=defaultdict(list)
    request=fcl.CollisionRequest(num_max_contacts=1)
    # Broad phase uses the corners of each local bounding box.
    corners=np.stack([np.where(np.indices((2,2,2)).reshape(3,-1).T,x.min(0),x.max(0)) for x in verts])
    ids=[p['bone'] for p in m.parts]
    matrices=np.stack([sk[i] for i in ids],1)
    for i,f in enumerate(t):
        z=matrices[i]
        cloud=corners@z[:,:3,:3].transpose(0,2,1)+z[:,None,:3,3]
        low=cloud.min(1);high=cloud.max(1)
        done=set()
        for a in active:
            for b in np.flatnonzero(((low<high[a])&(low[a]<high)).all(1)):
                if a==b or (b in active and b<a) or ids[a]==ids[b]:continue
                for k in (a,b):
                    if k not in done:
                        coll[k].setTransform(fcl.Transform(z[k,:3,:3].copy(),z[k,:3,3].copy()))
                        done.add(k)
                if fcl.collide(coll[a],coll[b],request,fcl.CollisionResult()):
                    hits[names[a]+' / '+names[b]].append(float(f))
    print(n,len(hits),[(k,len(v)) for k,v in list(hits.items())[:6]],flush=True)
    save(OUT/(n+'-hits.json'),dict(samples=t.tolist(),intersections=hits))
if __name__=='__main__':
    for n in sys.argv[1:] or ['280','11','273']:test(n)
