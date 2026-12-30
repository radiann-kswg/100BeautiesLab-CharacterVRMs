import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector as V
D=Path(bpy.data.filepath).parent
exec((D.parent/'studio.py').read_text('utf8'))
sc=bpy.context.scene
r=sc.render; gpu(sc)
guard=D.name.endswith('14')
mode=sys.argv[-1]
z,span=(1030,2330) if guard else (685,1640)
keeper=D.name.startswith('72IUS6')
if keeper:
    assert sc.cycles.denoiser=='OPTIX' and sc.cycles.denoising_use_gpu
    z,span=(700,2020) if D.name.endswith('64') else (720,2400)
r.use_persistent_data=True
if mode=='verify':
    path=D/'guard.mp4'
    clip=bpy.data.movieclips.load(str(path))
    out=dict(frames=clip.frame_duration,fps=clip.fps,size=list(clip.size),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    if keeper:out['encoder']='h264_nvenc'
    print('Decoded',out)
    assert out['frames']==96 and out['size']==[768,960] and abs(out['fps']-24)<.01
    sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
    r.resolution_x,r.resolution_y=768,960
    ed=sc.sequence_editor_create(); ed.strips.new_movie('Replay',str(path),1,1)
    r.use_sequencer=True
    for f in (1,51,96):
        sc.frame_set(f); r.filepath=str(D/('replay-%d.png'%f)); bpy.ops.render.render(write_still=True)
    (D/'media.json').write_text(json.dumps(out,indent=2))
elif mode=='movie' and keeper:
    import subprocess,os
    ff=os.environ.get('FFMPEG',str(D.parent/'.runtime'/'ffmpeg.exe'))
    temp=D/'frames'
    temp.mkdir(exist_ok=True)
    r.resolution_x,r.resolution_y=768,960
    r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; r.image_settings.compression=12
    sc.cycles.samples=12
    view(sc,21,9,z-18,1950 if D.name.endswith('64') else 2380)
    # Holds use exactly the same pose. Render each distinct time once.
    def path(f): return temp/('%04d.png'%f)
    for f in [1,*range(14,45),*range(61,90)]:
        sc.frame_set(f); r.filepath=str(path(f)); bpy.ops.render.render(write_still=True)
    for f in range(1,97):
        src=1 if f<=13 or f>=90 else 44 if 44<=f<=60 else f
        if src!=f:path(f).write_bytes(path(src).read_bytes())
    subprocess.run([ff,'-y','-hide_banner','-loglevel','error','-threads','2','-filter_threads','1',
        '-framerate','24','-start_number','1','-i',str(temp/'%04d.png'),'-frames:v','96',
        '-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','15','-b:v','0',
        '-pix_fmt','yuv420p','-movflags','+faststart',str(D/'guard.mp4')],check=True,
        creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
    print('Encoded with h264_nvenc',flush=True)
    for f in range(1,97):path(f).unlink()
    temp.rmdir()
elif mode=='movie':
    r.image_settings.media_type='VIDEO'; r.ffmpeg.format='MPEG4'; r.ffmpeg.codec='H264'; r.ffmpeg.constant_rate_factor='HIGH'
    r.filepath=str(D/'guard.mp4'); r.resolution_x,r.resolution_y=768,960
    sc.cycles.samples=10
    view(sc,29 if guard else 35,8 if guard else 12,z,span)
    if keeper: view(sc,24,10,z-22,1910 if D.name.endswith('64') else 2130)
    if not guard and not keeper: sc.camera.location.y-=105
    bpy.ops.render.render(animation=True)
else:
    quick=mode=='preview'
    r.resolution_x,r.resolution_y=(512,640) if quick else (1088,1360)
    sc.cycles.samples=6 if quick else 32
    for label,yaw,pitch,frame in [('angle',32,9,1),('front',0,0,1),('side',90,0,1),('rear',212,10,1),('protect',29,8,51)]:
        sc.frame_set(frame); view(sc,yaw,pitch,z,span)
        if not guard and not keeper: sc.camera.location.y-=160 if label=='side' else 94
        r.filepath=str(D/(('test-' if quick else '')+label+'.png'))
        bpy.ops.render.render(write_still=True)

