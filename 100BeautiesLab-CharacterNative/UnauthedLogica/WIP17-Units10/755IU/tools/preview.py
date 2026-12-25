"""VRM contact sheet. Studio setup adapted from WIP17-FitStudy/Pilot-381/preview.py."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX' and '5060 Ti' in d.name
dev=[d.name for d in prefs.devices if d.use];assert dev
print('GPU / OPTIX',dev,flush=True)
s.cycles.device='GPU';s.cycles.samples=16;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX'
s.cycles.max_bounces=5;s.cycles.transparent_max_bounces=16
s.render.resolution_x=2160;s.render.resolution_y=1008;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Overcast');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.75,.95,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.52
def surface(m,c):
    m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=c
    bs.inputs['Roughness'].default_value=.34
    bs.inputs['Metallic'].default_value=.32 if max(c[:3])<.6 else .12
    if c[1]>.45 and c[0]<.14 and c[2]>.5:
        bs.inputs['Emission Color'].default_value=c
        bs.inputs['Emission Strength'].default_value=.6
    return bs
bpy.ops.mesh.primitive_plane_add(size=120)
floor=bpy.data.materials.new('Studio floor')
bs=surface(floor,(.47,.57,.67,1));bs.inputs['Roughness'].default_value=.85;bs.inputs['Metallic'].default_value=0
bpy.context.object.data.materials.append(floor)
def lamp(pos,energy,size,color):
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object;o.data.energy=energy;o.data.size=size;o.data.color=color
    o.rotation_euler=(Vector((0,0,.6))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-3,-4,5),370,4,(1,.935,.84))
lamp((3,-2,3),175,3,(.75,.87,1))
lamp((.9,2.4,3.8),420,3,(.94,.98,1))
bpy.ops.object.camera_add(location=(0,-8,2.8))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO';cam.data.ortho_scale=2.10
cam.rotation_euler=(Vector((0,0,.31))-cam.location).to_track_quat('-Z','Y').to_euler()
def label(x,y,txt,size,align='CENTER',teal=False):
    font=bpy.data.curves.new('Caption','FONT');font.body=txt;font.size=size
    font.align_x=align;font.align_y='CENTER'
    file=Path('C:/Windows/Fonts/bahnschrift.ttf')
    if file.exists():font.font=bpy.data.fonts.load(str(file),check_existing=True)
    o=bpy.data.objects.new('Caption',font);s.collection.objects.link(o)
    o.parent=cam;o.location=(x,y,-1.0);o.visible_shadow=False
    m=bpy.data.materials.new('Ink');m.use_nodes=True;tree=m.node_tree
    em=tree.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(.007,.17,.20,1) if teal else (.012,.035,.06,1)
    tree.links.new(em.outputs[0],tree.nodes['Material Output'].inputs[0]);font.materials.append(m)
def place(f):
    cap=load()
    pivot=bpy.data.objects.new('Studio turn',None);s.collection.objects.link(pivot)
    cap.create(s,pivot);cap.pose(f)
    for name,o in cap.objects.items():
        m=o.data
        bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000001)
        bm.to_mesh(m);bm.free();m.update()
        for face in m.polygons:face.use_smooth=True
        m.set_sharp_from_angle(angle=.58)
        key=G if cap.color[name][3]<.5 else next(k for k,c in palette.items() if np.allclose(c[:3],cap.color[name][:3]))
        m.materials[0]=material(key)
    return cap,pivot


if '--logo' in sys.argv:
    cap, pivot = place(1)
    # Look down on the stored crown with the front at the bottom.
    cam.location = (0,.010,2)
    cam.rotation_euler = (0,0,0)
    cam.data.ortho_scale = .117
    s.render.resolution_x = s.render.resolution_y = 1000
    s.cycles.samples = 32
    s.render.filepath = str(out/'logo.png')
    assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
    sys.exit(0)


if '--movie' in sys.argv:
    cap, pivot = place(1)
    pivot.rotation_euler.z = math.radians(-24)
    cam.data.ortho_scale = .79
    cam.location = (0,-8,2.45)
    cam.rotation_euler = (Vector((0,0,.315))-cam.location).to_track_quat('-Z','Y').to_euler()
    # Evaluate the exported clip at each frame. Only the carrier transforms move.
    carriers = {}
    for key, ob in cap.objects.items():
        i = cap.bind[key]
        if i not in carriers:
            obj = bpy.data.objects.new(cap.nodes[i]['name'], None)
            s.collection.objects.link(obj)
            obj.parent = pivot
            obj.rotation_mode = 'QUATERNION'
            carriers[i] = obj
        ob.parent = carriers[i]
        ob.matrix_basis = M.Identity(4)
    R = cap.conversion
    for f in range(1,206):
        for i,matrix in cap.mats(f-1).items():
            if i in carriers:
                obj = carriers[i]
                obj.matrix_basis = R @ M(matrix.tolist()) @ R.transposed()
                obj.keyframe_insert('location',frame=f)
                obj.keyframe_insert('rotation_quaternion',frame=f)
    s.frame_start,s.frame_end = 1,205
    r = s.render
    r.resolution_x = r.resolution_y = 960
    r.fps = 24
    r.use_persistent_data = True
    s.cycles.samples = 12
    # The saved clip has an exact hold and reverse. Render each unique
    # pose just once, then sequence the lossless frames without a second look.
    import json
    report = json.loads((out/'check.json').read_text())
    assert report['sha256'][tag+'-WIP.vrm'] == cap.source
    assert report['hold_max_mm'] == report['reverse_max_mm'] == 0
    frames = Path('.cache/units10/finish755', n).resolve()
    frames.mkdir(parents=True, exist_ok=True)
    r.filepath = str(frames/'frame')
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 12
    s.frame_end = 88
    assert bpy.ops.render.render(animation=True) == {'FINISHED'}
    s.frame_end = 205
    s.view_settings.look = 'None'
    s.view_settings.view_transform = 'Standard'
    seq = s.sequence_editor_create()
    for f in range(1,206):
        path = frames/('frame%04d.png'%min(f,206-f,88))
        assert path.is_file()
        seq.strips.new_image(str(f),str(path),1,f)
    r.image_settings.media_type = 'VIDEO'
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
    r.ffmpeg.audio_codec = 'NONE'
    r.use_file_extension = False
    r.filepath = str(out/'deploy.mp4')
    assert bpy.ops.render.render(animation=True) == {'FINISHED'}
    sys.exit(0)


folder=out
for f,x,angle,tilt,title in [(88,-.67,-17,0,'FRONT   /   088'),(88,0,152,0,'REAR   /   088'),(1,.66,-14,30,'CORE   /   001')]:
    cap,pivot=place(f)
    pivot.rotation_euler.z=math.radians(angle)
    pivot.rotation_euler.x=math.radians(tilt)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(p) for o in cap.objects.values() for p in o.bound_box]
    pivot.location.x=x-(min(v.x for v in pts)+max(v.x for v in pts))*.5
    if tilt:
        pivot.location.z=.26-(min(v.z for v in pts)+max(v.z for v in pts))*.5
        pivot.location.y=-(min(v.y for v in pts)+max(v.y for v in pts))*.5
    
    label(x,-.405,title,.029)
label(-.994,.414,'AM-LG 755IU.'+n+'     /     '+number,.045,'LEFT')
label(.994,.414,'WIP 17      /      VRM 1.0      /      RIGID STUDY',.026,'RIGHT',True)
s.render.filepath=str(folder/'preview.png')
bpy.ops.render.render(write_still=True)
