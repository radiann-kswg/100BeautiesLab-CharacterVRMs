"""72TS body dock approval studies. Headless Blender 5, Cycles GPU."""
import bpy,bmesh,sys,json,math
print('Blender',bpy.app.version_string,flush=True)
assert bpy.app.version>=(4,2,0)
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from math import sin,cos,radians,pi,sqrt
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'72TS-ArmoredVRM-r07'))
import h_rig as h
out=Path(sys.argv[sys.argv.index('--')+1])
preview=sys.argv[sys.argv.index('--')+2]=='preview'
scene=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX','CUDA'):
    try:prefs.compute_device_type=kind;prefs.get_devices()
    except TypeError:continue
    for dev in prefs.devices:dev.use=dev.type==kind and '5060' in dev.name
    if any(x.use for x in prefs.devices):break
else:raise RuntimeError('GPU unavailable')
print('GPU ONLY',[(x.name,x.type) for x in prefs.devices if x.use],flush=True)
scene.render.engine='CYCLES'
cy=scene.cycles
cy.device='GPU';cy.use_denoising=True;cy.denoiser='OPTIX' if kind=='OPTIX' else 'OPENIMAGEDENOISE'
if hasattr(cy,'denoising_use_gpu'):cy.denoising_use_gpu=True
cy.samples=12 if preview else 28
cy.max_bounces=5;cy.diffuse_bounces=2;cy.glossy_bounces=3
cy.sample_clamp_indirect=4
scene.render.threads_mode='FIXED';scene.render.threads=1
scene.render.resolution_percentage=100
scene.render.resolution_x,scene.render.resolution_y=((1200,1000) if preview else (1680,1400))
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - High Contrast'
scene.view_settings.exposure=-.62
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.80,.86,.98,1);bg.inputs[1].default_value=.58
white='IS TS White';silver='IS TS Silver';black='IS TS dark alloy';trim='IS TS satin alloy'
gold='IS TS Gold bright';red='IS TS Red';pink='IS TS Sakura'

def material(name,rgb,metal=.25,rough=.32,lit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*rgb,1)
    sh.inputs['Metallic'].default_value=metal
    sh.inputs['Roughness'].default_value=rough
    if lit:
        sh.inputs['Emission Color'].default_value=(*rgb,1)
        sh.inputs['Emission Strength'].default_value=lit
    mats[name]=m
    return m

def obj(name,data):
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
    return o

def mesh(name,mat,points,faces,bevel=0,uv=None,weld=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(points)*.001).tolist(),[],faces)
    me.update()
    if weld:
        bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00000016)
        bm.to_mesh(me);bm.free();me.update()
    if uv is not None:
        layer=me.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv',np.ascontiguousarray(uv,dtype='f').ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    me.set_sharp_from_angle(angle=radians(33))
    o=obj(name,me);o.data.materials.append(mats[mat])
    if bevel:
        mod=o.modifiers.new('Machined edge','BEVEL');mod.width=bevel*.001;mod.segments=3
        mod.harden_normals=True;mod.limit_method='ANGLE'
        o.modifiers.new('Finish','WEIGHTED_NORMAL')
    return o

def box(name,mat,c,size,bev=0,rot=None):
    p=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*size*.5
    if rot is not None:p=p@np.array(rot).T
    return mesh(name,mat,p+c,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],bev)

def studio():
    material('Studio white',(.91,.925,.96),0,.71,.25)
    box('Ground','Studio white',(0,0,-20),(90000,90000,40))
    material('Backdrop',(.90,.925,.975),0,.88,1.25)
    box('Backdrop','Backdrop',(0,-3500,7500),(40000,100,24000))
    def light(at,size,power,tint,focus):
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power;data.shape='DISK';data.size=size;data.color=tint
        l=obj('Softbox',data);l.location=at
        l.rotation_euler=(Vector(focus)-l.location).to_track_quat('-Z','Y').to_euler()
    light((2.1,2.3,3.45),2.5,188,(1.,.92,.87),(0,0,.56))
    light((-2.7,1.25,1.8),2.3,113,(.81,.89,1.),(0,0,.48))
    light((0,-2.3,2.7),1.8,185,(.92,.95,1.),(0,0,.72))
    light((.1,1.5,.46),1.25,12,(1.,.96,.91),(0,0,.58))
    light((.04,.32,H*.001),.20,.47,(1.,.91,.80),(0,0,H*.001))
    cam=obj('Detail camera',bpy.data.cameras.new('Dock'))
    scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=60

def pose():
    cam=scene.camera
    if j==7:
        aim=(0,.13,H*.001);view=(.18,1,.08);size=.90
    elif k=='4060':
        aim=(0,.18,.59) if j==8 else (0,.54,.28)
        view=(.95,1,.55) if j==8 else (1,.8,.45)
        size=1.97 if j==8 else 1.23
    elif k=='4030':
        aim=(0,0,.667 if j==8 else .39)
        view=(-.155,1,.14) if j==8 else (.055,1,.068)
        size=1.92 if j==8 else 1.22
    else:
        aim=(-.04,.085,.705 if j==8 else .456)
        view=(-.69,1,.43) if j==8 else (-.49,1,.19)
        size=2.29 if j==8 else 1.67
    cam.data.ortho_scale=size
    cam.location=Vector(aim)+Vector(view).normalized()*4
    cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()


source=Path(sys.argv[sys.argv.index('--')+3])
scene.render.fps=24
scene.frame_start=0
scene.frame_end=600
for k in ('4030','4052','4060'):
    src=source/k/'dock.glb'
    if not src.exists():continue
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    scene.frame_set(0)
    mats={}
    H=h.unpack(src)[0]['nodes'][0]['translation'][1]*1000
    bpy.ops.import_scene.gltf(filepath=str(src),import_shading='NORMALS')
    studio()
    dest=out/k
    dest.mkdir(exist_ok=True)
    for j,f in [(7,0),(8,dict(zip(('4030','4052','4060'),(146,163,228)))[k]),(9,300)]:
        scene.frame_set(f)
        pose()
        bpy.context.view_layer.update()
        pos=list(bpy.data.objects['Transfer__Core'].matrix_world.translation)
        if j==9:assert abs(pos[2]-.175)<.001,pos
        print('POSE',k,j,f,pos,flush=True)
        scene.render.filepath=str(dest/f'{j:02d}.png')
        bpy.ops.render.render(write_still=True)
    (dest/'render.json').write_text(json.dumps(dict(glb=h.sha(src),gpu=kind,denoise=cy.denoiser,samples=cy.samples,blender=bpy.app.version_string)))
print('DOCK COMPLETE',flush=True)
