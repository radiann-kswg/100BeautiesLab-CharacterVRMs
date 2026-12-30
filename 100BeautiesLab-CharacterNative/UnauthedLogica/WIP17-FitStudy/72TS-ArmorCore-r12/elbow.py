"""Select permanent pivot faces on the plate and a non-rolling hard point."""
from choose import *
import argparse
def options(m,name,i,seed):
    rng=np.random.default_rng(80+i+seed*301)
    pid=m.index[name]
    own=np.arange(*m.offset[pid:pid+2])
    # Include side faces for panel ends and rear facets. No mounting on the dial.
    xyz=m.world(0,own)-C
    radii=norm(m.local[own]+m.p[0,pid]-C)
    own=own[(radii.min(1)<173.71)&(m.area[own]>.12)]
    good=(m.area>1.3)
    for j,n in enumerate(m.names):
        if n.startswith(("Armor__","Landing")) or (n.startswith("Wheel") and any(q in n for q in ["tyre","__sole","tread","drive"])) or (n.startswith("Original") and "cap" in n and m.k=="4052") or "Plaque" in n:
            good[m.offset[j]:m.offset[j+1]]=False
        if name=="Armor__Crown" and not n.startswith("Head__"):
            good[m.offset[j]:m.offset[j+1]]=False
    body=np.where(good)[0]
    if "Scissor" in name and name[-1] in "03":
        other=m.index[name[:-1]+("1" if name[-1]=="0" else "2")]
        body=np.arange(*m.offset[other:other+2])
        bnorm=norm(m.local[body]+m.p[0,other]-C)
        body=body[(bnorm.min(1)<173.72)&(bnorm.max(1)>174.1)]
        own=own[norm(m.local[own]+m.p[0,pid]-C).max(1)>174.1]
    elif "Instep" in name:
        root="X"+name[-3]+"__"
        body=body[np.array([m.names[j].startswith((root,"Keel")) for j in m.parts[body]])]
    elif name=="Armor__Crown":
        body=body[np.array([any(x in m.names[j] for x in ("head","handle","belt")) for j in m.parts[body]])]
        own=own[m.world(0,own)[:,1]>-18.]
    for f,d in [(102,136),(0,198)]:
        gap=cKDTree(m.world(f,own)).query(m.world(f,body),workers=1)[0]
        body=body[gap<d]
    n=32000
    x=rng.choice(own,n)
    y=rng.choice(body,n,p=m.area[body]**.42/np.sum(m.area[body]**.42))
    pairs=np.unique(np.stack((x,y),axis=1),axis=0)
    if "Scissor" in name and name[-1] in "03":
        pa=m.world(102,pairs[:,0])
        pb=m.world(102,pairs[:,1])
        na=m.normal(102,pairs[:,0])
        nb=m.normal(102,pairs[:,1])
        keep=(norm(pa-pb)>16)&(norm(pa-pb)<73)&((na*nb).sum(1)>.82)&(norm(m.world(0,pairs[:,0])-m.world(0,pairs[:,1]))<90)
        pairs=pairs[keep]
    score=0.
    for f in (0,102,48,76):
        delta=m.world(f,pairs[:,1])-m.world(f,pairs[:,0])
        l=norm(delta)
        t=unit(delta)
        proj=np.sum(m.normal(f,pairs[:,0])*t,axis=1)
        back=-np.sum(m.normal(f,pairs[:,1])*t,axis=1)
        score+=np.maximum(.42-proj,0)+np.maximum(.42-back,0)+.002*l+.02*np.maximum(29.-l,0)
    ix=np.argsort(score+rng.random(len(pairs))*5.)
    return pairs[ix[:3600]]

def main(folder):
    k=sys.argv[1]
    m=Model(k)
    seed=int(sys.argv[2])
    out=D/"work"/(k+"-routes.json")
    rows=json.loads(out.read_bytes()) if out.exists() else direct(m)
    if k=="4052":
        from link import wheel_free
        def retain(row):
            p=np.array(row["points"])[92:]
            return all(wheel_free(p[:,j],p[:,j+1],row["radius"]).all() for j in range(p.shape[1]-1))
        rows=[row for row in rows if retain(row)]
    root=folder/"routes.json"
    root.write_text(json.dumps(rows),"utf8")
    done={r["plate"] for r in rows}
    todo={name:options(m,name,i,seed) for i,name in enumerate(m.names0)
          if name not in done and (len(sys.argv)==3 or name[7:] in sys.argv[3:])}
    print("direct/known",len(done),"remaining",len(todo),flush=True)
    m.prepare(folder)
    np.savez(folder/"task.npz",origin=m.center,part=m.parts,n=m.n,names=m.names,seed=seed,**todo)
    try:
        host.blender(D/"bend_gpu.py",folder)
    finally:
        out.parent.mkdir(exist_ok=True)
        ready=json.loads(root.read_bytes())
        if len(ready)>=len(rows):
            out.write_text(json.dumps(ready),"utf8")
        print(len(ready),[n for n in m.names0 if n not in {q["plate"] for q in ready}],flush=True)
if __name__=="__main__":execute(main)
