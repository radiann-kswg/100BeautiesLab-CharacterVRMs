"""OpenGL 4.3 on the designated GPU. Independently skin every vertex and compare floor & radius."""
from seat import *
shader="""#version 430
layout(local_size_x=128) in;
layout(std430,binding=0) readonly buffer V {vec4 vs[];};
layout(std430,binding=1) readonly buffer A {vec4 rows[];};
layout(std430,binding=2) writeonly buffer Out {vec4 p[];};
uniform vec3 centre;
uniform uint count;
void main(){
    uint i=gl_GlobalInvocationID.x;
    if(i>=count)return;
    vec4 u=vs[i];
    int t=int(u.w)*3;
    u.w=1.;
    vec3 r=vec3(dot(rows[t],u),dot(rows[t+1],u),dot(rows[t+2],u));
    p[i]=vec4(r,length(r-centre));
}"""
def run(folder):
    ctx=gpu()
    prog=ctx.compute_shader(shader)
    a,b=unit(),unit(folder)
    rec=read(folder/'30-fit.json')
    assert rec['sha']==b.r.sha
    keys=rec['changes']
    info=dict(device=ctx.info['GL_RENDERER'],prior=HASH,sha=b.r.sha,frames={})
    def skin(u,f):
        positions=[];mat=[];common=0
        for i,k in enumerate(sorted(u.p,key=lambda s:s in keys)):
            p=u.p[k]
            v=p['v']*1000.
            positions.append(np.c_[v,np.full(len(v),i)])
            mat.append(u.sk[p['bone']][np.searchsorted(T,f),:3,:])
            if k not in keys:common+=len(v)
        inp=np.concatenate(positions).astype('f4')
        buffers=[ctx.buffer(inp.tobytes()),ctx.buffer(np.asarray(mat,'f4').tobytes()),ctx.buffer(reserve=inp.nbytes)]
        for i,buf in enumerate(buffers):buf.bind_to_storage_buffer(i)
        prog['count'].value=len(inp)
        prog['centre'].value=tuple(C)
        prog.run((len(inp)+127)//128)
        ctx.memory_barrier()
        result=np.frombuffer(buffers[-1].read(),dtype=np.float32).reshape(-1,4)
        for buf in buffers:buf.release()
        return result,common
    for f in (1,88,118,205):
        v,n=skin(a,f);w,m=skin(b,f)
        assert n==m and np.array_equal(v[:n],w[:n])
        floor=[q[:,1].min() for q in [v,w]]
        assert floor[0]==floor[1]
        info['frames'][str(f)]=dict(unchanged_vertices=n,delta_mm=0.,floor_mm=floor)
        if f in (1,205):
            radius=[q[:,3].max() for q in [v,w]]
            assert max(radius)<=175 and radius[0]==radius[1]
            info['frames'][str(f)]['radius_mm']=radius
    log(folder/'gpu.json',info)
    print(info,flush=True)
    prog.release();ctx.release()
if __name__=='__main__':run(WORK/sys.argv[1])
