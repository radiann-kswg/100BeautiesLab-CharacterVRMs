"""Sample the floor of the rigid 755IU meshes directly on the GPU in glTF millimetres."""
from scan16 import *
import ctypes, moderngl
shader="""#version 430
layout(local_size_x=128) in;
layout(std430,binding=0) readonly buffer A { vec4 points[]; };
layout(std430,binding=1) readonly buffer B { vec4 yrow[]; };
layout(std430,binding=2) writeonly buffer C { vec2 result[]; };
uniform uint nj;
shared float height[128];
shared uint indexV[128];
void main(){
 uint t=gl_WorkGroupID.y, group=gl_WorkGroupID.x, k=gl_LocalInvocationID.x;
 float lo=1e9;uint idx=0u;
 for (uint i=group*128u+k;i<uint(points.length());i+=gl_NumWorkGroups.x*128u) {
  vec4 v=points[i];vec4 row=yrow[t*nj+uint(v.w)];
  float h=dot(v.xyz,row.xyz)+row.w;
  if(h<lo){lo=h;idx=i;}
 }
 height[k]=lo;indexV[k]=idx;barrier();
 for(uint n=64u;n>0u;n>>=1u) {
  if(k<n && height[k+n]<height[k]){
   height[k]=height[k+n];indexV[k]=indexV[k+n];
  }
  barrier();
 }
 if(k==0u) result[t*gl_NumWorkGroups.x+group]=vec2(height[0],float(indexV[0]));
}
"""
def assess(ctx,prog,m):
    frames=np.arange(16,205*16+1)/16
    v=np.vstack([np.column_stack((p,np.full(len(p),j))) for j,p,_ in m.geom.values()])
    assert len(v)<2**24
    ranges=np.cumsum([len(p) for j,p,_ in m.geom.values()])
    names=list(m.geom)
    cloud=ctx.buffer(v.astype('f4'));cloud.bind_to_storage_buffer(0)
    prog['nj']=len(m.j)
    low=[];pieces=[]
    groups=128
    for i in range(0,len(frames),128):
        times=frames[i:i+128]
        T=m.fk(times)
        buf=ctx.buffer(np.ascontiguousarray(T[:,:,1,:],dtype='f4'));buf.bind_to_storage_buffer(1)
        dest=ctx.buffer(reserve=len(times)*groups*8);dest.bind_to_storage_buffer(2)
        prog.run(groups,len(times),1);ctx.memory_barrier()
        tails=np.frombuffer(dest.read(),dtype='f4').reshape(len(times),groups,2)
        y,idx=tails[np.arange(len(times)),tails[:,:,0].argmin(1)].T
        low.extend(y.tolist())
        pieces.extend([names[k]for k in np.searchsorted(ranges,idx.astype(int),side='right')])
        buf.release();dest.release()
    cloud.release()
    lo=np.array(low)
    t=int(lo.argmin());u=int(lo.argmax())
    sample=np.unique([*np.linspace(0,len(lo)-1,13,dtype=int),t,u])
    proof={str(frames[i]):float(m.points(frames[i])[:,1].min()) for i in sample}
    err=max(abs(lo[i]-proof[str(frames[i])])for i in sample)
    assert err<.0002
    summary=dict(id=m.n,sha=digest(m.path),device=ctx.info['GL_RENDERER'],samples=len(lo),step=1/16,
        belowMinus1um=int((lo<-.001).sum()),worstCPU=proof[str(frames[t])],spotError=float(err),
        low=[lo[t],frames[t],pieces[t]],high=[lo[u],frames[u],pieces[u]],doubleChecks=proof)
    out=folder/'Floor755';out.mkdir(exist_ok=True)
    save(out/(m.n+'-'+summary['sha'][:12]+'.json'),summary)
    print(m.n,summary['sha'][:12],summary['belowMinus1um'],round(lo[t],6),round(lo[u],4),pieces[u],flush=True)
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    ctx=moderngl.create_standalone_context(require=430)
    prog=ctx.compute_shader(shader)
    if len(sys.argv)>1:
        for n in sys.argv[2:]:assess(ctx,prog,Model(n,Path(sys.argv[1])))
    else:
        for n in ['LR3','ID1','LD1','LE2','LR1']:assess(ctx,prog,original(n))
    ctx.release()
