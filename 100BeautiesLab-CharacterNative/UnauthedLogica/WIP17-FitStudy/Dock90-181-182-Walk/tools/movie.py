"""Pack the OptiX frames with Blender 5.3's bundled H.264 encoder."""
import bpy
from pathlib import Path
here=Path(__file__).resolve().parent.parent
src=Path.cwd()/'.cache/dock90walk'
frames=[src/f'xaction_{i:03}.png' for i in range(1,302)]
assert all(p.is_file() and p.stat().st_size>4096 for p in frames)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.frame_start=1;s.frame_end=len(frames);s.render.fps=24;s.render.fps_base=1
s.render.resolution_x=1280;s.render.resolution_y=800;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard'
seq=s.sequence_editor_create()
a=seq.strips.new_image('Dock 90',str(frames[0]),1,1)
for p in frames[1:]:a.elements.append(p.name)
a.frame_final_duration=len(frames)
s.render.image_settings.media_type='VIDEO'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4'
s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath=str(here/'7274IS181-182-Dock90.mp4')
bpy.ops.render.render(animation=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
r=bpy.context.scene.sequence_editor_create().strips.new_movie('check',str(here/'7274IS181-182-Dock90.mp4'),1,1)
print('READBACK',r.frame_duration,r.fps)
assert r.frame_duration==301 and abs(r.fps-24)<.001
