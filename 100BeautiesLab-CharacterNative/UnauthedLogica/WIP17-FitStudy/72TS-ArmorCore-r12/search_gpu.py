import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from rays import Test,np
root=Path(sys.argv[sys.argv.index("--")+1])
test=Test(root)
with np.load(root/"test.npz") as d:
    pairs,origin,part,n=[d[s] for s in ("pair","origin","part","n")]
obj=np.load(root/"bvh.npz")["obj"]
def go(frames,ids,rad):
    f=np.array(frames)
    p=pairs[ids]
    tr=obj[f[:,None,None],part[p],2:,:].astype(float)
    xy=(tr[:,:,:,:,:3]@origin[p,...,None])[...,0]+tr[:,:,:,:,3]
    q=xy[:,:,1]-xy[:,:,0]
    length=np.linalg.norm(q,axis=2)
    dir=q/np.maximum(length[:,:,None],.001)
    dot=((tr[:,:,:,:,:3]@n[p,...,None])[...,0]*dir[:,:,None,:]).sum(3)
    valid=((dot[:,:,0]>.325)&(dot[:,:,1]<-.325)&(length>15)).all(0)
    ix=np.where(valid)[0]
    if len(ix):
        rays=np.empty((len(f),len(ix),2,4),"f")
        rays[:,:,:,:3]=xy[:,ix]
        rays[:,:,0,3]=rad
        rays[:,:,1,3]=f[:,None]
        hit=test(rays.reshape(-1,2,4)).reshape(len(f),-1)
        valid[ix]=~hit.any(0)
    return ids[valid]
ix=np.arange(len(pairs))
frames=[0,102,46,71,16,85,61,34]
for f in [frames[:1],frames[1:2],frames[2:],*[list(range(i,103,8)) for i in range(8)]]:
    ix=go(f,ix,1.75)
    print(len(ix),end=" ",flush=True)
radius=np.full(len(ix),1.75)
np.savez(root/"best.npz",idx=ix,rad=radius)
