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
number=root.name[6:]
armstudy=root.parent.name=="ArmStudy"
pins={"181":24,"182":16,"112":16,"273":20}.get(number,14)
feet=4 if number in ("00","112","182","273") else 3 if number in ("11","27") else 2
s.render.engine='BLENDER_WORKBENCH'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=80
s.render.dither_intensity=0
s.render.resolution_percentage=100
s.render.resolution_x=2240
s.render.resolution_y=1560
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
camera.ortho_scale=2.52
cam.location=(0,-4,0)
cam.rotation_euler.x=math.pi/2
objs=[o for o in s.objects if o.type=='MESH']
rear="--rear" in sys.argv
if rear:
    import json
    report={}
    panels=[o for o in objs if o.get("Storage")=="Spherical sector"]
    def point(o):
        g=bpy.context.evaluated_depsgraph_get()
        ob=o.evaluated_get(g)
        return (ob.matrix_world@ob.data.vertices[0].co)*1000
    frames=[]
    for frame in [1,88,205]:
        take.pose(frame)
        bpy.context.view_layer.update()
        frames.append({o.name:point(o) for o in panels})
    for o in panels:
        p=o.name
        role="shoulder" if p.startswith(("Lmantle","Lbelt")) else "leg" if "guard" in p or p.startswith("V2_") else "body"
        material=bpy.data.materials.new(role)
        material.diffuse_color={"shoulder":(.03,.46,.58,1),"leg":(.96,.42,.045,1),"body":(.32,.45,.55,1)}[role]
        o.data.materials[0]=material
        report[p]={"joint":o.vertex_groups[0].name,"travel_xyz_mm":list(frames[1][p]-frames[0][p]),"return_mm":(frames[2][p]-frames[0][p]).length}
    (root/"rear-panels.json").write_text(json.dumps(report,indent=2)+"\\n".replace("\\n","\n"))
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
    o.location=(x,-.48,z)
def pose(frame,x,z,az,el):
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
        scale=.73 if number in ("00","05","06","07","11","14","20","27","30") else .85 if number in ("112","273") else .87
        tmp.matrix_world=Matrix.Translation(Vector((x,0,z))-mid*scale) @ turn @ Matrix.Scale(scale,4)
caption(-1.2,.785,"7274IS"+number,.092,ink,"LEFT")
support={"27":"HOVER PODS","30":"LEGS   /   9 WHEELS","181":"WHEELS","06":"LEGS   /   6 WHEELS","273":"LEGS   /   8 WHEELS","11":"OMNI WHEELS"}.get(number,"FEET")
rear_title="REAR    /    SPHERICAL PANELS"
caption(-.725,.779,(rear_title if rear else "/   UAL-74x"+number+"    +    CORE DEPLOY    /    VRM 10"),.036,accent,"LEFT")
caption(1.2,.779,"SHOULDER HINGES    /    2 WRIST PLATES    /    24 FPS" if armstudy else f"{feet} {support}      {pins//2} + {pins//2} CONTACTS      24 FPS",.033,ink,"RIGHT")
for i,(f,name) in enumerate(zip((1,27,57,88) if rear else (1,42,62,88),("CORE","RELEASE","EXTEND","STANDARD"))):
    x=(i-1.5)*.62
    pose(f,x,.37,158 if rear else 16,10)
    caption(x,.037,f"{f:03d}    /    "+name,.034,accent)
vertical=(0,-90,"UNDERSIDE") if number in ("27","06","11","273","30") else (0,90,"TOP")
for i,(az,el,name) in enumerate(((0,0,"FRONT"),(90,0,"SIDE"),(180,0,"BACK"),vertical)):
    x=(i-1.5)*.62
    if rear:
        frame=(88,146,179,205)[i]
        pose(frame,x,-.326,180,0)
        caption(x,-.66,f"{frame:03d}   /   "+("OPEN","FOLD","SLIDE","CORE")[i],.032)
    else:
        pose(88,x,-.326,az,el)
        caption(x,-.66,name,.032)
caption(-1.2,-.791,"UNAUTHED LOGICA     /     100BeautiesLab.     /     (C) RadianN_kswg",.029,ink,"LEFT")
caption(1.2,-.791,("CYAN  /  UPPER    +    GOLD  /  LEG    +    SLATE  /  BODY" if rear else "MECHANICAL STUDY     +     2026.12.23"),.029,accent,"RIGHT")
for o in objs:
    o.hide_render=True
s.render.filepath=str(root/("vrm-rear-deployment-20261223.png" if rear else "vrm-transformation-20261223.png"))
bpy.ops.render.render(write_still=True)
if not rear:
    for o in list(s.objects):
        if o.type in {'FONT','MESH'} and o not in objs:bpy.data.objects.remove(o,do_unlink=True)
    s.render.resolution_x=1152
    s.render.resolution_y=1320
    camera.ortho_scale=.75
    s.world.color=(.907,.876,.833)
    pose(88,0,0,33 if feet==4 else 24,9)
    s.render.filepath=str(root/(root.name+"-WIP.png"))
    bpy.ops.render.render(write_still=True)
    for o in list(s.objects):
        if o.type in {'FONT','MESH'} and o not in objs:bpy.data.objects.remove(o,do_unlink=True)
    s.render.resolution_x=1280
    s.render.resolution_y=1280
    camera.ortho_scale=.412*(.73 if number in ("00","05","06","07","11","14","20","27","30") else .85 if number in ("112","273") else .87)
    s.world.color=(.79,.85,.89)
    pose(1,0,0,0,0)
    s.render.filepath=str(root/'vrm-core-20261223.png')
    bpy.ops.render.render(write_still=True)

