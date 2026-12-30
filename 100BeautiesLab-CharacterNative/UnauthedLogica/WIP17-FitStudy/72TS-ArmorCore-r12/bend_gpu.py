"""Search articulated links. Keep the two anchor faces fixed throughout."""
from pathlib import Path
import sys,json,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from rays import Test
from link import *
root=Path(sys.argv[sys.argv.index("--")+1])
test=Test(root)
with np.load(root/"task.npz") as d:
    origin,part,n,names,seed=[d[s] for s in ("origin","part","n","names","seed")]
    todo={k:d[k] for k in d.files if k.startswith("Armor__")}
obj=np.load(root/"bvh.npz")["obj"]
file=root/"routes.json"
rows=json.loads(file.read_bytes())
rng=np.random.default_rng(115+int(seed))
def axes(pair,f):
    tr=obj[f[:,None],part[pair],2:,:].astype(float)
    xy=(tr[:,:,:,:3]@origin[pair,...,None])[...,0]+tr[:,:,:,3]
    vec=(tr[:,:,:,:3]@n[pair,...,None])[...,0]
    return xy[:,0],xy[:,1],vec[:,0],vec[:,1]
def check(p,q,f,r):
    ray=np.empty((len(p),2,4),"f")
    ray[:,0,:3]=p
    ray[:,1,:3]=q
    ray[:,0,3]=r
    ray[:,1,3]=f
    return test(ray)==0
def sample(pair,f,t,r):
    a,b,na,nb=axes(pair,f)
    ln=norm(a-b)
    d=unit(b-a)
    aa=na-d*dot(d,na)[:,None]
    bb=nb-d*dot(d,nb)[:,None]
    e=unit(aa+bb)
    v=np.cross(d,e)
    alpha=rng.uniform(-.12,1.12,t)
    phi=rng.uniform(-np.pi,np.pi,t)
    phi[::3]*=.15
    amp=rng.uniform(.03,1.,t)
    alpha[:5]=[.5,.5,.33,.67,.5]
    amp[:5]=[0.,.48,.5,.52,.9]
    phi[:5]=0
    if "Scissor" in name:
        phi[5:]=rng.uniform(-1.13,1.13,t-5)
        alpha[5:]=rng.uniform(.22,.78,t-5)
        amp[5:]=rng.uniform(.14,.63,t-5)
    rise=(32.+.4*ln)[:,None]*amp
    coord=a[:,None]+(b-a)[:,None,:]*alpha[None,:,None]
    elbow=coord+rise[:,:,None]*(e[:,None,:]*np.cos(phi)[None,:,None]+v[:,None,:]*np.sin(phi)[None,:,None])
    da,db=elbow-a[:,None],elbow-b[:,None]
    la,lb=norm(da),norm(db)
    good=(la>=13)&(lb>=13)&(la<230)&(lb<230)&(dot(da,na[:,None])>.341*la)&(dot(db,nb[:,None])>.341*lb)
    good&=(dot(da,db)<.72*la*lb)&(elbow[:,:,2]>r+.5)
    good&=((f[:,None]!=0)|(norm(elbow-[0,0,174.7])<173-r))
    ix,j=np.where(good)
    if len(ix):
        good[ix,j]=check(a[ix],elbow[ix,j],f[ix],r)
        ix,j=np.where(good)
    if len(ix):
        good[ix,j]=check(b[ix],elbow[ix,j],f[ix],r)
        ix,j=np.where(good)
    if len(ix):
        good[ix,j]=against(rows,f[ix],a[ix],elbow[ix,j],r)&against(rows,f[ix],b[ix],elbow[ix,j],r)
    if "Fender" in name or "Contact" in name:
        ix,j=np.where(good&(f[:,None]>=92))
        if len(ix):
            good[ix,j]=wheel_free(a[ix],elbow[ix,j],r)&wheel_free(b[ix],elbow[ix,j],r)
    return good,elbow,la,lb
