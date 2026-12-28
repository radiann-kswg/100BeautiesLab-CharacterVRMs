"""Independent GPU comparison: 4-connected background, including any opening to the outer edge."""
from seat import *
from form import LIDS
from views import compare
# A single uint carries the two outside flags (bits 0,1) and two open-pixel
# flags (bits 2,3). Each sweep owns an entire scan line, with a barrier
# between horizontal and vertical dispatches.
COMMON="""#version 430
layout(local_size_x=64) in;
layout(std430,binding=0) readonly buffer MaskA {uint a[];};
layout(std430,binding=1) readonly buffer MaskB {uint b[];};
layout(std430,binding=2) buffer Flood {uint data[];};
layout(std430,binding=3) buffer Counts {uint raw;uint changed;uint outer;};
uniform uint n;
"""
START=COMMON+"""
void main(){
 uint i=gl_GlobalInvocationID.x;
 if(i>=n*n/4u)return;
 uint x=a[i], y=b[i];
 if(x!=y)atomicAdd(raw,bitCount(x^y));
 for(uint j=0u;j<4u;j++){
   uint flags=(1u-((x>>(8u*j))&1u))|(2u-(((y>>(8u*j))&1u)<<1u));
   data[4u*i+j]=flags<<2u;
 }
}"""
SWEEP=COMMON+"""
uniform bool vertical;
void main(){
 uint k=gl_GlobalInvocationID.x;
 if(k>=n)return;
 uint base=vertical?k:k*n,stepSize=vertical?n:1u;
 uint flags=3u,anyChange=0u;
 for (uint i=0;i<n;i++){
   uint j=base+i*stepSize, old=data[j];
   flags=(flags|(old&3u))&(old>>2u);
   anyChange|=flags & ~old;
   data[j]=old|flags;
 }
 flags=3u;
 for (uint i=n;i>0;i--){
   uint j=base+(i-1u)*stepSize, old=data[j];
   flags=(flags|(old&3u))&(old>>2u);
   anyChange|=flags & ~old;
   data[j]=old|flags;
 }
 if(anyChange!=0u)atomicOr(changed,1u);
}"""
COUNT=COMMON+"""
void main(){
 uint j=gl_GlobalInvocationID.x;
 if(j>=n*n)return;
 uint v=data[j]&3u;
 if(v==1u||v==2u)atomicAdd(outer,1u);
}"""
def algorithm(ctx,n):
    shaders=[ctx.compute_shader(src) for src in [START,SWEEP,COUNT]]
    for p in shaders:p['n'].value=n
    start,sweep,count=shaders
    buffers=[ctx.buffer(reserve=v) for v in [n*n,n*n,4*n*n,12]]
    for j,b in enumerate(buffers):b.bind_to_storage_buffer(j)
    def read():return np.frombuffer(buffers[3].read(),dtype='u4')
    def stats(a,b):
        for buf,mask in zip(buffers,[a,b]):buf.write(mask.tobytes())
        buffers[3].write(bytes(12))
        start.run(n*n//256);ctx.memory_barrier()
        raw=int(read()[0])
        if raw==0:return 0,0
        for iteration in range(64):
            buffers[3].write(bytes(4),offset=4)
            for direction in (False,True):
                sweep['vertical'].value=direction
                sweep.run(n//64);ctx.memory_barrier()
            if not read()[1]:break
        else:raise RuntimeError('unfinished exterior propagation')
        count.run(n*n//64);ctx.memory_barrier()
        return raw,int(read()[2])
    def close():
        for obj in shaders+buffers:obj.release()
    return stats,close

def verify():
    # Repeat the same cameras from the archived trial, replacing both the
    # difference and connected-component calculations with compute kernels.
    obj=compare(unit(),{'final':(unit(OUT),LIDS)},[1,88],WORK/'flood.json',checker=algorithm)
    assert obj==read(OUT/'angles.json')
    log(OUT/'outer-gpu.json',dict(sha=obj['variants']['final']['sha'],device=obj['device'],equal=True,poses=[1,88],
                   views_per_pose=61,method='OpenGL 4.3 SSBO four-neighbour exterior and mask symmetric differences'))
if __name__=='__main__':
    ctx=gpu()
    stats,close=algorithm(ctx,64)
    a=np.zeros((64,64),dtype=bool);a[8:56,8:56]=True
    b=a.copy();b[12:52,12:52]=False
    assert stats(a,b)==(1600,0)
    b[8:12,23]=False
    assert stats(a,b)==(1604,1604)
    close();ctx.release()
    verify()
