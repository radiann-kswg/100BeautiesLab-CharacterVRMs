"""Batch narrow-phase triangle screening with a Morton-ordered BVH on the GPU.
All returned candidates require CPU FCL verification at higher sample density.
"""
import moderngl, numpy as np, time
from pathlib import Path

def spread(x):
    v=x.astype(np.uint32)
    for n,mask in [(16,0x030000ff),(8,0x0300f00f),(4,0x030c30c3),(2,0x09249249)]:
        v=(v|(v<<n))&mask
    return v

def pack(vertices,faces):
    tri=vertices[faces]
    centers=tri.mean(1)
    c=(centers-centers.min(0))*1023/np.maximum(1.e-7,np.ptp(centers,axis=0))
    x,y,z=spread(c).T
    t=tri[np.argsort(x|(y<<1)|(z<<2))]
    depth=int((len(t)-1)//4).bit_length()
    n=1<<depth
    boxes=np.zeros((2*n,2,4),dtype='f4')
    padded=np.full((n*4,2,3),np.inf)
    padded[:len(t),0]=t.min(1);padded[:len(t),1]=-t.max(1)
    boxes[n:,:,:3]=padded.reshape(n,4,2,3).min(1)
    m=n
    while m>1:
        boxes[m//2:m]=boxes[m:2*m].reshape(-1,2,2,4).min(1)
        m//=2
    boxes[:,1]*=-1
    out=np.zeros((len(t),3,4),dtype='f4')
    out[:,:,:3]=t
    return out,boxes

_context=None
def current_context():
    global _context
    if _context is None:_context=moderngl.create_standalone_context(require=430)
    return _context
class Narrow:
    def __init__(self,w):
        self.w=w
        self.ctx=ctx=current_context()
        self.shader=ctx.compute_shader(Path(__file__).with_name('overlap.comp').read_text(encoding='utf8'))
        self.calls=self.jobs=self.time=self.download=0
        triangles=[];bounds=[];meta=[]
        ti=bi=0
        for _,vertices,faces in w.m.geom.values():
            t,b=pack(vertices,faces)
            meta.append((ti,len(t),bi,len(b)//2))
            ti+=len(t);bi+=len(b)
            triangles.append(t);bounds.append(b)
        self.buffers=[ctx.buffer(np.concatenate(triangles)),ctx.buffer(np.concatenate(bounds)),ctx.buffer(np.asarray(meta,'u4'))]
        for i,v in enumerate(self.buffers):v.bind_to_storage_buffer(i)
        self.size=np.array(meta)[:,1]
        self.device=ctx.info['GL_RENDERER']
    def release(self):
        for t in self.buffers:t.release()
        self.shader.release()
    def test(self,T,ii,uu,left,right,offsets,compact=True):
        """offsets[candidate,frame,xyz], return contact counts per pair."""
        clock=time.perf_counter()
        nt,nj=left.shape[:2]
        nc=len(offsets)
        # Only keep possible overlaps for the entire search region. The GPU
        # applies the per-trajectory box test and traverses the triangle hierarchy.
        lower,upper=offsets.min(0),offsets.max(0)
        t,p=np.nonzero(((left+lower[:,None,:]<0)&(right+upper[:,None,:]>0)).all(2))
        if not len(t):return np.zeros((nc,nj),dtype=int)
        small=self.size[ii[p]]<=self.size[uu[p]]
        i,u=np.where(small,ii[p],uu[p]),np.where(small,uu[p],ii[p])
        X=T[t,self.w.j[i]]
        Y=T[t,self.w.j[u]]
        inv=Y[:,:3,:3].transpose(0,2,1)
        v=np.zeros((len(t),8,4),'f4')
        v[:,0,:3]=left[t,p];v[:,1,:3]=right[t,p]
        v[:,0,3]=i;v[:,1,3]=u;v[:,2,3]=t
        v[:,2:5,:3]=inv@X[:,:3,:3]
        v[:,5:,:3]=inv*np.where(small,1,-1)[:,None,None]
        v[:,5:,3]=(inv@(X[:,:3,3:4]-Y[:,:3,3:4]))[:,:,0]
        deltas=np.zeros((nc,nt,4),'f4');deltas[:,:,:3]=offsets
        # The GPU can accumulate frames directly by compact pair ID. Keep per-frame
        # output available to validate the reduction against the original code.
        if compact:
            ids,mapped=np.unique(p,return_inverse=True)
            width=len(ids)
            assert width<2**24
            v[:,3,3]=mapped
        else:width=len(t)
        ctx=self.ctx
        data=[ctx.buffer(v),ctx.buffer(deltas),ctx.buffer(reserve=4*nc*width)]
        for k,b in enumerate(data):b.bind_to_storage_buffer(k+3)
        prog=self.shader
        prog['compact']=int(compact)
        if compact:data[2].clear()
        prog['total']=width;prog['steps']=nt
        # Bound individual dispatches and flush batches on display devices.
        for a in range(0,nc,16):
            prog['firstCandidate']=a
            for j in range(0,len(t),512):
                prog['firstJob']=j
                prog.run(min(512,len(t)-j),min(16,nc-a),1);self.calls+=1
            ctx.memory_barrier()
        raw=np.frombuffer(data[2].read(),dtype='u4').reshape(nc,-1)
        for b in data:b.release()
        self.download+=raw.nbytes
        assert ctx.error=='GL_NO_ERROR' and raw.max()<=(nt if compact else 1)
        if compact:
            result=np.zeros((nc,nj),dtype=int)
            result[:,ids]=raw
        else:
            result=np.stack([np.bincount(p,weights=row,minlength=nj) for row in raw]).astype(int)
        self.time+=time.perf_counter()-clock; self.jobs+=len(t)*nc
        return result