def select(pair,r):
    for frames,ntrial,keep in [([0],70,510),([102],85,175),([45,77,92],95,70),([5,15,28,57,67,83,88,95],130,18)]:
        if not len(pair):break
        keys=np.tile(np.array(frames),len(pair))
        p=np.repeat(pair,len(frames),axis=0)
        yes=sample(p,keys,ntrial,r)[0]
        counts=yes.sum(1).reshape(len(pair),-1)
        ok=counts.min(1)>0
        rank=np.argsort(-(np.log(1.+counts[ok]).mean(1)+rng.random(ok.sum())*.5))
        pair=pair[ok][rank[:keep]]
        if name in ("Armor__Scissor0_0","Armor__Crown"):print("filter",frames[0],len(pair),flush=True)
    return pair
def path(pair,r):
    f=np.arange(103)
    p=np.tile(pair,(len(f),1))
    a,b,_,_=axes(p,f)
    good,e,x,y=sample(p,f,246,r)
    miss=np.where(~good.any(1))[0]
    if len(miss):
        return None
    best=1e18
    score=None
    for l1,l2 in [(24,24),(18,24),(24,18),(18,18),(30,30),(13,13)]:
        valid=good&(x>=l1)&(y>=l2)
        if not valid.any(1).all():continue
        cost=np.where(valid[0],.05*(x[0]+y[0]),1.e12)
        back=[]
        for i in range(1,len(f)):
            at=np.where(valid[i])[0]
            prev=np.where(cost<1.e10)[0]
            if len(prev)==0:break
            dist=norm(e[i,at,None]-e[i-1,prev])
            lim=max(norm(a[i]-a[i-1]),norm(b[i]-b[i-1]))+29.
            mat=cost[prev]+.025*dist**2+1.e8*(dist>lim)
            ix=mat.argmin(1)
            cost=np.full(len(valid[i]),1.e12)
            cost[at]=mat[np.arange(len(at)),ix]+.002*(x[i,at]+y[i,at])
            tab=np.zeros(len(cost),int)
            tab[at]=prev[ix]
            back.append(tab)
        if len(back)!=102 or cost.min()>=1.e8:continue
        j=cost.argmin()
        seq=[j]
        for link in back[::-1]:
            j=link[j]
            seq.append(j)
        mid=e[f,seq[::-1]]
        if norm(mid[1]-mid[0])>25:continue
        stages=count(norm(a-mid),r)+count(norm(b-mid),r)
        c=cost.min()+12*stages
        if c<best:
            score=(c,np.stack((a,mid,b),axis=1))
            best=c
    return score

if "Armor__Scissor0_2" in todo:
    for ids in [[131617,45176],[112143,24923],[134667,39379],[157191,53835],[179715,68291]]:
        name=str(names[part[ids[0]]])
        if name not in todo:continue
        f=np.arange(103)
        a,b,_,_=axes(np.tile(ids,(103,1)),f)
        if check(a,b,f,1.72).all() and against(rows,f,a,b,1.72).all():
            rows.append(dict(plate=name,root=str(names[part[ids[1]]]),faces=ids,
                             points=np.stack([a,b],axis=1).tolist(),radius=1.72))
            todo.pop(name)
    file.write_text(json.dumps(rows),"utf8")
start=time.time()
for name,pairs in todo.items():
    best=1.e18
    result=None
    r=[1.68,1.24,1.00,1.45][int(seed)%4]
    pool=select(pairs,r)
    for pair in pool:
        out=path(pair,r)
        if out and out[0]<best:
            best,xy=out
            result=dict(plate=name,root=str(names[part[pair[1]]]),faces=pair.tolist(),
                        points=xy.tolist(),radius=r)
            if best<350:break
    if result:
        rows.append(result)
        file.write_text(json.dumps(rows),"utf8")
    print(name,len(pool),result["root"] if result else "miss",round(time.time()-start,1),flush=True)
