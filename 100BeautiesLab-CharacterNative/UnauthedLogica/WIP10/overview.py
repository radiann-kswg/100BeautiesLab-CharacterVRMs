"""Pose all thirteen VRMs together, from their actual keyframes."""
import bpy,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
base=Path(sys.argv[sys.argv.index("--")+1]).resolve()
bpy.ops.wm.read_homefile(use_empty=True)
s=bpy.context.scene
s.world=bpy.data.worlds.new("Lab")
s.world.color=(.78,.852,.91)
s.render.engine="BLENDER_WORKBENCH"
s.render.fps=24
s.frame_start=1;s.frame_end=205
s.render.resolution_percentage=100
s.render.resolution_x=1920;s.render.resolution_y=1200
s.view_settings.view_transform="Standard"
v=s.display.shading
v.light="STUDIO";v.studio_light="paint.sl";v.color_type="MATERIAL"
v.show_shadows=False;v.show_specular_highlight=True
v.show_cavity=True;v.cavity_type="BOTH";v.curvature_ridge_factor=1.05;v.curvature_valley_factor=1.25
v.show_object_outline=True;v.object_outline_color=(.068,.089,.107)
s.display.render_aa="8"
c=bpy.data.cameras.new("Camera")
camera=bpy.data.objects.new("Camera",c);s.collection.objects.link(camera)
camera.location=(0,-6,0);camera.rotation_euler.x=math.pi/2
c.type="ORTHO";c.ortho_scale=5.0;s.camera=camera
ink=bpy.data.materials.new("Ink");ink.diffuse_color=(.009,.032,.048,1)
teal=bpy.data.materials.new("Accent");teal.diffuse_color=(.016,.23,.24,1)
def title(x,z,t,h=.05,m=ink,align='CENTER'):
    d=bpy.data.curves.new("Label","FONT")
    d.body=t;d.size=h;d.align_x=align;d.align_y="CENTER";d.materials.append(m)
    o=bpy.data.objects.new("Label",d);s.collection.objects.link(o)
    o.rotation_euler.x=math.pi/2;o.location=(x,-2,z)
title(-2.32,1.45,"7274   /   CORE DEPLOY",.099,ink,"LEFT")
title(2.32,1.45,"13 AUTOMATA    /    V2    +    RIGID MOTION STUDY    /    10",.051,teal,"RIGHT")
title(-2.32,-1.48,"UNAUTHED LOGICA     /     100BeautiesLab.    +    (C) RadianN_kswg",.037,ink,"LEFT")
title(2.32,-1.48,"24 FPS    /    WIP    /    INTERNAL CLEARANCES UNDER REVIEW",.037,teal,"RIGHT")
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
takes=[]
for row,seq in enumerate([("00","05","06","07","14"),("11","27","20","30"),("112","273","181","182")]):
    for col,n in enumerate(seq):
        id="7274IS"+n
        take=Capture(base/id)
        takes.append(take)
        x=(col-(len(seq)-1)/2)*(.953 if not row else 1.13)
        z=[.58,-.35,-1.215][row]
        ob=bpy.data.objects.new(id,None)
        s.collection.objects.link(ob)
        ob.location=(x,0,z)
        ob.rotation_euler.x=.083
        for f,a in ((1,0),(70,23),(118,42 if n!='181' else 65),(205,0)):
            ob.rotation_euler.z=math.radians(a)
            ob.keyframe_insert('rotation_euler',frame=f)
        take.create(s,ob)
        title(x,z-.064,"IS"+n,.054,teal)
def all_frames(scene,*args):
    for take in takes:take.pose(scene.frame_current)
bpy.app.handlers.frame_change_pre.append(all_frames)
s.frame_set(88)
s.render.image_settings.file_format='PNG'
s.render.filepath=str(base/"7274-deployment.png")
bpy.ops.render.render(write_still=True)
s.render.filepath=str(base/"7274-deployment.mp4")
s.render.image_settings.media_type="VIDEO"
s.render.image_settings.file_format="FFMPEG";s.render.ffmpeg.format="MPEG4";s.render.ffmpeg.codec="H264"
s.render.ffmpeg.constant_rate_factor="HIGH"
bpy.ops.render.render(animation=True)
