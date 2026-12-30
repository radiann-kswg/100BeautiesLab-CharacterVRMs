import bpy,sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from studio import gpu
s=bpy.context.scene
gpu(s); r=s.render
s.view_settings.view_transform='Standard'; s.view_settings.look='None'
r.fps=24; r.resolution_x=r.resolution_y=800; r.resolution_percentage=100
e=s.sequence_editor_create(); m=e.strips.new_movie('Readback',str(D/'transform.mp4'),1,1)
r.use_sequencer=True
for f in [1,27,57,110,158,271]:
    s.frame_set(f); r.filepath=str(D/('readback%d.png'%f))
    bpy.ops.render.render(write_still=True)

