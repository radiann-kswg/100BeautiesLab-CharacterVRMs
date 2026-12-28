from build30 import *
ROOT=Path(__file__).resolve().parent
from collections import defaultdict
def inspect(r):
 names=[p['name'] for p in r.parts]
 grid=np.r_[np.arange(1,25.001,1/32),np.arange(25.25,181,.25),np.arange(181,205.001,1/32)]
 sk=r.skin(r.interpolate(grid))
 verts,obs=bounds(r,sk); corners=np.stack([np.where(np.indices((2,2,2)).reshape(3,-1).T,x.min(0),x.max(0)) for x in verts])
 req=fcl.CollisionRequest(num_max_contacts=1)
 hits=defaultdict(list)
 for t,z in zip(grid,np.stack([sk[p['bone']] for p in r.parts],1)):
  cloud=corners@z[:,:3,:3].transpose(0,2,1)+z[:,None,:3,3];lo=cloud.min(1);hi=cloud.max(1)
  for i in (119,121,370,371,372,373):
   obs[i].setTransform(fcl.Transform(z[i,:3,:3].copy(),z[i,:3,3].copy()))
   for j in np.flatnonzero(((lo<=hi[i])&(hi>=lo[i])).all(1)):
    if i==j:continue
    obs[j].setTransform(fcl.Transform(z[j,:3,:3].copy(),z[j,:3,3].copy()))
    if fcl.collide(obs[i],obs[j],req,fcl.CollisionResult()):hits[i,j].append(t)
 results={}
 for (i,j),ts in hits.items():
  seat={370:279,371:333,372:335,373:336}
  k=r.parts[i]['bone']
  home=r.interpolate(np.array(ts))[k,'translation']
  moving=([f for f,v in zip(ts,home) if np.linalg.norm(v)>1e-9] if seat.get(i)==j else ts)
  results[names[i]+' / '+names[j]]=dict(contacts=len(ts),outsideSeat=moving[:32],count=len(moving))
  print(i,names[j],len(ts),len(moving),moving[:2],flush=True)
 save(ROOT/'probe.json',dict(sha=r.sha,poses=len(grid),results=results))
if __name__=='__main__': inspect(V.Rig(V.path('30',ROOT/'Models')))
