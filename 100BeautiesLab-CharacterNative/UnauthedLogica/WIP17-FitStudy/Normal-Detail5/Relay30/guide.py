from relay import *
def sweep():
    r=V.Rig(V.path('30',B/'Models'))
    ts=np.arange(1,14.01,.25)
    sk=r.skin(r.interpolate(ts))
    vs,obs=bounds(r,sk)
    req=fcl.CollisionRequest(num_max_contacts=1)
    corners=np.stack([np.where(np.indices((2,2,2)).reshape(3,-1).T,x.min(0),x.max(0)) for x in vs])
    dis=np.arange(-8,0.1,.5)
    rows=[]
    for k,t in enumerate(ts):
        z=np.stack([sk[p['bone']][k] for p in r.parts])
        cloud=corners@z[:,:3,:3].transpose(0,2,1)+z[:,None,:3,3];lo=cloud.min(1);hi=cloud.max(1)
        for i in [175,177,214,216]:
            d=z[i,:3,:3]@sk[r.parts[i]['bone']][0,2,:3]
            for j in np.flatnonzero(((lo<=hi[i]+8)&(hi>=lo[i]-8)).all(1)):
                if j in [175,177,214,216]:continue
                obs[j].setTransform(fcl.Transform(z[j,:3,:3].copy(),z[j,:3,3].copy()))
                hits=[]
                for amt in dis:
                    obs[i].setTransform(fcl.Transform(z[i,:3,:3].copy(),z[i,:3,3]+amt*d))
                    if fcl.collide(obs[i],obs[j],req,fcl.CollisionResult()):hits.append(float(amt))
                if hits:rows.append([float(t),int(i),int(j),hits])
    save(D/'guide.json',dict(sha=r.sha,rows=rows))
    for amt in dis:
        cut=[q for q in rows if 0 in q[3] and amt not in q[3] and q[2] in (335,336)]
        new=[q for q in rows if 0 not in q[3] and amt in q[3]]
        print(amt,len(cut),sorted(set(q[0] for q in cut))[:8],len(new),sorted(set(q[2] for q in new)))
if __name__=='__main__':sweep()
