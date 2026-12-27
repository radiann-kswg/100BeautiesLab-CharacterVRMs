"""Screen all distinct joint pairs, retaining actual mesh names and frame intervals."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(os.environ.get("NORMAL16",Path(__file__).resolve().parent.parent))/"Mechanics"))
from revise import *
here=Path(__file__).resolve().parent
out=here/'Models'
def whole(n,step):
    start=time.time()
    m=Model(n,out);F=1+np.arange(204*step+1)/step
    hits=defaultdict(list);cache={}
    # Work in small time blocks to reject distant assemblies over the entire block.
    for i in range(0,len(F),54):
        w=Check(m,F[i:i+54]);w.cache=cache
        l=w.lo.min(0);h=w.hi.max(0)
        mask=np.triu(w.j[:,None]!=w.j[None,:],1)
        for axis in range(3):
            mask&=(l[:,axis,None]<h[None,:,axis])&(h[:,axis,None]>l[None,:,axis])
        left,right=np.nonzero(mask)
        box=np.ones((len(w.F),len(left)),dtype=bool)
        for axis in range(3):
            box&=(w.lo[:,left,axis]<w.hi[:,right,axis])&(w.hi[:,left,axis]>w.lo[:,right,axis])
        for t,f in enumerate(w.F):
            touched=set()
            for p in np.flatnonzero(box[t]):
                a,b=left[p],right[p]
                for k in (a,b):
                    if k in touched:continue
                    A=w.T[t,w.j[k]]
                    w.obj(k).setTransform(fcl.Transform(A[:3,:3],A[:3,3]))
                    touched.add(k)
                if fcl.collide(cache[a],cache[b],w.request,fcl.CollisionResult()):
                    hits[w.keys[a],w.keys[b]].append(float(f))
        if i==0:print(n,'block',round(time.time()-start,2),len(hits),flush=True)
    path=here/'Survey';path.mkdir(exist_ok=True)
    a=read(out/n/'audit.json');assert digest(m.path)==a['sha']
    save(path/(n+'.json'),dict(id=n,sha=a['sha'],frames=len(F),step=1/step,meshes=len(m.geom),
        checked=int(np.count_nonzero(np.triu(w.j[:,None]!=w.j[None,:],1))),
        hits=len(hits),always=sum(len(v)==len(F) for v in hits.values()),
        transient=sum(not set(v).intersection({1,88,118,205}) for v in hits.values()),
        contacts=[[u,v,ranges(h,step)]for (u,v),h in hits.items()]))
    print(n,len(hits),round(time.time()-start,1),flush=True)
if __name__=='__main__':whole(sys.argv[1],int(sys.argv[2]))
