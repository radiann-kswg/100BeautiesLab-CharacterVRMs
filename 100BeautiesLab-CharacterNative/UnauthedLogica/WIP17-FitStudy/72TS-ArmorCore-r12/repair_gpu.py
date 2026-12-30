"""Resolve knee clearance with an untapered envelope around the real axle."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from rays import Test
from link import *
root=Path(sys.argv[sys.argv.index("--")+1])
test=Test(root)
src=root/"routes.json"
rows=json.loads(src.read_bytes())
rng=np.random.default_rng(1104)

def clear(a,b,r,f):
    rays=np.empty((len(a),2,4),"f")
    rays[:,0,:3]=a
    rays[:,1,:3]=b
    rays[:,0,3]=r
    rays[:,1,3]=f
    return test(rays)==0

def valid(a,b,e,f,r):
    x=norm(a-e)
    y=norm(b-e)
    ok=(x>6*r+6.)&(y>6*r+6.)&(dot(a-e,b-e)<.705*x*y)&(e[:,2]>r+.6)
    ok&=(f!=0)|(norm(e-[0,0,174.7])<173-r)
    for tip in (a,b):
        idx=np.where(ok)[0]
        if not len(idx):break
        u=unit(tip[idx]-e[idx])
        ok[idx]&=clear(tip[idx],e[idx],r,f[idx])&clear(e[idx],e[idx]+2.7*r*u,-1.065*r,f[idx])
    return ok

for i,row in enumerate(rows):
    if len(row["points"][0])!=3:continue
    p=np.array(row["points"])
    r=row["radius"]
    a,e,b=p[:,0],p[:,1],p[:,2]
    f=np.arange(103)
    old=valid(a,b,e,f,r)
    changed=0
    for t in np.where(~old & (f<=4))[0]:
        if row["plate"] not in ("Armor__Instep0_2","Armor__Instep2_2","Armor__Scissor0_0"):continue
        size=2800
        mid=e[t]+rng.normal(size=(size,3))*rng.uniform(.45,7.,(size,1))
        time=np.full(size,t)
        good=valid(a[time],b[time],mid,time,r)
        ids=np.where(good)[0]
        if not len(ids):continue
        keep=[v for m,v in enumerate(rows) if m!=i]
        for x in (a,b):
            ids=ids[against(keep,time[ids],x[time[ids]],mid[ids],r)]
        if not len(ids):continue
        target=(e[t-1]+e[min(t+1,102)])*.5 if t else e[t+1]
        cost=.6*norm(mid[ids]-e[t])**2+norm(mid[ids]-target)**2
        e[t]=mid[ids[cost.argmin()]]
        changed+=1
    if changed:print("joint",row["plate"],changed,flush=True)
    row["points"]=p.tolist()
src.write_text(json.dumps(rows),"utf8")
