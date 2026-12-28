"""Sweep between nearby samples in the receiver's reference frame.
A sampled convex envelope, not a continuous-time dynamics proof.
"""
from build30 import *
ROOT=Path(__file__).resolve().parent
def obj(v,f):
    model=fcl.BVHModel()
    model.beginModel(len(f),len(v))
    model.addSubModel(np.ascontiguousarray(v,dtype='f8'),np.ascontiguousarray(f,dtype='i4'))
    model.endModel()
    return fcl.CollisionObject(model)
def run():
    r=V.Rig(V.path('30',ROOT/'Models'))
    req=fcl.DistanceRequest()
    N={p['name']:p for p in r.parts}
    sk=r.skin(r.interpolate(np.arange(1,205.01,1/8)))
    info={}
    for side in ['L','R']:
        for level in ['400','490']:
            key='Rail door rod '+side+' '+level
            p=N[key];q=N['V2_'+side+' window' if level=='400' else 'V2_rail top '+('B' if side=='L' else 'A')]
            rest=base(q,sk)[:,:3]; block=obj(rest,q['f'])
            Q=sk[q['bone']]
            T=Q[0]@np.linalg.inv(Q)@sk[p['bone']]
            cloud=p['v']*1000@T[:,:3,:3].transpose(0,2,1)+T[:,None,:3,3]-V.C
            closest=[1e6,0];tests=0;first=[]
            for f in range(204):
                series=cloud[8*f:8*f+9]
                x=series.reshape(-1,3)
                if np.any(x.min(0)>rest.max(0)+2) or np.any(rest.min(0)>x.max(0)+2):continue
                hull=ConvexHull(x)
                dist=fcl.distance(obj(x,hull.simplices),block,req,fcl.DistanceResult())
                tests+=1
                if dist<closest[0]:closest=[float(dist),f+1]
                if dist<=0:first.append(f+1)
            info[key]=dict(minimumMm=closest[0],fromFrame=closest[1],testedIntervals=tests,possible=first)
    print(info)
    save(ROOT/'sweeps.json',dict(sha=r.sha,intervalsPerPair=204,substeps=8,results=info))
if __name__=='__main__':run()
