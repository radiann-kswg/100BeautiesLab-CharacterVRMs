"""Plan rigid support elbows on the existing 24 Hz clock. Executed by Blender on the shared GPU."""
import sys, json
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"72TS-ArmorCore-r12"))
import numpy as np
from rays import Test
from link import norm, unit, dot, against, wheel_free
work=Path(sys.argv[sys.argv.index("--")+1])
test=Test(work)
retry=(work/"retry").exists()
rows=json.loads((work/("revised.json" if retry else "mounts.json")).read_bytes())
rng=np.random.default_rng(7274)
wheel=len(rows)==37
ref=here.parent/"Dock-References-r12"/"replay"/"angles.json"
seeds=json.loads(ref.read_bytes())["4052" if wheel else "4030"]

def clear(a,b,r,t):
    task=np.empty((len(t),2,4),"f")
    task[:,0,:3]=a
    task[:,1,:3]=b
    task[:,0,3]=r
    task[:,1,3]=t
    return test(task)==0

def axes(a,e,b):
    s=unit(a-e)
    q=unit(b-e)
    return np.stack((s,q,unit(np.cross(s,q))),axis=-2)

def change(x,y):
    # Cylinder axes and the common hinge normal, measured as chord lengths.
    z=np.clip((x*y).sum(-1),-1.,1.)
    d=np.maximum(0.,2.-2.*z[...,:2])
    tilt=2.-2.*np.abs(z[...,2])
    return np.max(d,axis=-1),tilt

