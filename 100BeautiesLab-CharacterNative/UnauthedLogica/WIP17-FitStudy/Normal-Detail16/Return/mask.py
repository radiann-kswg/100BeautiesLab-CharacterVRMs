"""RTX mask XOR of the two exports, in a common, unclipped orthographic camera."""
# The same camera convention as Normal-Detail5/Control5/mask.py.
from scan16 import *
import moderngl,ctypes
def compare(ctx,src,dst,frame):
    objects=[]
    prog=ctx.program(vertex_shader="""#version 430
    in vec3 pos;uniform vec3 r,u;void main(){gl_Position=vec4(dot(pos,r),dot(pos,u),0,1);}""",
    fragment_shader="""#version 430
    out float col; void main(){col=1;}""")
    delta=ctx.compute_shader("""#version 430
    layout(local_size_x=16,local_size_y=16)in;
    layout(binding=0)uniform sampler2D a;
    layout(binding=1)uniform sampler2D b;
    layout(std430,binding=0)buffer Counts{uint gain;uint loss;};
    void main(){ivec2 xy=ivec2(gl_GlobalInvocationID.xy);
    float d=texelFetch(b,xy,0).r-texelFetch(a,xy,0).r;
    if(d>0.)atomicAdd(gain,1u);if(d<0.)atomicAdd(loss,1u);}""")
    x=ctx.buffer(reserve=8);x.bind_to_storage_buffer(0)
    objects.extend([x,delta,prog]);draws=[]
    for m in [src,dst]:
        P=m.points(frame)
        P[:,1]-=380 if frame in (88,118) else 174.7
        assert np.linalg.norm(P,axis=1).max()<511
        offsets=np.cumsum([0]+[len(v) for _,v,t in m.geom.values()])
        T=np.vstack([t+off for off,(_,v,t) in zip(offsets,m.geom.values())])
        tex=ctx.texture((2048,2048),1,dtype='f1')
        buf=ctx.framebuffer(color_attachments=[tex]);vb=ctx.buffer(P.astype('f4'));ib=ctx.buffer(T.astype('u4'))
        vao=ctx.vertex_array(prog,[(vb,'3f','pos')],ib)
        objects.extend([vao,ib,vb,buf,tex]);draws.append((buf,vao,tex))
    out=[]
    for h,p in [(a,e) for a in range(0,360,18) for e in [-30,0,30]]+[(0,90)]:
        y,z=np.deg2rad([h,p])
        prog['r'].value=tuple(np.array([np.cos(y),0,-np.sin(y)])/512)
        prog['u'].value=tuple(np.array([-np.sin(z)*np.sin(y),np.cos(z),-np.sin(z)*np.cos(y)])/512)
        for i,(f,v,t) in enumerate(draws):
            f.use();f.clear();v.render();t.use(i)
        x.clear();ctx.memory_barrier();delta.run(128,128,1);ctx.memory_barrier()
        plus,minus=map(int,np.frombuffer(x.read(),'<u4'))
        if h==0 and p==0:
            a,b=[np.frombuffer(f.read(components=1),'u1') for f,_,_ in draws]
            assert a.any() and b.any() and int((a<b).sum())==plus and int((a>b).sum())==minus
        out.append([h,p,plus,minus])
    status=ctx.error
    assert status=='GL_NO_ERROR',status
    standby.use()
    for obj in objects:obj.release()
    return out
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    dest=folder/'GPU';dest.mkdir(exist_ok=True)
    ctx=moderngl.create_standalone_context(require=430)
    standby=ctx.framebuffer(color_attachments=[ctx.texture((16,16),1,dtype='f1')]);standby.use()
    for n in sys.argv[1:] or IDS:
        a=original(n);b=Model(n,current(n))
        results=dict(device=ctx.info['GL_RENDERER'],sha=digest(b.path),source=digest(a.path))
        assert n[0].isalpha() or current(n)!=source(n)
        for f in (88,1):
            z=compare(ctx,a,b,f)
            print(n,f,len(z),sum(q[2]+q[3] for q in z),flush=True)
            assert len(z)==61 and not any(q[2]+q[3] for q in z)
            results[str(f)]=z
        save(dest/(n+'.json'),results)
    ctx.release()
