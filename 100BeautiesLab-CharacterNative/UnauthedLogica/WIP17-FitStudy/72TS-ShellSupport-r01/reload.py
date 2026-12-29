"""Import the exported GLBs from disk. Check the closed/open poses and save a Blender review copy."""
from pathlib import Path
import sys,ctypes,json,hashlib,math
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
if sys.platform=='win32':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
import numpy as np, bpy, gpu
from mathutils import Vector
import shell as S

def vertices(ob,graph):
    ob=ob.evaluated_get(graph)
    p=np.empty(len(ob.data.vertices)*3,'f')
    ob.data.vertices.foreach_get('co',p)
    T=np.array(ob.matrix_world)
    return (p.reshape(-1,3)@T[:3,:3].T+T[:3,3])*1000

def load(k):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=24
    scene.render.fps_base=1
    scene.frame_start=0
    scene.frame_end=204
    name='72TS'+k+'-ShellSupport'
    glb=D/(name+'.glb')
    report=json.loads((D/(k+'-audit.json')).read_text('utf8'))
    bpy.ops.import_scene.gltf(filepath=str(glb),import_shading='FLAT')
    objects=[o for o in scene.objects if o.type=='MESH']
    assert len(objects)==report['body_count']+report['tracks']+40
    print(k,len(objects),min(a.frame_range[0] for a in bpy.data.actions),max(a.frame_range[1] for a in bpy.data.actions),flush=True)
    assert max(abs(a.frame_range[1]-204) for a in bpy.data.actions)<.001
    graph=bpy.context.evaluated_depsgraph_get()
    samples={}
    for t in [0,10,19,51,87,117,153,185,194,204]:
        scene.frame_set(t)
        graph.update()
        parts=[vertices(o,graph) for o in objects]
        p=np.concatenate(parts)
        assert np.isfinite(p).all()
        u,op=S.phase(t+1)
        gap=float(p[:,2].min())
        R=float(np.linalg.norm(p-S.ORIGIN,axis=1).max())
        e=max(float((Vector(o.matrix_world.translation)*1000-Vector(S.frame(k,int(o.name.split('/')[1]))[:,0]*S.THROW[k]*op)).length) for o in objects if o.name.startswith('Shell/'))
        samples[t+1]=dict(radius=R,floor=gap,slide_error=e)
        print(k,t+1,'radius/floor/slide',R,gap,e,flush=True)
        if t<102:
            samples[t+1]['_p']=p
        else:
            d=float(np.max(np.abs(samples[205-t].pop('_p')-p)))
            samples[t+1]['return_error']=d
            assert d<.0005,d
        assert e<.0005 and gap>-.0005
        if t in (0,204): assert abs(R-report['outer_radius'])<.0005 and R<175
    # Smooth only the curved skin. Keep the cut rims, flat bearings and plaque sharp.
    for o in objects:
        if o.name.startswith('Shell/'):
            for poly in o.data.polygons:
                if poly.material_index in (0,1,3,5):poly.use_smooth=True
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=1300
    scene.render.resolution_y=810
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.threads_mode='FIXED';scene.render.threads=1
    scene.display.render_aa='8'
    scene.display.shading.light='STUDIO'
    sh=scene.display.shading
    sh.studio_light='paint.sl'
    tex=bpy.data.materials['ShohBai']
    tree=tex.node_tree
    tree.nodes.active=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
    assert tuple(tree.nodes.active.image.size)==(1536,1536)
    assert tree.nodes.active.image.packed_file
    sh.color_type='TEXTURE';sh.show_shadows=True;sh.show_cavity=True
    sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.05;sh.curvature_valley_factor=1.1
    sh.show_specular_highlight=True;sh.show_object_outline=False
    scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new('Background')
    scene.world.color=(.075,.10,.14)
    cam=bpy.data.objects.new('Inspection',bpy.data.cameras.new('Ortho'))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.data.type='ORTHO';cam.data.clip_start=.005
    angle=math.radians(S.ANGLE[k] if k!='4060' else 74)
    look=Vector((math.sin(angle),-math.cos(angle),.38)).normalized()
    def view(t,target,scale):
        scene.frame_set(t)
        cam.location=Vector((0,0,target))+look*3
        cam.rotation_euler=(-look).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=scale
    for t,label in [(0,'Core'),(19,'Open'),(87,'Normal'),(117,'Fold'),(185,'Seat'),(204,'Core return')]:
        scene.timeline_markers.new(label,frame=t)
    open_z,open_scale=(.275,1.32) if k=='4060' else (.251,1.19)
    view(87,open_z,open_scale)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.preferences.filepaths.save_version=0
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='TEXTURE'
            area.spaces.active.overlay.show_overlays=False
    bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')),compress=True)
    for t,label,z,scale in [(87,'open',open_z,open_scale),(51,'mid',.202,1.15),(0,'closed',.175,.70)]:
        if label=='closed':look=Vector((.07,-.54,1.)).normalized();scale=.65
        view(t,z,scale)
        scene.render.filepath=str(D/(k+'-'+label+'.png'))
        bpy.ops.render.render(write_still=True)
    return dict(key=k,gpu=gpu.platform.renderer_get(),version=bpy.app.version_string,glb_sha256=hashlib.sha256(glb.read_bytes()).hexdigest(),
                meshes=len(objects),triangles=sum(len(o.data.loop_triangles) for o in objects),source_frame_to_blender_offset=-1,measurements_mm=samples)

if __name__=='__main__':
    gpu.init()
    print(gpu.platform.renderer_get(),flush=True)
    assert 'NVIDIA' in gpu.platform.renderer_get()
    (D/'reload.json').write_text(json.dumps([load(k) for k in S.THROW],indent=2)+'\n','utf8')
