# GPU render on the PC:  blender -b --factory-startup -P gpu.py -- <job.json>
# job: {"items":[{"src":blend,"tag":"a","frames":[..],"views":[[dx,dy,dz,scale,cz],..]}],"res":900,"spp":32,"out":"x.zip"}
import bpy,sys,json,os,time,zipfile
from mathutils import Vector
J=json.load(open(sys.argv[sys.argv.index('--')+1],encoding='utf-8'));base=os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--')+1]));t0=time.time()
cp=bpy.context.preferences.addons['cycles'].preferences;dev=None
for k in('OPTIX','CUDA'):
    try: cp.compute_device_type=k;cp.get_devices()
    except Exception as e: continue
    g=[d for d in cp.devices if d.type==k]
    if g:
        for d in cp.devices: d.use=d.type==k
        dev=k,[d.name for d in g];break
print('GPU',dev,flush=True)
tmp=os.path.join(base,'f');os.makedirs(tmp,exist_ok=True);z=zipfile.ZipFile(os.path.join(base,J['out']),'w',zipfile.ZIP_STORED);n=0
for it in J['items']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(base,it['src']));s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='GPU' if dev else 'CPU';s.cycles.samples=J.get('spp',32);s.cycles.use_denoising=True
    try: s.cycles.denoiser='OPTIX' if dev and dev[0]=='OPTIX' else 'OPENIMAGEDENOISE'
    except Exception: pass
    s.render.resolution_x=s.render.resolution_y=J.get('res',900);s.render.resolution_percentage=100;s.render.use_persistent_data=True;s.cycles.max_bounces=5;s.render.film_transparent=False;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92
    w=s.world or bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.75,.77,.8,1);bg.inputs[1].default_value=1.
    cd=bpy.data.cameras.new('c');cd.type='ORTHO';cam=bpy.data.objects.new('c',cd);s.collection.objects.link(cam);s.camera=cam
    for f in it['frames']:
        s.frame_set(f)
        for j,v in enumerate(it['views']):
            d=Vector(v[:3]).normalized();t=Vector((0,0,v[4]));cam.location=t+d*5;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=v[3];nm='%s-%d-%d.jpg'%(it['tag'],f,j);p=os.path.join(tmp,nm);s.render.filepath=p;bpy.ops.render.render(write_still=True);z.write(p,nm);os.remove(p);n+=1
    print('item',it['tag'],n,round(time.time()-t0,1),flush=True)
z.close();print('DONE',n,'images',round(time.time()-t0,1),'s',flush=True)
