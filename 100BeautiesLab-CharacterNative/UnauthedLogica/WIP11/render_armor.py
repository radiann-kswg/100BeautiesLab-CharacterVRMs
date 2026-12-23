"""Blender Workbench comparison from evaluated meshes, never from edited renders."""
import bpy
import math
import sys
from pathlib import Path
from mathutils import Matrix, Vector
sys.path.insert(0,str(Path(__file__).parent))
from capture import build_empty
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
s,take=build_empty(root)
number=root.name[6:].split("-")[0]
pins={"181":24,"182":16,"112":16,"273":20}.get(number,14)
feet=4 if number=="182" else 3 if number in ("11","27") else 2
s.render.engine='BLENDER_WORKBENCH'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=80
s.render.dither_intensity=0
s.render.resolution_percentage=100
s.render.resolution_x=2352
s.render.resolution_y=1392
s.world.color=(.78,.852,.91)
s.view_settings.view_transform='Standard'
v=s.display.shading
v.light='STUDIO'
v.studio_light='paint.sl'
v.color_type='MATERIAL'
v.show_shadows=False
v.show_specular_highlight=True
v.show_cavity=True
v.cavity_type='BOTH'
v.curvature_ridge_factor=1.05
v.curvature_valley_factor=1.25
v.show_object_outline=True
v.object_outline_color=(.065,.095,.115)
s.display.render_aa='16'
camera=bpy.data.cameras.new('Camera')
cam=bpy.data.objects.new('Camera',camera)
s.collection.objects.link(cam)
s.camera=cam
camera.type='ORTHO'
camera.ortho_scale=4.90
cam.location=(0,-6,0)
cam.rotation_euler.x=math.pi/2
objs=[o for o in s.objects if o.type=='MESH']
import json
item=json.loads((root/"audit.json").read_text(encoding="utf8"))["spec"]
s.world.color=(.86,.88,.89)
ink=bpy.data.materials.new("Ink")
ink.diffuse_color=(.009,.032,.048,1)
accent=bpy.data.materials.new("Accent")
accent.diffuse_color=(.016,.23,.24,1)
def caption(x,z,string,size,mat=ink,align='CENTER'):
    d=bpy.data.curves.new("Label","FONT")
    d.body=string
    d.align_x=align
    d.align_y="CENTER"
    d.size=size
    d.materials.append(mat)
    o=bpy.data.objects.new("Label",d)
    s.collection.objects.link(o)
    o.rotation_euler.x=math.pi/2
    o.location=(x,-2,z)
def pose(frame,x,z,az,el,scale=1):
    take.pose(frame)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    turn=Matrix.Rotation(math.radians(el),4,'X') @ Matrix.Rotation(math.radians(-az),4,'Z')
    meshes=[]
    for o in objs:
        data=o.data.copy();data.transform(o.matrix_world);meshes.append(data)
    points=[turn@v.co for m in meshes for v in m.vertices]
    mid=Vector([(min(v[i] for v in points)+max(v[i] for v in points))/2 for i in range(3)])
    for m in meshes:
        tmp=bpy.data.objects.new("View",m)
        s.collection.objects.link(tmp)
        tmp.matrix_world=Matrix.Translation(Vector((x,0,z))-mid*scale) @ turn @ Matrix.Scale(scale,4)

caption(-2.27,1.25,item["id"],.155,ink,"LEFT")
caption(-1.42,1.243,"/   ARMORED     +     CORE BAY     /     WIP 11",.059,accent,"LEFT")
caption(2.27,1.242,str(item["height_mm"])+" mm    /    "+str(item["armament_kg"])+" kg ARMOR    /    1 : 1 CORE",.050,ink,"RIGHT")
for i,(frame,az,el,title) in enumerate(((1,30,11,"01     /     LOCKED"),(88,39,9,"02     /     CORE OUT"),(205,158,11,"03     /     REAR"))):
    x=(i-1)*1.53
    pose(frame,x,.25,az,el,1.01)
    caption(x,-.64,title,.056,accent)
for i,f in enumerate((1,41,88,165,205)):
    x=(i-2)*.88
    pose(f,x,-.976,78,5,.32)
    caption(x,-1.29,"F   "+str(f).zfill(3),.046)
for o in objs:o.hide_render=True
s.render.filepath=str(root/"vrm-armored-mechanism-20261223.png")
bpy.ops.render.render(write_still=True)
for o in list(s.objects):
    if o.type in {'FONT','MESH'} and o not in objs:bpy.data.objects.remove(o,do_unlink=True)
s.render.resolution_x=1360
s.render.resolution_y=1600
camera.ortho_scale=1.90
s.world.color=(.907,.876,.833)
pose(1,0,0,42 if item["legs"]==4 else 31,13 if item["legs"]==4 else 11)
if item.get("hover_mm"):
    # Project a ground marker into this plate only. No geometry in exported VRM.
    for i in range(2):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=1,depth=.001,location=(0,.18,-.855+i*.002))
        floor=bpy.context.object
        floor.scale=(.44-.055*i,.29-.055*i,1)
        floor.rotation_euler.x=math.radians(11)
        mat=bpy.data.materials.new("Floor datum")
        mat.diffuse_color=(.69+.13*i,.71+.09*i,.71+.04*i,1)
        floor.data.materials.append(mat)
    s.display.shading.show_object_outline=False
s.render.filepath=str(root/"vrm-armored-pose-20261223.png")
bpy.ops.render.render(write_still=True)