def solve(row,index):
    p=np.array(row["points"])
    if p.shape[1]!=3:return
    a,e,b=p.transpose(1,0,2)
    start=e.copy()
    dirs=axes(a,e,b)
    axis,tilt=change(dirs[:-1],dirs[1:])
    if (max(axis)<.023 and max(tilt)<.06) or np.any(norm(dirs[:,2])<.99):return
    # Do not move the closed or standing poses, or move a joint during a real hold.
    if retry and max(axis)<.057 and max(tilt)<.28:return
    hot=np.where((axis>.015)|(tilt>.04))[0]
    active=np.where((abs(np.arange(103)[:,None]-hot).min(1)<=6))[0]
    active=active[(active>0)&(active<102)]
    freeze=np.where((norm(np.diff(a,axis=0))+norm(np.diff(b,axis=0)))<.0001)[0]
    frozen=set(freeze)|set(freeze+1)
    active=np.array([j for j in active if j not in frozen],int)
    if not len(active):return
    limits=[(norm(z-start).min(),norm(z-start).max()) for z in (a,b)]
    other=[v for i,v in enumerate(rows) if i!=index]
    rad=row["radius"]
    def valid(t,m):
        u,v=a[t]-m,b[t]-m
        ok=(dot(unit(u),unit(v))<.705)&(norm(np.cross(u,v))>1e-4)&(m[:,2]>rad+.6)
        for j,z in enumerate((u,v)):
            length=norm(z)
            ok&=(length>=limits[j][0]-1.e-7)&(length<=limits[j][1]+1.e-7)
        for z in (a,b):
            ix=np.where(ok)[0]
            if not len(ix):break
            at,tip=z[t[ix]],m[ix]
            ok[ix]&=clear(at,tip,rad,t[ix])
            ok[ix]&=clear(tip,tip+2.7*rad*unit(at-tip),-1.065*rad,t[ix])
            if wheel:
                j=np.where(ok&(t>=92))[0]
                ok[j]&=wheel_free(z[t[j]],m[j],rad)
            ix=np.where(ok)[0]
            if len(ix):ok[ix]&=against(other,t[ix],z[t[ix]],m[ix],rad)
        return ok

    for scale in (1.,.4,.16,.06):
        # Generate local displacements and direction-space interpolants about either seat.
        cand=[]
        if row["plate"] in seeds:
            entry=seeds[row["plate"]]
            alt=start.copy()
            alt[entry["start"]:entry["end"]+1]=entry["elbows"]
            cand.extend([(alt[active]*w+start[active]*(1-w)) for w in (.3,.6,1.)])
        sigma=scale*np.minimum(11.,.32*np.minimum(norm(a-e),norm(b-e)))[active]
        for w in (1,2,4):
            lo=np.maximum(active-w,0)
            hi=np.minimum(active+w,102)
            t=((active-lo)/(hi-lo))[:,None]
            for end in (a,b):
                d=e-end
                z=unit(d)
                dist=norm(d)[:,None]
                y=unit((1-t)*z[lo]+t*z[hi])
                cand.extend([end[active]+y*dist[active],end[active]+y*((1-t)*dist[lo]+t*dist[hi])])
            cand.append((1-t)*e[lo]+t*e[hi])
        cloud=e[active,None,:]+sigma[:,None,None]*rng.normal(size=(len(active),92,3))
        choices=np.concatenate((np.stack(cand,axis=1),cloud),axis=1)
        for _ in range(3):
            for (low,high),seat in zip(limits,(a,b)):
                d=choices-seat[active,None,:]
                choices=seat[active,None,:]+unit(d)*np.clip(norm(d),low+.0005,high-.0005)[...,None]
        t=np.repeat(active,choices.shape[1])
        cand=choices.reshape(-1,3)
        ok=valid(t,cand)
        # Shortest path on the layered graph of accepted candidates. The edge cost
        # penalises speed peaks superlinearly and regularises elbow translation.
        layers=[e[j:j+1] for j in range(103)]
        for j in active:
            layers[j]=np.vstack((e[j],cand[ok&(t==j)]))
        prev=axes(a[0],layers[0],b[0])
        cost=np.zeros(1)
        back=[]
        for j in range(1,103):
            now=axes(a[j],layers[j],b[j])
            d,h=change(prev[:,None,:,:],now[None,:,:,:])
            penalty=(d/.045)**3+.8*d/.045+.08*(h/.08)**2
            if retry:
                # Orient the bearing continuously with the reference at both ends,
                # including any sign change when the links pass through straight.
                signs=np.sign(prev[:,2]@dirs[j-1,2])[:,None]*np.sign(now[:,2]@dirs[j,2])[None,:]
                signs*=np.sign(dirs[j-1,2]@dirs[j,2])
                penalty+=1.e8*((prev[:,2]@now[:,2].T)*signs<=0)
                penalty+=1.e6*((d>max(axis)+1.e-8)|(h>max(max(tilt),.08)+1.e-8))
            delta=layers[j][None,:,:]-layers[j-1][:,None,:]
            penalty+=.12*dot(delta,delta)/81.
            penalty+=.025*dot(layers[j]-start[j],layers[j]-start[j])/16.
            scores=cost[:,None]+penalty
            cost=scores.min(0)
            back.append(scores.argmin(0))
            prev=now
        proposal=e.copy()
        ix=0
        for j in range(102,0,-1):
            proposal[j]=layers[j][ix]
            ix=back[j-1][ix]
        trial=axes(a,proposal,b)
        da,dh=change(trial[:-1],trial[1:])
        if max(da)<=max(axis)*1.00001 and max(dh)<=max(max(tilt),.08)*1.00001:
            e[:]=proposal
    # An oriented fork must meet the original socket on the final frame.
    def transported(y):
        flip=np.cumprod(np.where(dot(y[1:],y[:-1])<0,-1.,1.))
        return flip[-1]
    result=axes(a,e,b)
    if transported(result[:,2])!=transported(dirs[:,2]):return
    if not np.array_equal(e,start):
        print(row["plate"],"peak",round(max(axis)**.5,4),round(max(change(result[:-1],result[1:])[0])**.5,4),flush=True)
        row["points"]=p.tolist()

for i,row in enumerate(rows):solve(row,i)
(work/("refined.json" if retry else "revised.json")).write_text(json.dumps(rows),"utf8")
