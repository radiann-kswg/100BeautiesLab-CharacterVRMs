"""First-hit sample counts indexed by the global r12 triangle number."""
from source12 import *

def run(work):
    for k in SOURCE:
        folder=work/k
        folder.mkdir()
        model=verify.File(R12/k/"ball.glb")
        assert model.sha==SOURCE[k]
        out=[]
        start=1
        for n in model.nodes[1:]:
            r,t=verify.rigid(n)
            for m,x,f,uv in geometry(model,n):
                y=np.empty((len(f),3,4),"f")
                y[:,:,:3]=(x@r.T+t*1000-C)[f]
                y[:,:,3]=np.arange(start,start+len(f))[:,None]
                start+=len(f)
                out.append(y)
        np.save(folder/"selection.npy",np.vstack(out).reshape(-1,4))
    host.blender(D/"compare.py",work)
    for k in SOURCE:
        counts=np.load(work/k/"hits.npy")[1:]
        buf=io.BytesIO()
        np.savez_compressed(buf,hits=counts.astype("<i4"))
        save(D/(k+"-visibility.npz"),buf.getvalue())
        print(k,len(counts),int((counts>0).sum()),flush=True)

if __name__=="__main__":execute(run)
