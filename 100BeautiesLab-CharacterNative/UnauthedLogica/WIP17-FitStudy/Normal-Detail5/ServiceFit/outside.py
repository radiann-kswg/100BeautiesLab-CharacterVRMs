"""Compare orthographic first visible surfaces and the projected material IDs in six directions."""
from fitlib import *
from scipy.ndimage import binary_fill_holes
def compare_views(n,ctx):
    prior=V.Rig(original(n)); after=V.Rig(edited(n))
    w=1600
    target=ctx.simple_framebuffer((w,w),components=2,dtype='f4')
    program=ctx.program(vertex_shader="""#version 430
        in vec3 p;in float m;flat out float material;
        uniform mat3 view;
        void main(){
            gl_Position=vec4(view*p/420.,1.);
            material=m;
        }
    """,fragment_shader="""#version 430
        flat in float material;layout(location=0) out vec2 sampleData;
        void main(){sampleData=vec2(gl_FragCoord.z*840.,material+1.);}
    """)
    target.use();ctx.enable(moderngl.DEPTH_TEST)
    def draw(model,F):
        sk=model.skin({k:v[F-1:F] for k,v in model.raw.items()})
        blocks=[]
        for p in model.parts:
            a=base(p,sk)[:,:3]
            a[:,1]+=V.C[1]-(175 if F==1 else 385)
            blocks.append(np.c_[a,np.full(len(a),len(blocks))][p['f'].ravel()])
        buf=ctx.buffer(np.vstack(blocks).astype('f4').tobytes())
        obj=ctx.vertex_array(program,[(buf,'3f 1f','p','m')])
        result={}
        for i,j,k in [(0,1,2),(2,1,0),(0,2,1)]:
            for sign in (1,-1):
                axes=np.eye(3)[[i,j,k]];axes[2]*=sign
                program['view'].write(axes.T.astype('f4').tobytes())
                target.clear();obj.render()
                raw=np.frombuffer(target.read(components=2,dtype='f4'),np.float32).reshape(-1,2)
                result['XYZ'[k]+('+' if sign==1 else '-')]=raw
        obj.release();buf.release()
        return result
    rec={}
    for frame in [1,88]:
        a=draw(prior,frame);b=draw(after,frame)
        obs={}
        for k,t in a.items():
            u=b[k];mask=t[:,1]>0;other=u[:,1]>0
            visible=mask&other
            mat=np.array([-1]+[p['mat'] for p in prior.parts])
            old=t[:,1].astype(int); new=u[:,1].astype(int)
            def outline(v):return binary_fill_holes(v.reshape(w,w))
            def sources(indices):
                i,c=np.unique(indices,return_counts=True)
                return {prior.parts[j-1]['name']:int(count) for j,count in zip(i,c) if j>0}
            obs[k]=dict(covered=int(mask.sum()),silhouette=int((mask!=other).sum()),
              filledOutline=int((outline(mask)!=outline(other)).sum()),
              lost=sources(old[mask&~other]),gained=sources(new[other&~mask]),
              material=int(((mat[old]!=mat[new])&visible).sum()),
              depthOver01mm=int(((abs(t[:,0]-u[:,0])>.1)&visible).sum()))
        rec[str(frame)]=obs
    print(n,[(f,k,h['filledOutline'],h['lost'],h['gained']) for f,o in rec.items() for k,h in o.items() if h['silhouette']])
    save(FIT/(n+'-views.json'),dict(sha=after.sha,prior=prior.sha,pixelMm=840/w,size=w,views=rec))
    target.release();program.release()
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for n in sys.argv[1:] or UNITS:compare_views(n,ctx)
    ctx.release()
