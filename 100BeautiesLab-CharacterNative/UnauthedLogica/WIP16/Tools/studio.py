"""Render geometry sampled from the final VRMs via the NVIDIA OptiX backend."""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector
import numpy as np
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(W.parent/'WIP13'))
from capture import Capture
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
dev=[d.name for d in prefs.devices if d.use];assert dev
print('GPU / OPTIX',dev,flush=True)
s.cycles.device='GPU';s.cycles.samples=40;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX'
s.cycles.max_bounces=5
s.render.resolution_x=2560;s.render.resolution_y=1248;s.render.resolution_percentage=100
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
bpy.ops.object.camera_add(location=(0,-8,2.36))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO';cam.data.ortho_scale=4.32
cam.rotation_euler=(Vector((0,0,.75))-cam.location).to_track_quat('-Z','Y').to_euler()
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
def robot(arm,frame,x,angle):
    folder=W/'series16'
    if arm:folder=folder/'Armored'
    cap=Capture(folder/('7274IS181'+('-Armored' if arm else '')))
    pivot=bpy.data.objects.new('Studio turn',None);s.collection.objects.link(pivot)
    cap.create(s,pivot);cap.pose(frame);pivot.rotation_euler.z=math.radians(angle)
    bpy.context.view_layer.update()
    xs=[(o.matrix_world@Vector(p)).x for o in cap.objects.values() for p in o.bound_box]
    pivot.location.x=x-(min(xs)+max(xs))*.5
    for mat in {o.data.materials[0] for o in cap.objects.values()}:
        surface(mat,tuple(mat.diffuse_color))
    print(frame,cap.source[:12],round(x-(max(xs)-min(xs))/2,3),round(x+(max(xs)-min(xs))/2,3),flush=True)
for armed,f,x,a,t in [(False,1,-1.80,-18,'CORE    /    001'),(False,88,-1.225,-26,'NORMAL    /    088'),(True,1,-.17,-27,'ARMORED    /    001'),(True,88,1.325,-50,'CORE BAY    /    088')]:
    robot(armed,f,x,a);label(x,-.906,t,.048)
label(-2.005,.90,'7274IS181    /    ALICE',.086,'LEFT')
label(2.005,.90,'UNAUTHED LOGICA      /      VRM 1.0      /      WIP 16',.049,'RIGHT',True)
label(-1.96,.26,'1 : 1',.052,'LEFT',True)
label(-1.96,.158,'350 mm   /   580 mm   /   1500 mm',.042,'LEFT')
s.render.filepath=str(W/'Validation'/'181-studio.png')
bpy.ops.render.render(write_still=True)
