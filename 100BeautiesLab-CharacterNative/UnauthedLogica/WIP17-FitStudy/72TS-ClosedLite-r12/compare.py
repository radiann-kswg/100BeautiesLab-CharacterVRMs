"""GPU first-hit material/depth test; no lighting, images or CPU render."""
import sys,itertools,json
from pathlib import Path
import numpy as np
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix
root=Path(sys.argv[sys.argv.index("--")+1])
gpu.init()
gpu_name=gpu.platform.renderer_get()
assert "5060 Ti" in gpu_name
W=896
depth=gpu.types.GPUTexture((W,W),format="DEPTH_COMPONENT32F")
tex=gpu.types.GPUTexture((W,W),format="R32F")
fb=gpu.types.GPUFrameBuffer(color_slots=tex,depth_slot=depth)
interface=gpu.types.GPUStageInterfaceInfo("idv")
interface.flat("FLOAT","label")
spec=gpu.types.GPUShaderCreateInfo()
spec.vertex_in(0,"VEC4","pointid")
spec.vertex_out(interface)
spec.fragment_out(0,"FLOAT","outval")
spec.push_constant("MAT4","matrix")
spec.vertex_source("void main(){gl_Position=matrix*vec4(pointid.xyz,1.);label=pointid.w;}")
spec.fragment_source("void main(){outval=label;}")
shader=gpu.shader.create_from_info(spec)
def sample(batch,mat):
    with fb.bind():
        fb.viewport_set(0,0,W,W)
        gpu.state.depth_mask_set(True)
        gpu.state.depth_test_set("LESS")
        gpu.state.face_culling_set("NONE")
        gpu.state.blend_set("NONE")
        fb.clear(color=(0.,0.,0.,0.),depth=1.)
        shader.bind()
        shader.uniform_float("matrix",Matrix(mat.tolist()))
        batch.draw(shader)
        ids=np.array(fb.read_color(0,0,W,W,1,0,"FLOAT"),dtype=np.float32).reshape(-1)
        z=np.array(fb.read_depth(0,0,W,W),dtype=np.float32).reshape(-1)
        gpu.state.depth_test_set("NONE")
        return ids,z
def unit(x):
    return x/np.linalg.norm(x)
for k in ("4030","4052"):
    path=root/k
    if (path/"selection.npy").exists() and not (path/"vis.npz").exists():
        geom=np.load(path/"selection.npy")
        batch=batch_for_shader(shader,"TRIS",{"pointid":geom})
        counts=np.zeros(int(geom[:,3].max())+1,np.int64)
        for view in itertools.product(range(-2,3),repeat=3):
            if max(map(abs,view))!=2:continue
            d=unit(np.array(view))
            x=unit(np.cross([0,1,0] if abs(d[2])>.99 else [0,0,1],d))
            mat=np.eye(4)
            mat[:3,:3]=np.array([x,np.cross(d,x),-d])/180.
            ids,_=sample(batch,mat)
            counts+=np.bincount(ids.astype(np.int32),minlength=len(counts))
        np.save(path/"hits.npy",counts)
        print("visibility",gpu_name,k,len(counts),int((counts>0).sum()),flush=True)
        continue
    if not (path/"vis.npz").exists():continue
    arrays=np.load(path/"vis.npz")
    batches=[batch_for_shader(shader,"TRIS",{"pointid":arrays[q]}) for q in ("original","lite")]
    rows=[]
    views=[v for v in itertools.product([-1,0,1],repeat=3) if v!=(0,0,0)]
    # Additional obliques do not occur in the visibility ranking.
    views.extend((sign*axis,7*lr,13*fb) for axis in (2,9,17) for sign,lr,fb in itertools.product([-1,1],repeat=3))
    for view in views:
        d=unit(np.array(view))
        x=unit(np.cross([0,1,0] if abs(d[2])>.99 else [0,0,1],d))
        mat=np.eye(4)
        mat[:3,:3]=np.array([x,np.cross(d,x),-d])/180.
        (a,za),(b,zb)=[sample(batch,mat) for batch in batches]
        solid=a>0
        assert solid.sum()>W*W*.69 and (a>50).sum()>W*W*.6
        # Only front shell, inscription and shoe carry IDs >= 50.
        arm=(a>=50)|(b>=50)
        seen=(a!=b)&((a>0)|(b>0))
        moved=(np.abs(za-zb)*360.>.25)&((a>0)|(b>0))
        def outer(values):
            mask=values.reshape(W,W)>0
            return np.concatenate([np.argmax(axis,axis=1) for axis in (mask,mask[:,::-1],mask.T,mask.T[:,::-1])])
        outline=int(np.count_nonzero(outer(a)!=outer(b)))
        rows.append(dict(view=view,solid=int(solid.sum()),silhouette=int(((a==0)!=(b==0)).sum()),outline_scanlines=outline,
                         skin=int((arm&(seen|moved)).sum()),material=int(seen.sum()),
                         gaps=int((solid&~arm).sum()),depth_over_quarter_mm=int(moved.sum())))
    totals={key:sum(r[key] for r in rows) for key in rows[0] if key!="view"}
    print("GPU",gpu_name,k,totals,flush=True)
    (path/"difference.json").write_text(json.dumps(dict(device=gpu_name,width=W,totals=totals,views=rows),indent=2)+"\n","utf8")
