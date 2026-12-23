"""Render an uninterrupted docking preview from the animated Blender scene."""
import math,bpy
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.world.color=(.72,.806,.876)
s.render.engine="BLENDER_WORKBENCH"
s.render.resolution_x=1600
s.render.resolution_y=1000
s.render.resolution_percentage=100
s.render.fps=24
s.view_settings.view_transform="Standard"
s.display.render_aa='8'
v=s.display.shading
v.light='STUDIO'
v.studio_light='paint.sl'
v.color_type="MATERIAL"
v.show_object_outline=True
v.object_outline_color=(.085,.129,.18)
v.show_cavity=True
v.cavity_type="BOTH"
v.curvature_ridge_factor=.9
v.curvature_valley_factor=1.15
v.show_shadows=False
view=bpy.data.cameras.new("Preview")
cam=bpy.data.objects.new("Preview",view)
s.collection.objects.link(cam)
s.camera=cam
view.type="ORTHO"
def ease(f,a,b):
    u=min(1,max(0,(f-a)/(b-a)))
    return u*u*(3-2*u)
for f in range(1,206):
    t=ease(f,58,183)
    a=math.radians(80-62*t)
    aim=Vector((0,.655*(1-ease(f,70,162)),.75+.04*t))
    cam.location=aim+Vector((5*math.sin(a),-5*math.cos(a),1.08-.27*t))
    cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    view.ortho_scale=3.22-.21*ease(f,148,205)
    cam.keyframe_insert("location",frame=f)
    cam.keyframe_insert("rotation_euler",frame=f)
    view.keyframe_insert("ortho_scale",frame=f)
s.render.filepath=str(Path(bpy.data.filepath).with_suffix(".mp4"))
s.render.image_settings.media_type="VIDEO"
s.render.image_settings.file_format="FFMPEG"
s.render.ffmpeg.format="MPEG4"
s.render.ffmpeg.codec="H264"
s.render.ffmpeg.constant_rate_factor="HIGH"
bpy.ops.render.render(animation=True)
