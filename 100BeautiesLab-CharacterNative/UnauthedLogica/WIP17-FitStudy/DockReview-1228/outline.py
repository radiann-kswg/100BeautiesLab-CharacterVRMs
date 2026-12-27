"""Independent orthographic contour check. Separate cavities from outer silhouette changes."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.ndimage import binary_fill_holes
here=Path(__file__).resolve().parent
root=here.parent/'Normal-Detail5'
sys.path.insert(0,str(root/'Contact5'))
import supports as s
ctx=s.moderngl.create_standalone_context(require=430)
target=ctx.simple_framebuffer((1800,1800),components=1,dtype='f1')
shader=ctx.program(vertex_shader="""#version 430
in vec3 p;
uniform mat3 view;
void main(){gl_Position=vec4(view*p/450.,1.);}""",
fragment_shader="""#version 430
out float ink;
void main(){ink=1.;}""")
target.use()
def meshes(folder,n):
    m=s.V.Rig(s.V.path(n,folder/'Models'))
    out={}
    for f in [1,88]:
        sk=m.skin({k:v[f-1:f] for k,v in m.raw.items()})
        t=[(p['v']@sk[p['bone']][0,:3,:3].T*1000+sk[p['bone']][0,:3,3])[p['f'].ravel()] for p in m.parts]
        x=np.vstack(t);x[:,1]-=175 if f==1 else 385
        buf=ctx.buffer(x.astype('f4').tobytes())
        out[f]=buf,ctx.vertex_array(shader,[(buf,'3f','p')])
    return m.sha,out
def mask(vao):
    target.clear();vao.render()
    m=np.frombuffer(target.read(components=1,alignment=1),np.uint8).reshape(1800,1800)>0
    assert m.any() and not (m[[0,-1]].any() or m[:,[0,-1]].any())
    return m
def check(n):
    old,A=meshes(root/'ServiceDrive',n)
    new,B=meshes(Path(sys.argv[1]),n)
    views={}
    for f in A:
        row={}
        for pitch,yaw in [(0,0),(0,45),(0,90),(0,135),(90,0),(18,35),(18,-35),(18,145),(18,-145)]:
            mat=s.R.from_euler('yx',[yaw,pitch],degrees=True).as_matrix()
            shader['view'].write(mat.T.astype('f4').tobytes())
            a,b=mask(A[f][1]),mask(B[f][1])
            raw=int((a^b).sum())
            ext=int((binary_fill_holes(a)^binary_fill_holes(b)).sum()) if raw else 0
            row[str((pitch,yaw))]=[raw,ext]
            if ext:
                outside=binary_fill_holes(a)^binary_fill_holes(b)
                y,x=np.nonzero(outside)
                print(n,pitch,yaw,'loss/add',int((outside&a).sum()),int((outside&b).sum()),'u',(x.min()-900)/2,(x.max()-899)/2,'v',(y.min()-900)/2,(y.max()-899)/2)
        print(n,f,np.sum(list(row.values()),axis=0),flush=True)
        views[f]=row
    for pair in [*A.values(),*B.values()]:
        for obj in reversed(pair):obj.release()
    return dict(prior=old,trial=new,views=views)
out=dict(device=ctx.info['GL_RENDERER'],mmPerPixel=.5,fields=['mask','outer'],units={n:check(n) for n in ['11','27','30','280']})
(here/'outline.json').write_text(json.dumps(out,indent=1)+'\n')
target.release();shader.release();ctx.release()
