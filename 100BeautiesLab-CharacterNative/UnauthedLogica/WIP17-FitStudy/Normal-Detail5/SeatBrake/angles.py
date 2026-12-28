"""Compare the actual triangulated silhouettes over 61 fixed views per pose."""
from build30 import *
from scipy.ndimage import binary_fill_holes
def inspect():
    old=V.Rig(edited('30')); new=V.Rig(V.path('30',ROOT/'Models'))
    ctx=moderngl.create_standalone_context(require=430)
    size=2048
    target=ctx.simple_framebuffer((size,size),components=1,dtype='f1')
    prog=ctx.program(vertex_shader="""#version 430
in vec3 pos;
uniform mat3 axes;
void main(){gl_Position=vec4(axes*pos/512.,1.);}""",fragment_shader="""#version 430
out float covered; void main(){covered=1.;}""")
    target.use()
    def mesh(r,f):
        sk=r.skin({k:v[f-1:f] for k,v in r.raw.items()})
        xyz=np.vstack([base(p,sk)[:,:3][p['f'].ravel()] for p in r.parts])
        xyz[:,1]+=V.C[1]-(175 if f==1 else 380)
        buf=ctx.buffer(xyz.astype('f4').tobytes())
        return buf,ctx.vertex_array(prog,[(buf,'3f','pos')])
    def view(obj):
        target.clear();obj.render()
        return np.frombuffer(target.read(components=1,alignment=1),np.uint8).reshape(size,size)>0
    record=dict(device=ctx.info['GL_RENDERER'],prior=old.sha,sha=new.sha,pixelMm=.5,poses={})
    for f in [1,88]:
        a,x=mesh(old,f);b,y=mesh(new,f);stats=[]
        for yaw,tilt in [(j,k) for j in range(0,360,18) for k in (-25,0,25)]+[(0,90)]:
            h,t=np.radians([yaw,tilt]);right=np.array([np.cos(h),0,-np.sin(h)])
            normal=np.array([np.sin(h)*np.cos(t),np.sin(t),np.cos(h)*np.cos(t)])
            mat=np.stack([right,np.cross(normal,right),normal])
            prog['axes'].write(mat.T.astype('f4').tobytes())
            p,q=view(x),view(y)
            if f==88 and yaw==0 and tilt==25:
                # Identical camera, raster and crop around the former discrepancy.
                from PIL import Image
                buf,prev=mesh(V.Rig(V.path('30',GB/'Models')),f)
                ref=binary_fill_holes(p)
                last=binary_fill_holes(view(prev))
                now=binary_fill_holes(q)
                delta=ref!=last
                assert delta.sum()==832 and not (ref!=now).any()
                j,i=np.where(delta)
                assert np.ptp(i)<size
                for name,test in [('Guide',last),('Seat',now)]:
                    a0=np.zeros((size,size,3),dtype='u1')
                    a0[:]=[236,242,246]
                    a0[test]=[26,52,69]
                    a0[ref!=test]=[240,87,35]
                    side=(i.min()+i.max())//2
                    top=(j.min()+j.max())//2
                    half=max(230,max(np.ptp(i)//2,np.ptp(j)//2)+50)
                    Image.fromarray(a0[top-half:top+half,side-half:side+half][::-1]).save(ROOT/(name+'25.png'))
                prev.release();buf.release()
            assert not any(v[0].any() or v[-1].any() or v[:,0].any() or v[:,-1].any() for v in (p,q))
            diff=int(np.sum(p!=q))
            outer=int(np.sum(binary_fill_holes(p)!=binary_fill_holes(q))) if diff else 0
            stats.append(dict(yaw=yaw,tilt=tilt,maskPx=diff,outerPx=outer))
        record['poses'][str(f)]=stats
        print(f,max(s['maskPx'] for s in stats),max(s['outerPx'] for s in stats),flush=True)
        for obj in (x,y,a,b):obj.release()
    target.release();prog.release();ctx.release()
    save(ROOT/'angles.json',record)
if __name__=='__main__':inspect()
