"""OptiX/CUDA close-ups directly from the reloaded packet with the closed normal installed."""
import bpy, numpy as np
from mathutils import Vector,Matrix
from vrm_io import dump,sha

def shoot(d,r,pose,skin,n,normal):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    cfg=bpy.context.preferences.addons['cycles'].preferences
    for api in ('OPTIX','CUDA'):
        try:cfg.compute_device_type=api;cfg.refresh_devices()
        except TypeError:continue
        if any(dev.type==api for dev in cfg.devices):break
    else:raise RuntimeError('GPU unavailable')
    for dev in cfg.devices:dev.use=dev.type==api
    devs=[dev.name for dev in cfg.devices if dev.use]
    sc.render.engine='CYCLES';sc.cycles.device='GPU';sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPTIX' if api=='OPTIX' else 'OPENIMAGEDENOISE'
    sc.cycles.denoising_use_gpu=True
    sc.render.threads_mode='FIXED';sc.render.threads=1
    sc.cycles.samples=8;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2
    sc.render.resolution_x=840;sc.render.resolution_y=660;sc.render.resolution_percentage=100
    sc.render.image_settings.color_mode='RGB';sc.render.image_settings.file_format='PNG'
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.55,.67,.88,1);bg.inputs[1].default_value=.61
    print('GPU renderer',api,devs,sc.cycles.denoiser,flush=True)
    def obj(label,data):
        o=bpy.data.objects.new(label,data);sc.collection.objects.link(o);return o
    def install(rig):
        mats=[]
        for m in rig.g['materials']:
            a=bpy.data.materials.new(m['name']);a.use_nodes=True
            p=a.node_tree.nodes.get('Principled BSDF').inputs;src=m['pbrMetallicRoughness']
            p['Base Color'].default_value=src['baseColorFactor']
            p['Metallic'].default_value=src['metallicFactor']
            p['Roughness'].default_value=src['roughnessFactor']
            p['Emission Color'].default_value=(*m['emissiveFactor'],1)
            p['Emission Strength'].default_value=m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)
            mats.append(a)
        parts={}
        for i,label in enumerate(rig.labels):
            me=bpy.data.meshes.new(label)
            v=rig.xyz[i];f=rig.tri[i]
            me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f').ravel())
            me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel())
            me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
            ids=[];normals=[]
            for j,(_,tri,ns,mi,_) in enumerate(rig.parts[label]):
                me.materials.append(mats[mi]);ids.extend([j]*len(tri));normals.append(ns)
            me.polygons.foreach_set('material_index',np.array(ids,'i'))
            me.update();me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
            me.normals_split_custom_set_from_vertices(np.vstack(normals).tolist())
            parts[obj(label,me)]=rig.keys[i]
        return parts
    shell=install(r)
    socket=r.names.index('DockSocket')
    center=Vector((0,d.y0+d.travel*.37,d.seat+157))
    for location,power,size,tint in [((-610,1190,810),25,820,(1,.94,.87)),((1090,475,470),16,680,(.7,.84,1)),((160,-550,1030),32,570,(.87,.93,1)),((0,1080,-90),6,420,(.75,.81,1))]:
        light=bpy.data.lights.new('Panel','AREA');light.energy=power*1e6;light.size=size;light.color=tint
        o=obj('Panel',light);o.location=center+Vector(location);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.cameras.new('Dock');cam.type='ORTHO';cam.clip_end=6000;sc.camera=obj('Camera',cam)
    cam.ortho_scale=1030 if d.guard else 1240
    direction=Vector((-.51,1,.26)).normalized()
    sc.camera.location=center+direction*3000;sc.camera.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    log=dict(device=api,gpu=devs,denoiser=sc.cycles.denoiser,normal=sha(d.closed),armed=sha(d.vrm),
             loaded=sha(next((d.out/'WithCore').glob('*.vrm'))),views={})
    for f in (1,33,63,88,205):
        for o,k in shell.items():o.matrix_world=Matrix(skin[f-1,k])
        # The loaded packet already includes the unscaled F1 mesh.
        path=d.out/('F%03d.png'%f)
        sc.render.filepath=str(path)
        sc.cycles.seed=0
        bpy.ops.render.render(write_still=True)
        log['views'][path.name]=sha(path)
        # Hash decoded pixels separately from PNG metadata for the endpoint comparison.
        import hashlib
        saved=bpy.data.images.load(str(path),check_existing=False)
        pixels=np.empty(len(saved.pixels),'f');saved.pixels.foreach_get(pixels)
        bpy.data.images.remove(saved)
        assert pixels[0::4].std()>.01 and np.isfinite(pixels).all()
        log.setdefault('pixels',{})[path.name]=hashlib.sha256(pixels.tobytes()).hexdigest()
    dump(d.out/'views.json',log,True)
