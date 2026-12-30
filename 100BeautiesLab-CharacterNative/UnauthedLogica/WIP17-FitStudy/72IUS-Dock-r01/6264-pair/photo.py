"""OptiX orthographic inspection, with geometry and poses decoded from the VRM."""
import itertools
from mathutils import Vector
def photo():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    studio={}
    exec((SRC/'Armed/studio.py').read_text('utf8'),studio)
    studio['gpu'](sc)
    sc.render.threads=1
    sc.render.resolution_percentage=100
    sc.render.resolution_x=sc.render.resolution_y=704
    sc.cycles.samples=12
    sc.cycles.max_bounces=4
    sc.cycles.diffuse_bounces=2
    sc.render.use_persistent_data=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=15
    # The same PBR and split-normal conversion as the original gallery.
    src=(SRC/'vrm_gallery.py').read_text('utf8')
    ns=dict(bpy=bpy,np=np,itertools=itertools,s=sc,AX=AX,math=math,Vector=Vector)
    exec(src[src.index('s.world='):src.index('class View:')],ns)
    mats=[ns['material'](m) for m in g['materials']]
    groups=defaultdict(list)
    for i,k in enumerate(joints):
        groups[k].append((verts[i]@AX.T/1000,norms[i]@AX.T,faces[i],materials[i],0))
    objects={k:ns['mesh_for'](ps,mats)[0] for k,ps in groups.items()}
    cam=sc.camera
    z=.72144 if unit=='6264' else .76144
    def take(f,eye,target,span):
        for key,ob in objects.items():
            m=poses[f-1,key].copy();m[:3,3]/=1000;ob.matrix_world=Matrix(m)
        cam.location=V(target)+V(eye).normalized()*4
        cam.rotation_euler=V(eye).to_track_quat('Z','Y').to_euler()
        cam.data.ortho_scale=span
        p=dest/('F%03d.png'%f);sc.render.filepath=str(p)
        bpy.ops.render.render(write_still=True)
        return p
    results=[]
    for f in (1,23,40,91,139):
        results.append(take(f,(1,.88,.19),(0,.466,z+.079),.836))
    results.append(take(103,(.48,1,.24),(0,.148,z),1.88))
    results.append(take(115,(1,.45,-.27),(0,.45,z-.17),.64))
    dump(dest/'views.json',dict(vrm=sha(vrm),device=sc.cycles.denoiser,
        gpuDenoise=sc.cycles.denoising_use_gpu,files={p.name:sha(p) for p in results}),True)
photo()
