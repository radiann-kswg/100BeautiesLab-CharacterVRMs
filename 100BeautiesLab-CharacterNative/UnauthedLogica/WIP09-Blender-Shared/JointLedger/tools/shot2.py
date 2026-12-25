# like shot.py, with: --hide <bone,bone> (objects bound to these bones are not rendered), --res N
import bpy,sys,math
from mathutils import Vector
a=sys.argv[1:];hide=[];res=700
if '--hide' in a: i=a.index('--hide');hide=a[i+1].split(',');del a[i:i+2]
if '--res' in a: i=a.index('--res');res=int(a[i+1]);del a[i:i+2]
src,out=a[0],a[1];views=a[2:]
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene
for o in bpy.data.objects:
    if o.type=='MESH' and len(o.vertex_groups)==1 and o.vertex_groups[0].name in hide: o.hide_render=True
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.cycles.device='CPU';s.render.resolution_x=res;s.render.resolution_y=res;s.render.film_transparent=False
w=s.world or bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.77,0.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.2
cd=bpy.data.cameras.new('c');cd.type='ORTHO';cam=bpy.data.objects.new('c',cd);s.collection.objects.link(cam);s.camera=cam
for v in views:
    f,dx,dy,dz,tz,sc=v.split(',');f=int(f);t=Vector((0,0,float(tz)));d=Vector((float(dx),float(dy),float(dz))).normalized()
    cam.location=t+d*5;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=float(sc);s.frame_set(f)
    s.render.filepath=f'{out}-f{f}-{views.index(v)}.png';bpy.ops.render.render(write_still=True)
