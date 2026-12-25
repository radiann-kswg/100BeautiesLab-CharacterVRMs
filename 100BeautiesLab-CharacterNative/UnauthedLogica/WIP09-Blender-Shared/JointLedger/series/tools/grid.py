"""blender -b --factory-startup -P grid.py -- <UnauthedLogica folder> <folder>: 12 machines side by side, one cycle, drawn only from the written VRM files (same set-up as WIP14/play.py)"""
import sys,math,bpy
from pathlib import Path
sys.dont_write_bytecode=True
a=sys.argv[sys.argv.index('--')+1:];sys.path[:0]=[str(Path(a[0])/'WIP13'),str(Path(a[0])/'WIP14')]
import board as b
from capture import Capture
b.studio();s=b.s;r=s.render;s.display.render_aa='5';r.resolution_x=1920;r.resolution_y=1080;b.camera.ortho_scale=4.22
r.fps=24;s.frame_start=1;s.frame_end=204;r.image_settings.media_type='VIDEO';r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='HIGH';r.ffmpeg.ffmpeg_preset='GOOD';r.filepath=str((Path(a[1])/'7274-12units.mp4').resolve())
T=[]
for i,n in enumerate('05 07 14 20 06 30 00 112 273 11 27 182'.split()):
    x,z=(i%6-2.5)*.655,.53-1.06*(i//6);c=Capture(Path(a[1]).resolve()/('7274IS'+n));o=bpy.data.objects.new('Turn '+n,None);s.collection.objects.link(o);c.create(s,o)
    o.location=(x,0,z-.44);o.rotation_euler=(math.radians(8),0,math.radians(-25));o.scale=(1.08,)*3;T.append(c);b.caption(x,z-.485,'7274IS'+n,.045,b.ink)
def up(sc,*_):
    for c in T: c.pose(sc.frame_current)
bpy.app.handlers.frame_change_pre.append(up);s.frame_set(1)
if len(a)>2:
    r.image_settings.media_type='IMAGE';r.image_settings.file_format='PNG'
    for f in map(int,a[2:]): s.frame_set(f);r.filepath=str((Path(a[1])/('grid-%d.png'%f)).resolve());bpy.ops.render.render(write_still=True)
else: bpy.ops.render.render(animation=True)
