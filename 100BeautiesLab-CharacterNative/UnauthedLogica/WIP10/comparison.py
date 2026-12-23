import bpy
from mathutils import Vector
from pathlib import Path
assert bpy.app.background
bpy.ops.wm.read_homefile(use_empty=True)
base=Path(__file__).parent.resolve()
win=bpy.context.window_manager.windows[0]
s=win.scene
s.name='7274 | 09 | Alice A-B'
s.world=bpy.data.worlds.new('Studio')
s.frame_start,s.frame_end,s.render.fps=1,205,24
for name,frame in [('CORE',1),('UNFOLD',42),('NORMAL',88),('FOLD',164),('CORE',205)]:s.timeline_markers.new(name,frame=frame)
stats=[]
for num,x in [["181",-0.295],["181",0.295]]:
    path=str(base/'series10/7274IS181/7274IS181-WIP.blend')
    if x>0:path=str(base/'ArmStudy/7274IS181/7274IS181-WIP.blend')
    coll=bpy.data.collections.new(('A | V2' if x<0 else 'B | Hinge')+' | '+s.name)
    s.collection.children.link(coll)
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.objects=list(a.objects)
    for o in b.objects:
        if o and o.type in ('MESH','ARMATURE'):
            coll.objects.link(o)
            if not o.parent:o.location.x+=x
    stats.append((num,len(coll.objects),[(o.name, bool(o.animation_data)) for o in coll.objects if o.type=="ARMATURE"]))
win.scene=s
s.frame_set(1)
for a in win.screen.areas:
    if a.type=='VIEW_3D':
        v=a.spaces.active
        v.overlay.show_overlays=False
        v.shading.type="SOLID"
        v.shading.color_type="MATERIAL"
        v.shading.show_cavity=True
        v.shading.studio_light='paint.sl'
        v.shading.show_object_outline=False
        v.shading.cavity_type='BOTH'
        v.shading.curvature_ridge_factor=1.15
        v.shading.curvature_valley_factor=1.2
        v.show_region_ui=False
        v.region_3d.view_location=(0,0,.26)
        v.region_3d.view_distance=1.1
        v.region_3d.view_perspective="ORTHO"
        v.region_3d.view_rotation=Vector((0,-1,.025)).to_track_quat("Z","Y")
        a.tag_redraw()
result={'live':[s.name,stats,[(sc.name,len(sc.objects)) for sc in bpy.data.scenes]]}

s.frame_set(88)
assert len(s.objects)>310
for col in s.collection.children:
    rig=next(o for o in col.objects if o.type=='ARMATURE')
    assert rig.animation_data.action
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(base/'181-comparison.blend'),compress=True)

