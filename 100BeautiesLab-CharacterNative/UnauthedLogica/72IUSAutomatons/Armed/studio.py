import bpy,sys,math
from mathutils import Vector as V
from pathlib import Path

def gpu(sc):
    p=bpy.context.preferences.addons['cycles'].preferences
    strict=Path.cwd().name in ('72IUS6264','72IUS62256')
    for dev in (['OPTIX'] if strict else ['OPTIX','CUDA']):
        try: p.compute_device_type=dev; p.refresh_devices()
        except TypeError: continue
        if any(d.type==dev for d in p.devices): break
    else: raise RuntimeError('No GPU')
    for d in p.devices: d.use=d.type==dev
    sc.render.engine='CYCLES'; sc.cycles.device='GPU'; sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPTIX' if dev=='OPTIX' else 'OPENIMAGEDENOISE'
    sc.cycles.denoising_use_gpu=True
    if strict:assert dev=='OPTIX' and sc.cycles.denoising_use_gpu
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
