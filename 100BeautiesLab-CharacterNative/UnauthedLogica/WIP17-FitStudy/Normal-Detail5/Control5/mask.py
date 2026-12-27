"""RTX mask XOR of the two exports, in a common, unclipped orthographic camera."""
from rigid import *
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
        s=m.skin({k:v[frame-1:frame] for k,v in m.raw.items()})
        P=np.vstack([p['v']@s[p['bone']][0,:3,:3].T*1000+s[p['bone']][0,:3,3] for p in m.parts])
        P[:,1]-=380 if frame==88 else 174.7
        assert np.linalg.norm(P,axis=1).max()<511
        T=np.vstack([p['f']+off for off,p in zip(np.cumsum([0]+[len(p['v']) for p in m.parts]),m.parts)])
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
    ctx=moderngl.create_standalone_context(require=430)
    standby=ctx.simple_framebuffer((1,1));standby.use()
    for n in sys.argv[1:] or IDS:
        a,b=Rig(path(n,prev)),Rig(path(n,OUT/'Models'))
        results=dict(device=ctx.info['GL_RENDERER'],sha=b.sha,source=a.sha)
        for f in (88,1):
            z=compare(ctx,a,b,f)
            print(n,f,sum(q[2]+q[3] for q in z),max(q[2]+q[3] for q in z),flush=True)
            results[str(f)]=z
        dump(OUT/'Masks'/(n+'.json'),results)
    ctx.release()
