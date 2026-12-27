"""撮ったコマを H.264 にまとめ、読み戻して確かめる。最後の姿は 1.5 秒止める。
blender -b --factory-startup --python-exit-code 1 -P movie.py -- <コマの頭（..._film_ まで）> <出力 mp4>"""
import bpy,sys,glob
from pathlib import Path
head,out=sys.argv[sys.argv.index('--')+1:];out=str(Path(out).resolve())
fr=[Path(p).resolve() for p in sorted(glob.glob(glob.escape(head)+'*.png'))]
assert len(fr)>300 and int(fr[-1].stem[-3:])==len(fr) and all(p.stat().st_size>4096 for p in fr)
s=bpy.context.scene;n=len(fr)+36;s.frame_start=1;s.frame_end=n;s.render.fps=24;s.render.fps_base=1
s.render.resolution_x=1280;s.render.resolution_y=800;s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
a=s.sequence_editor_create().strips.new_image('dock',str(fr[0]),1,1)
for p in fr[1:]+[fr[-1]]*36:a.elements.append(p.name)
a.frame_final_duration=n
i=s.render.image_settings;i.media_type='VIDEO';i.file_format='FFMPEG';f=s.render.ffmpeg;f.format='MPEG4';f.codec='H264';f.constant_rate_factor='HIGH'
s.render.filepath=out;bpy.ops.render.render(animation=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
r=bpy.context.scene.sequence_editor_create().strips.new_movie('check',out,1,1)
print('READBACK',r.frame_duration,r.fps);assert r.frame_duration==n and abs(r.fps-24)<.001
