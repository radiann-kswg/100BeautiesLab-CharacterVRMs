"""Count intersections on moving rigid assemblies. Never treat a shared bearing as clearance."""
from rig import *
PRE=np.arange(1,89)
import fcl

class Probe:
    def __init__(self,a):
        self.a=a
        self.j=np.array([p['bone'] for p in a.parts])
        self.nn=[p['name'] for p in a.parts]
        self.bvh={}
        lo=np.array([p['v'].min(0)*1000 for p in a.parts])
        hi=np.array([p['v'].max(0)*1000 for p in a.parts])
        self.mid=(lo+hi)/2
        self.half=(hi-lo)/2
    def b(self,i):
        if i not in self.bvh:
            p=self.a.parts[i]
            m=fcl.BVHModel()
            m.beginModel(len(p['f']),len(p['v']))
            m.addSubModel(p['v']*1000,p['f'].astype(np.int32))
            m.endModel()
            self.bvh[i]=m
        return self.bvh[i]
    def scan(self,sk,bones):
        sel=np.isin(self.j,bones)
        ii=np.flatnonzero(sel)
        v=np.stack([sk[j] for j in sorted(sk)],axis=1)
        poses=v[:,np.searchsorted(sorted(sk),self.j)]
        centers=(poses[:,:,:3,:3]@self.mid[None,:,:,None])[...,0]+poses[:,:,:3,3]
        radii=(abs(poses[:,:,:3,:3])@self.half[None,:,:,None])[...,0]
        hits=[]
        req=fcl.CollisionRequest()
        for k,m in enumerate(poses):
            obs={}
            def shape(i):
                if i not in obs:obs[i]=fcl.CollisionObject(self.b(i),fcl.Transform(m[i,:3,:3],m[i,:3,3]))
                return obs[i]
            curr=set()
            for i in ii:
                mask=(self.j!=self.j[i]) & ((~sel)|(np.arange(len(sel))>i))
                c=abs(centers[k]-centers[k,i])<=radii[k]+radii[k,i]+1e-5
                for z in np.flatnonzero(mask & c.all(1)):
                    if fcl.collide(shape(i),shape(z),req,fcl.CollisionResult()):
                        curr.add(self.nn[i]+' | '+self.nn[z])
            hits.append(curr)
        return hits

def focus(a,n):
    names={'11':['Cheek L','Cheek R'],'273':['Cheek L','Cheek R'],
           '27':['Cheek L','Cheek R'],'280':['Cheek L','Cheek R'],
           '30':['Strut 2','Strut 3','Wheel stem']+[f'Guide{k:03}' for k in range(88,94)]}
    return [a.ids[x] for x in names[n]]

def record(n,deploy):
    p=path(n,HERE/'Models')
    a=Rig(path(n,deploy if n=='280' else SOURCE));b=Rig(p)
    lut=json.loads(next(p.parent.glob('*origin.json')).read_bytes())['sourceFrame']
    start,end={'11':(1,31),'273':(1,31),'30':(21,52),'27':(1,31),'280':(1,31)}[n]
    t=np.arange(start,end+.0001,1/32)
    f=np.interp(t,lut,PRE)
    def run(m,u):
        reader=Probe(m)
        sel=focus(m,n)
        hits=reader.scan(m.skin(m.interpolate(u)),sel)
        return {k:[i for i,x in enumerate(hits) if k in x] for k in sorted(set.union(*hits))}
    old=run(a,t);new=run(b,f)
    def line(i):return [float(t[min(i)]),float(t[max(i)]),len(i)]
    diffs={k:dict(before=line(old[k]) if k in old else [],after=line(new[k]) if k in new else []) for k in sorted(set(old)|set(new))}
    print(n,len(old),len(new),'added',set(new)-set(old),'removed',set(old)-set(new),flush=True)
    out=dict(source=a.sha,trial=b.sha,first=start,last=end,steps=len(t),bones=[a.nodes[j]['name'] for j in focus(a,n)],same_timebase=True,pairs=diffs)
    (HERE/f'intersections-{n}.json').write_text(json.dumps(out,indent=1)+'\n')

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--deploy',type=Path,default=HERE.parent/'Deploy-35/Models')
    ap.add_argument('units',nargs='*')
    args=ap.parse_args()
    for n in args.units or IDS:record(n,args.deploy)
