import bpy,sys,math
from mathutils import Vector as V
from pathlib import Path
D=Path(__file__).resolve().parent
def gpu(sc):
    p=bpy.context.preferences.addons['cycles'].preferences
    for dev in ['OPTIX','CUDA']:
        try: p.compute_device_type=dev; p.refresh_devices()
        except TypeError: continue
        if any(d.type==dev for d in p.devices): break
    else: raise RuntimeError('No GPU')
    for d in p.devices: d.use=d.type==dev
    sc.render.engine='CYCLES'; sc.cycles.device='GPU'; sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPTIX' if dev=='OPTIX' else 'OPENIMAGEDENOISE'
    sc.cycles.denoising_use_gpu=True
    sc.render.threads_mode='FIXED'; sc.render.threads=2
    print('GPU ONLY',[(d.type,d.name) for d in p.devices if d.use],sc.cycles.denoiser,flush=True)
def view(sc,yaw,pitch,height,span):
    a,b=map(math.radians,(yaw,pitch)); v=V((-math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
    cam=sc.camera; cam.location=V((0,0,height))+v*2600
    cam.rotation_euler=v.to_track_quat('Z','Y').to_euler(); cam.data.ortho_scale=span
def setup(sc):
    gpu(sc); sc.cycles.samples=32; sc.cycles.max_bounces=5; sc.cycles.diffuse_bounces=2
    sc.world=bpy.data.worlds.new('Studio'); sc.world.use_nodes=True
    nt=sc.world.node_tree; bg=nt.nodes.get('Background')
    bg.inputs[0].default_value=(.71,.78,.9,1); bg.inputs[1].default_value=.45
    vis=nt.nodes.new('ShaderNodeLightPath'); mx=nt.nodes.new('ShaderNodeMixRGB')
    mx.inputs[1].default_value=(.46,.53,.66,1); mx.inputs[2].default_value=(2.7,2.92,3.18,1)
    nt.links.new(vis.outputs['Is Camera Ray'],mx.inputs[0]); nt.links.new(mx.outputs[0],bg.inputs[0])
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
    rig=bpy.data.collections.new('Studio'); sc.collection.children.link(rig)
    for name,pos,pow,w,h,tint in [('Softbox',(-600,-640,1090),10,650,800,(1,.91,.8)),('Ribbon',(770,-330,640),5,230,840,(.76,.86,1)),('Rim',(230,560,950),13,560,460,(.83,.93,1)),('Fill',(-510,280,300),2,260,620,(.62,.76,1))]:
        l=bpy.data.lights.new(name,'AREA'); l.energy=pow*7.6e5; l.shape='RECTANGLE'; l.size=w; l.size_y=h; l.color=tint
        o=bpy.data.objects.new(name,l); rig.objects.link(o); o.location=pos; o.rotation_euler=(V(pos)-V((0,0,270))).to_track_quat('Z','Y').to_euler()
    c=bpy.data.cameras.new('Orthographic'); c.type='ORTHO'; c.clip_end=6000
    sc.camera=bpy.data.objects.new('Camera',c); rig.objects.link(sc.camera); view(sc,31,10,301,730)
    sc.render.resolution_percentage=100; sc.render.resolution_x=sc.render.resolution_y=1200; sc.render.filepath='//render/'
def shoot():
    sc=bpy.context.scene; gpu(sc); r=sc.render; r.use_file_extension=True
    if 'movie' in sys.argv:
        # Reuse the exact saved hold / return poses, verified by inspection.py.
        import json, hashlib
        check=json.loads((D/'inspection.json').read_text(encoding='utf8'))
        assert check['identical_reverse_and_hold'] and check['blend_sha256']==hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
        assert not any(check['moving_pair_counts']) and not check['possible_containment']
        view(sc,32,12,315,826)
        cache=D/'.runtime'/'sequence'
        cache.mkdir(parents=True,exist_ok=True)
        r.resolution_x=r.resolution_y=800; sc.cycles.samples=8
        r.use_persistent_data=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'
        r.image_settings.compression=12
        r.filepath=str(cache/'pose-')
        for first,last in [(1,88),(91,110),(139,158)]:
            sc.frame_end=last; sc.frame_start=first
            bpy.ops.render.render(animation=True)
        sc.frame_start=1; sc.frame_end=271
        seq=sc.sequence_editor_create()
        def path(f): return cache/('pose-%04d.png'%check['source_frames'][f-1])
        assert all(path(f).is_file() for f in range(1,272))
        strip=seq.strips.new_image('Deployment',str(path(1)),1,1)
        for f in range(2,272): strip.elements.append(path(f).name)
        strip.frame_final_duration=271
        r.use_sequencer=True; r.use_persistent_data=False
        sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
        r.image_settings.media_type='VIDEO'; r.ffmpeg.format='MPEG4'; r.ffmpeg.codec='H264'; r.ffmpeg.constant_rate_factor='HIGH'
        r.filepath=str(D/'transform.mp4')
        bpy.ops.render.render(animation=True); return
    preview='preview' in sys.argv
    if preview: sc.cycles.samples=6; r.resolution_x=r.resolution_y=560
    for stage,frame,z,span in [('open',88,300,712),('core',1,174.7,426),('mid',44,310,820)]:
        sc.frame_set(frame)
        for angle,y,p in [('angle',31,29 if frame==1 else 12),('front',0,0),('rear',211,14),('top',0,90),('under',12,-63)]:
            if angle=='under' and frame!=88 or angle=='top' and frame!=1 or preview and angle!='angle': continue
            view(sc,y,p,z,span); r.filepath=str(D/(('test-' if preview else '')+stage+'-'+angle+'.png'))
            bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    shoot()
    if 'all' in sys.argv:
        sys.argv.append('movie')
        shoot()

