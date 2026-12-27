"""Search a short forward slide for the 280 display as one assembly. Surface pairs, no proxies."""
from check import *
def run():
    m=V.Rig(V.path('280',OUT/'Sources'))
    f=np.arange(1.,25.01,.125)
    sk=m.skin(m.interpolate(f))
    def under(j):
        return j==96 or (j in m.parent and under(m.parent[j]))
    group=[i for i,p in enumerate(m.parts) if under(p['bone'])]
    print('moving group',len(group))
    rest=[i for i in range(len(m.parts)) if i not in group]
    xyz,objects=bounds(m,sk)
    names=[p['name'] for p in m.parts]
    corners=np.stack([np.where(np.indices((2,2,2)).reshape(3,-1).T,x.min(0),x.max(0)) for x in xyz])
    mat=np.stack([sk[p['bone']] for p in m.parts],1)
    request=fcl.CollisionRequest(num_max_contacts=1)
    for step in (0,70):
        hits=defaultdict(list)
        for frame,x in zip(f,mat):
            z=x.copy()
            u=np.arange(7,22)
            weight=np.interp(frame,u,ease((u-7)/4)*ease((21-u)/6))
            z[group,:3,3]+=Z*(step-70)*weight
            cloud=corners@z[:,:3,:3].transpose(0,2,1)+z[:,None,:3,3]
            low=cloud.min(1);high=cloud.max(1)
            done=set()
            for a in group:
                valid=((low<high[a])&(low[a]<high)).all(1)
                valid[group]=False
                for b in np.flatnonzero(valid):
                    for k in (a,b):
                        if k not in done:
                            objects[k].setTransform(fcl.Transform(z[k,:3,:3].copy(),z[k,:3,3].copy()))
                            done.add(k)
                    if fcl.collide(objects[a],objects[b],request,fcl.CollisionResult()):
                        hits[names[a]+' / '+names[b]].append(float(frame))
        if not step:base=hits
        print(step,len(hits),sum(map(len,hits.values())),len(set(hits)-set(base)),[k for k in hits if k not in base][:6],flush=True)
        save(OUT/('window'+str(step)+'.json'),hits)
if __name__=='__main__':run()
