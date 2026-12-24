# shoot.py <blend> <outprefix> <view>...   view = name:frame:dx,dy,dz:pxPerMeter:cz:wm:hm[:catch]
# transparent film, orthographic, the same light for every unit; sizes are true (px per metre)
import bpy,sys,os,json
from mathutils import Vector
a=sys.argv[1:];src,out=a[0],a[1];views=a[2:]
if src.endswith('.glb'):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.fps=24;bpy.ops.import_scene.gltf(filepath=src)
else: bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o)
r=s.render;r.engine='CYCLES';c=s.cycles;c.samples=int(os.environ.get('SPP','64'));c.device='CPU';c.use_denoising=bool(int(os.environ.get('DN','0')))
r.film_transparent=True;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA';r.resolution_percentage=100
s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(0.86,0.89,0.93,1);b.inputs[1].default_value=0.62
cd=bpy.data.cameras.new('c');cd.type='ORTHO';cam=bpy.data.objects.new('c',cd);s.collection.objects.link(cam);s.camera=cam
L=bpy.data.lights.new('sun','SUN');L.energy=2.3;L.angle=0.35;L.color=(1,.97,.92);sun=bpy.data.objects.new('sun',L);s.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=8);pl=bpy.context.object;pl.is_shadow_catcher=True
for v in views:
    p=v.split(':');n=p[0];f=int(p[1]);d=Vector([float(x) for x in p[2].split(',')]).normalized();ppm=float(p[3]);cz,wm,hm=map(float,p[4:7])
    pl.hide_render=len(p)<8
    r.resolution_x=round(wm*ppm);r.resolution_y=round(hm*ppm);cd.ortho_scale=max(wm,hm)
    t=Vector((0,0,cz));cam.location=t+d*6;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cd.clip_end=30
    side=Vector((-d.y,d.x,0)).normalized() # light from viewer's upper left
    ld=(d*1.0+side*-0.9+Vector((0,0,2.1))).normalized();sun.rotation_euler=(-ld).to_track_quat('-Z','Y').to_euler()
    s.frame_set(f);r.filepath=f'{out}-{n}.png';bpy.ops.render.render(write_still=True)
