"""Check whether formerly contacting surfaces separate, especially ties and petal hinges."""
from source import *
from inspect16 import intervals
import ctypes
def evaluate(root,n,certificate):
    a=original(n);b=Model(n,root);r=read(certificate)
    assert digest(a.path)==r['reference'] and digest(b.path)==r['sha']
    changed=set(r['changed'])
    prior=intervals(scan(n),'contacts',4)
    pairs=[p for p,v in prior.items()if len(v)>=810 and changed.intersection(p)]
    z={}
    cache={}
    for first in range(4,821,88):
        f=np.arange(first,min(first+88,821))/4
        chk=Check(b,f);chk.cache=cache
        for p in pairs:
            i,j=[chk.idx[k] for k in p]
            x,y=chk.obj(i),chk.obj(j)
            for k,t in enumerate(f):
                if int(4*t) not in prior[p]:continue
                for obj,s in ((x,i),(y,j)):
                    m=chk.T[k,chk.j[s]]
                    obj.setTransform(fcl.Transform(m[:3,:3],m[:3,3]))
                if not fcl.collide(x,y,chk.request,fcl.CollisionResult()):
                    d=fcl.distance(x,y,fcl.DistanceRequest(),fcl.DistanceResult())
                    z.setdefault(p,[]).append((float(t),float(d)))
    rows=[dict(parts=p,formerly=len(prior[p]),lost=len(v),maxMm=max(q for t,q in v),at=max(v,key=lambda s:s[1])[0],first=v[0][0],last=v[-1][0])for p,v in z.items()]
    rows.sort(key=lambda x:-x['maxMm'])
    dest=folder/'Links';dest.mkdir(exist_ok=True)
    q=dict(id=n,sha=r['sha'],reference=r['reference'],step=.25,examined=len(pairs),separated=rows)
    print(n,len(pairs),len(rows),rows[:3])
    save(dest/(n+'-'+r['sha'][:12]+'.json'),q)
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    evaluate(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
