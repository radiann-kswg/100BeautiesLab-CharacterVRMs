from rig import *

def candidates(model,key,seed):
    rng=np.random.default_rng(seed)
    m=model
    pid=m.index[key]
    own=np.arange(*m.offset[pid:pid+2])
    delta=norm(m.world(0,own)-C)
    # Include turned rims, particularly for the double-layer scissor cover.
    own=own[(delta<174.02)&(m.area[own]>.2)]
    good=(m.area>1.0)
    for i,n in enumerate(m.names):
        if n.startswith("Armor__") or n.startswith("Landing") or (n.startswith("Wheel") and any(q in n for q in ["tyre","__sole","tread","drive"])) or (n.startswith("Original") and "cap" in n and m.k=="4052") or "Plaque" in n:
            good[m.offset[i]:m.offset[i+1]]=False
    body=np.where(good)[0]
    # Reject triangles far away in either end pose.
    for f,d in [(102,176),(0,183)]:
        gap=cKDTree(m.world(f,own)).query(m.world(f,body),workers=1)[0]
        body=body[gap<d]
    if not len(body) or not len(own):return np.empty((0,2),int)
    n=49000
    x=rng.choice(own,n)
    y=rng.choice(body,n,p=m.area[body]**.36/np.sum(m.area[body]**.36))
    for f,lim in [(102,167),(0,180),(45,325),(73,293),(24,322),(60,319),(88,248)]:
        a=m.world(f,x)
        b=m.world(f,y)
        d=norm(b-a)
        u=(b-a)/np.maximum(d[:,None],.00001)
        keep=(d>=17)&(d<=lim)&(np.sum(m.normal(f,x)*u,axis=1)>.335)&(np.sum(m.normal(f,y)*u,axis=1)<-.335)
        x,y=x[keep],y[keep]
        if not len(x):break
    ii=np.unique(np.stack((x,y),axis=1),axis=0)
    rng.shuffle(ii)
    return ii[:1800]

def main(folder):
    k=sys.argv[1]
    m=Model(k)
    m.prepare(folder)
    pairs=[]
    for i,name in enumerate(m.names0):
        p=candidates(m,name,i+111)
        pairs.append(p)
    print("raw",list(map(len,pairs)),flush=True)
    pair=np.vstack(pairs)
    print("total",len(pair),flush=True)
    np.savez(folder/"test.npz",pair=pair,origin=m.center,part=m.parts,n=m.n)
    host.blender(D/"search_gpu.py",folder)
    data=np.load(folder/"best.npz")
    count=np.bincount(m.parts[pair[data["idx"],0]],minlength=len(m.names))
    print("HIT",[(name,int(count[m.index[name]])) for name in m.names0],flush=True)
    dst=D/"work"
    dst.mkdir(exist_ok=True)
    np.savez(dst/(k+"-direct.npz"),pair=pair[data["idx"]],rad=data["rad"])

if __name__=="__main__":execute(main)
