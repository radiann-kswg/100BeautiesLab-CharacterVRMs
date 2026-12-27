"""Compare named moving rigid components to every other mesh by BVH triangle tests."""
from rigid import *
import fcl
from collections import defaultdict

class Check:
    def __init__(self,m,F):
        self.m=m;self.F=np.array(F);self.T=T=m.fk(self.F)
        self.keys=list(m.geom);self.idx={k:i for i,k in enumerate(self.keys)}
        self.j=j=np.array([a[0] for a in m.geom.values()])
        lo=np.array([v.min(0) for _,v,_ in m.geom.values()])
        hi=np.array([v.max(0) for _,v,_ in m.geom.values()])
        r=T[:,j,:3,:3]
        cen=np.einsum('fkij,kj->fki',r,(lo+hi)/2)+T[:,j,:3,3].transpose(1,0,2)
        rad=np.einsum('fkij,kj->fki',np.abs(r),(hi-lo)/2)
        self.lo=cen-rad;self.hi=cen+rad;self.cache={}
        self.request=fcl.CollisionRequest(num_max_contacts=1,enable_contact=False)
    def obj(self,i):
        if i not in self.cache:
            j,v,t=self.m.geom[self.keys[i]]
            b=fcl.BVHModel();b.beginModel(len(t),len(v));b.addSubModel(v,t);b.endModel()
            self.cache[i]=fcl.CollisionObject(b)
        return self.cache[i]
    def query(self,keys,shift=None,skiprigid=True,only=None,stop=None):
        hot=set(self.idx[k] for k in keys)
        off=np.zeros_like(self.lo)
        if shift:
            for k,v in shift.items():off[:,self.idx[k]]=v
        lo=self.lo+off;hi=self.hi+off
        lmin=lo.min(0);hmax=hi.max(0)
        hits=defaultdict(list)
        for i in sorted(hot):
            x=self.keys[i]
            search=np.flatnonzero(((lmin<hmax[i])&(hmax>lmin[i])).all(1))
            select=[u for u in search if (u not in hot or i<u) and (self.j[u]!=self.j[i] or not skiprigid) and (only is None or self.keys[u] in only)]
            if not select:continue
            sel=np.array(select)
            ok=np.all((hi[:,sel]>lo[:,i,None])&(lo[:,sel]<hi[:,i,None]),axis=2)
            a=self.obj(i);last=-1
            for t,u in zip(*np.nonzero(ok)):
                o=sel[u];b=self.obj(o)
                if t!=last:
                    M=self.T[t,self.j[i]]
                    a.setTransform(fcl.Transform(M[:3,:3],M[:3,3]+off[t,i]));last=t
                M=self.T[t,self.j[o]]
                b.setTransform(fcl.Transform(M[:3,:3],M[:3,3]+off[t,o]))
                if fcl.collide(a,b,self.request,fcl.CollisionResult()):
                    k=(x,self.keys[o])
                    if stop is not None and k not in stop:return None
                    hits[k].append(float(self.F[t]))
        return hits

def sweep(m,keys,F,step=140,only=None):
    hits=defaultdict(list);cache={}
    for i in range(0,len(F),step):
        h=Check(m,F[i:i+step]);h.cache=cache
        q=h.query(keys,only=only)
        for k,z in q.items():hits[k].extend(z)
    return hits
def ramp(a,b,f):
    u=np.clip((f-a)/(b-a),0,1)
    return u**3*(10+u*(-15+6*u))
def counts(h):
    return (len(h),sum(map(len,h.values())))

