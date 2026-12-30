"""GPU bottom view of the common chassis. Title and live plot use the inspected matrices."""
from pathlib import Path
import sys,bpy,hashlib,json,math
D=Path(__file__).parent.resolve()
sys.dont_write_bytecode=True
sys.path.insert(0,str(D))
from studio import gpu
s=bpy.context.scene
gpu(s)
r=s.render
out=D/'.runtime'/'turn'
out.mkdir(parents=True,exist_ok=True)
reports=[]
for folder in (D,D.parent/'72IUS62256'):
    report=json.loads((folder/'inspection.json').read_text(encoding='utf8'))
    assert hashlib.sha256((folder/(folder.name+'.blend')).read_bytes()).hexdigest()==report['blend_sha256']
    assert not any(report['moving_pair_counts']) and not report['possible_containment']
    reports.append(report)
assert reports[0]['steering']==reports[1]['steering']
frames=reports[0]['steering']['frames']
if 'bottom' in sys.argv:
    # Looking up from -Z, +X right and -Y up.
    s.camera.location=(0,0,-2100)
    s.camera.rotation_euler=(math.pi,0,0)
    s.camera.data.ortho_scale=354
    r.resolution_x=r.resolution_y=720
    s.cycles.samples=12; r.use_persistent_data=True
    for x,y,power,size in [(-270,-140,4.3,300),(240,120,2.6,210)]:
        light=bpy.data.lights.new('Underlight','AREA')
        light.size=size; light.energy=power*7.6e5
        lamp=bpy.data.objects.new('Underlight',light); s.collection.objects.link(lamp)
        lamp.location=(x,y,-390)
        lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
    r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'
    r.filepath=str(out/'bottom-')
    for a,b in [(88,88),(91,110),(139,158)]:
        s.frame_end=b; s.frame_start=a
        bpy.ops.render.render(animation=True)
else:
    r.resolution_x=1280; r.resolution_y=720
    s.frame_start=1; s.frame_end=len(frames)
    s.view_settings.view_transform='Standard'; s.view_settings.look='None'
    seq=s.sequence_editor_create()
    def path(row): return out/('view-%04d.png'%row['source'])
    assert all(path(f).is_file() for f in frames)
    st=seq.strips.new_image('Counter-phase',str(path(frames[0])),1,1)
    for f in frames[1:]: st.elements.append(path(f).name)
    st.frame_final_duration=len(frames)
    r.use_sequencer=True
    r.image_settings.media_type='VIDEO'; r.ffmpeg.format='MPEG4'; r.ffmpeg.codec='H264'; r.ffmpeg.constant_rate_factor='HIGH'
    movie=D.parent/'steering.mp4'
    r.filepath=str(movie)
    bpy.ops.render.render(animation=True)
    clip=bpy.data.movieclips.load(str(movie))
    assert list(clip.size)==[1280,720] and clip.frame_duration==97 and clip.fps==24
    meta=dict(sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),size=list(clip.size),fps=clip.fps,frames=clip.frame_duration,blend_hashes=[q['blend_sha256'] for q in reports],source='72IUS6264',motion=reports[0]['steering'])
    (D.parent/'steering.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    s.sequence_editor_clear()
    seq=s.sequence_editor_create()
    seq.strips.new_movie('Readback',str(movie),1,1)
    r.image_settings.media_type='IMAGE'; r.image_settings.file_format='PNG'
    for f in [1,13,23,49,71,97]:
        s.frame_set(f); r.filepath=str(out/('decoded-%03d.png'%f))
        bpy.ops.render.render(write_still=True)