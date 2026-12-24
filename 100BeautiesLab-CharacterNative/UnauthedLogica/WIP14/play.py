"""Play one cycle from the VRM files using only their embedded skin matrices."""
import sys,math,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import board as b
from capture import Capture
from mathutils import Matrix,Vector
b.studio()
s=b.s;r=s.render
s.display.render_aa='5'
r.resolution_x=1536;r.resolution_y=720;b.camera.ortho_scale=3.12
r.fps=24;s.frame_start=1;s.frame_end=204
r.image_settings.media_type='VIDEO'
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264'
r.ffmpeg.constant_rate_factor='HIGH'
r.ffmpeg.ffmpeg_preset='GOOD'
r.filepath=str(Path('7274-assembly.mp4').resolve())
b.caption(-1.46,.617,'7274    /    CORE DEPLOY',.061,b.ink,'LEFT')
b.caption(1.46,.617,'WIP 14     /     24 FPS     /     VRM 1.0',.035,b.accent,'RIGHT')
takes=[]
for i,(n,h) in enumerate([('181',.58),('182',.52),('06',.74)]):
    x=(i-1)*.975
    track=Capture(Path('series14/7274IS'+n))
    obj=bpy.data.objects.new('Turn '+n,None);s.collection.objects.link(obj)
    track.create(s,obj)
    obj.location=(x,0,-.43)
    obj.rotation_euler=(math.radians(8),0,math.radians(-23))
    obj.scale=(.895/h,)*3
    takes.append(track)
    b.caption(x,-.567,'7274IS'+n,.047,b.ink)
def update(scene,*args):
    for c in takes:c.pose(scene.frame_current)
bpy.app.handlers.frame_change_pre.append(update)
s.frame_set(1)
bpy.ops.render.render(animation=True)
