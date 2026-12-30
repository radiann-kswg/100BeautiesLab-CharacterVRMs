"""GPU broad phase for frames x mesh x mesh. One byte per candidate. CUDA Driver API."""
from ctypes import (WinDLL,c_uint64 as U64,c_int as I,c_void_p as P,byref,cast)
import numpy as np
# Each row of input is a conservative [min.xyz, max.xyz] in millimetres, float64.
KERNEL=b"""
.version 7.0
.target sm_80
.address_size 64
.visible .entry pairs(.param .u64 boxes, .param .u64 output, .param .u32 n, .param .u32 total) {
.reg .u32 %r<14>;
.reg .u64 %p<8>;
.reg .pred %t;
.reg .f64 %a<6>,%b<6>;
ld.param.u64 %p0,[boxes];
ld.param.u64 %p1,[output];
ld.param.u32 %r0,[n];
ld.param.u32 %r1,[total];
mov.u32 %r2,%ctaid.x;
mov.u32 %r3,%ntid.x;
mov.u32 %r4,%tid.x;
mad.lo.u32 %r5,%r2,%r3,%r4;
setp.ge.u32 %t,%r5,%r1;
@%t ret;
div.u32 %r6,%r5,%r0;
rem.u32 %r7,%r5,%r0;
rem.u32 %r8,%r6,%r0;
mov.u32 %r10,0;
setp.ge.u32 %t,%r8,%r7;
@%t bra done;
sub.u32 %r9,%r6,%r8;
add.u32 %r9,%r9,%r7;
mul.wide.u32 %p2,%r6,48;
mul.wide.u32 %p3,%r9,48;
add.u64 %p4,%p0,%p2;
add.u64 %p5,%p0,%p3;
"""+b''.join(f"""
ld.global.f64 %a{i},[%p4+{8*i}];
ld.global.f64 %b{i},[%p5+{8*i}];
ld.global.f64 %a{i+3},[%p4+{8*i+24}];
ld.global.f64 %b{i+3},[%p5+{8*i+24}];
setp.gt.f64 %t,%a{i},%b{i+3};
@%t bra done;
setp.gt.f64 %t,%b{i},%a{i+3};
@%t bra done;
""".encode() for i in range(3))+b"""
mov.u32 %r10,1;
done:
cvt.u64.u32 %p6,%r5;
add.u64 %p7,%p1,%p6;
st.global.u8 [%p7],%r10;
ret;
}
"""
def broad(boxes):
    cu=WinDLL('nvcuda.dll')
    def call(name,*args):
        err=getattr(cu,'cu'+name)(*args)
        if err:raise RuntimeError((name,err))
    a=np.ascontiguousarray(boxes,dtype='d')
    frames,n,stride=a.shape
    assert stride==6 and np.isfinite(a).all() and (a[:,:,:3]<=a[:,:,3:]).all()
    b=np.empty((frames,n,n),'u1')
    ctx=P();mod=P();fn=P();inp=U64();out=U64()
    call('Init',0)
    call('DevicePrimaryCtxRetain',byref(ctx),0)
    call('CtxPushCurrent_v2',ctx)
    try:
        call('ModuleLoadData',byref(mod),KERNEL)
        call('ModuleGetFunction',byref(fn),mod,b'pairs')
        call('MemAlloc_v2',byref(inp),U64(a.nbytes))
        call('MemAlloc_v2',byref(out),U64(b.nbytes))
        call('MemcpyHtoD_v2',inp,P(a.ctypes.data),U64(a.nbytes))
        args=[inp,out,I(n),I(b.size)]
        params=(P*4)(*(cast(byref(v),P) for v in args))
        call('LaunchKernel',fn,(b.size+255)//256,1,1,256,1,1,0,None,params,None)
        call('MemcpyDtoH_v2',P(b.ctypes.data),out,U64(b.nbytes))
    finally:
        for mem in (inp,out):
            if mem.value:call('MemFree_v2',mem)
        if mod.value:call('ModuleUnload',mod)
        call('CtxPopCurrent_v2',byref(ctx))
        call('DevicePrimaryCtxRelease_v2',0)
    for k in (0,frames//2,frames-1):
        overlap=(a[k,:,None,:3]<=a[k,None,:,3:]).all(2)
        assert np.array_equal(b[k],np.triu(overlap&overlap.T,1))
    print('CUDA boxes',b.shape,int(b.sum()),flush=True)
    return b
