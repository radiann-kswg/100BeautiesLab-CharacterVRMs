"""Try narrower windows for the door rods before rechecking the selected symmetric paths."""
from source import *
from build import build
import ctypes
def test(n,lo,b,c,hi):
    m=original(n)
    overlap=protect(m);cache={}
    left='Rail door rod L 383'
    right='Rail door rod R 383'
    js=[m.geom[k][0] for k in (left,right)]
    assert all(m.nodes[m.j[j]]['name'] not in overlap for j in js)
    idx=[k for k,(j,v,tr) in m.geom.items() if j in js]
    parent=[m.j.index(m.parent[m.j[j]])for j in js]
    u=np.arange(lo,hi+1)
    fr=np.arange(lo*32,hi*32+1)/32
    w=Check(m,fr)
    before=w.query(idx)
    R=[w.T[:,p,:3,:3]@np.linalg.inv(m.ib[p])[:3,:3] for p in parent]
    direction=np.eye(3)[2 if n=='189' else 1]
    best=[]
    for a,d in [(b-2,c+2),(b-3,c+3),(lo,hi),(b-3,c+2),(b-2,c+3)]:
        scale=np.interp(fr,u,ramp(a,b,u)*(1-ramp(c,d,u)))[:,None]
        for mag in [6.5,5,3.5,2,1.25,.75]:
            p=mag*direction
            offset={k:(R[js.index(m.geom[k][0])]@p)*scale for k in idx}
            found=w.query(idx,offset,stop=before)
            if found is None or any(len(ts)>len(before[k])for k,ts in found.items()):continue
            loss=counts(before)[1]-counts(found)[1]
            if loss<100:continue
            best.append((len(before)-len(found),loss,-mag,a,d))
            print(n,best[-1],flush=True)
    if best:
        _,loss,s,a,d=max(best)
        paths=read(folder/'Paths'/(n+'.json'))
        extra=[[k,a,b,c,d,(-s*direction).tolist()]for k in [left,right]]
        if not any(v[0] in [left,right] for v in paths):
            save(folder/'Paths'/(n+'.json'),paths+extra)
            try:build(n)
            except Exception:
                save(folder/'Paths'/(n+'.json'),paths)
                build(n)
                raise
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    test("189",15,19,21,25)
    test("89",64,68,71,75)
