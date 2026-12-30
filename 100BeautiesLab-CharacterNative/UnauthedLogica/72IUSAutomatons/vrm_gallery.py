"""Reconstruct inspection views from the eight saved VRMs and their matching tracks."""
import sys, math, os, subprocess, itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_rig import *
from mathutils import Vector

tmp=REPO/'.cache/72ius-dock-r02'
tmp.mkdir(exist_ok=True)
ff=REPO/'.cache/72ius-vrm-r01/ffmpeg.exe'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
r=s.render
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.refresh_devices()
for dev in p.devices:dev.use=dev.type=='OPTIX'
devices=[x.name for x in p.devices if x.use];assert devices
r.engine='CYCLES';s.cycles.device='GPU';s.cycles.use_denoising=True
s.cycles.denoiser='OPTIX';s.cycles.denoising_use_gpu=True
s.cycles.samples=6;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1
r.threads_mode='FIXED';r.threads=2;r.use_persistent_data=True
print('OPTIX',devices,'GPU denoise',s.cycles.denoising_use_gpu,flush=True)
r.resolution_percentage=100;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.compression=10
s.world=bpy.data.worlds.new('Gallery');s.world.use_nodes=True
nt=s.world.node_tree;bg=nt.nodes.get('Background')
vis=nt.nodes.new('ShaderNodeLightPath');mx=nt.nodes.new('ShaderNodeMixRGB')
mx.inputs[1].default_value=(.48,.55,.69,1);mx.inputs[2].default_value=(1.68,1.82,2.02,1)
nt.links.new(vis.outputs['Is Camera Ray'],mx.inputs[0]);nt.links.new(mx.outputs[0],bg.inputs[0])
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
def obj(n,data):
    o=bpy.data.objects.new(n,data);s.collection.objects.link(o);return o
cam=bpy.data.cameras.new('Camera');cam.type='ORTHO';cam.ortho_scale=4
s.camera=obj('Camera',cam);s.camera.location=(0,-8,0);s.camera.rotation_euler=(math.pi/2,0,0)
for i,(pt,energy,col) in enumerate([((-2,-3,3),230,(1,.92,.84)),((2,-2,1),110,(.75,.88,1)),((0,2,3),300,(.85,.9,1))]):
    l=bpy.data.lights.new('Box','AREA');l.energy=energy;l.size=4;l.color=col
    o=obj('Box',l);o.location=pt;o.rotation_euler=Vector(pt).to_track_quat('Z','Y').to_euler()
def material(m):
    mat=bpy.data.materials.new(m['name']);mat.use_nodes=True
    inp=mat.node_tree.nodes.get('Principled BSDF').inputs;pbr=m['pbrMetallicRoughness']
    inp['Base Color'].default_value=pbr['baseColorFactor']
    inp['Metallic'].default_value=pbr['metallicFactor'];inp['Roughness'].default_value=pbr['roughnessFactor']
    inp['Emission Color'].default_value=(*m['emissiveFactor'],1)
    inp['Emission Strength'].default_value=m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)
    return mat
def emission(name,c):
    mt=bpy.data.materials.new(name);mt.use_nodes=True;nt=mt.node_tree
    e=nt.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*c,1)
    nt.links.new(e.outputs[0],nt.nodes.get('Material Output').inputs[0]);return mt
ink=emission('Navy',(.017,.042,.105));red=emission('Red',(.57,.018,.022))
def caption(t,x,z,size,mt):
    c=bpy.data.curves.new('Label','FONT');c.body=t;c.size=size;c.align_x='CENTER';c.align_y='CENTER'
    o=obj(t,c);o.location=(x,-2,z);o.rotation_euler=(math.pi/2,0,0);c.materials.append(mt);o.visible_shadow=False
    return o
def mesh_for(parts,mats):
    me=bpy.data.meshes.new('Rigid');vs=[];ns=[];fs=[];ids=[];count=0
    for v,n,f,mi,slot in parts:
        vs.append(v@AX);ns.append(n@AX);fs.append(f+count);ids.extend([mi]*len(f));count+=len(v)
    v=np.vstack(vs);f=np.vstack(fs)
    me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f').ravel())
    me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.astype('i').ravel())
    me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(ids,'i'));me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    me.normals_split_custom_set_from_vertices(np.vstack(ns).tolist())
    return obj('Rigid',me),np.array(list(itertools.product(*zip(v.min(0),v.max(0)))))
def rotation(yaw,pitch):
    return np.array(Matrix.Rotation(math.radians(pitch),4,'X')@Matrix.Rotation(math.radians(yaw),4,'Z'))
class View:
    def __init__(self,num,armed,col):
        rig=Rig(num,armed)
        self.num=num
        self.rig=rig
        mats=[material(m) for m in rig.g['materials']]
        pieces=defaultdict(list)
        for name,parts in rig.geom.items():pieces[rig.joints[name]].extend(parts)
        self.bones=list(pieces)
        self.objects,box=zip(*(mesh_for(parts,mats) for parts in pieces.values()))
        self.box=np.concatenate([np.array(box),np.ones((len(box),8,1))],axis=2)
        ax=np.eye(4);ax[:3,:3]=AX
        self.pose=ax.T@rig.skin[:,self.bones]@ax
        if armed:
            self.pose=ax.T@(rig.clips['cycle']@rig.ibm)[:,self.bones]@ax
            self.tray=ax.T@(rig.clips['tray']@rig.ibm)[:,self.bones]@ax
            self.socket=ax.T@rig.clips['tray'][:,rig.names.index('DockSocket')]@ax
        self.x=col-1.5;self.z=-.5 if armed else .5
        self.armed=armed
        self.label=caption(num,self.x,self.z-.428,.062,ink)
        self.fit(24 if armed else 31,9 if armed else 14)
    def fit(self,yaw,pitch):
        self.project=rotation(yaw,pitch)@self.pose
        bounds=self.project@self.box.transpose(0,2,1)
        low=bounds.min((0,1,3));high=bounds.max((0,1,3))
        scale=min(.946/(high[0]-low[0]),.825/(high[2]-low[2]))
        m=np.diag([scale,scale,scale,1.]);m[:3,3]=[self.x-scale*(low[0]+high[0])/2,0,self.z+.041-scale*(low[2]+high[2])/2]
        self.matrices=m@self.project
    def set(self,f):
        if self.armed:k=max(0,min(95,f-88))
        elif len(self.pose)==205:k=min(f-1,87,271-f)
        else:k=f-1
        for o,m in zip(self.objects,self.matrices[k]):o.matrix_world=Matrix(m.tolist())
def sheets():
    # Two independent views of the saved VRMs. Fit against the actual posed vertices.
    panels=[]
    for row in (0,1):
        for col,num in enumerate(HEIGHT):
            view=View(num,False,col)
            view.z=.5-row
            view.label.location.z=view.z-.436
            parts=[]
            for ob in view.objects:
                parts.append(vec(ob.data.vertices,'co',3).astype(float))
            panels.append((view,parts,row,num))
    for sheet in ('top','normal'):
        for view,parts,row,num in panels:
            if row==0 and sheet=='top':
                frame,yaw,pitch=1,0,90
            elif row==1 and sheet=='normal':
                frame,yaw,pitch=88,195,20
            else:
                frame,yaw,pitch=88,14,(31 if num=='8216' else 12)
            xf=rotation(yaw,pitch)@view.pose[frame-1]
            pts=np.vstack([vs@m[:3,:3].T+m[:3,3] for vs,m in zip(parts,xf)])
            lo,hi=pts.min(0),pts.max(0)
            scale=min(.925/(hi[0]-lo[0]),.811/(hi[2]-lo[2]))
            m=np.diag([scale,scale,scale,1.])
            m[:3,3]=[view.x,0,view.z+.043]-scale*(lo+hi)/2
            for ob,mat in zip(view.objects,m@xf):
                ob.matrix_world=Matrix(mat.tolist())
            view.label.data.body=num+'   /   '+('CORE' if frame==1 else 'REAR' if yaw>180 else 'NORMAL')
            view.label.data.size=.047
        r.resolution_x=3200;r.resolution_y=1600;s.cycles.samples=28
        r.filepath=str(ROOT/('vrm-'+sheet+'.png'))
        bpy.ops.render.render(write_still=True)
    for view,_,_,_ in panels:
        for ob in (*view.objects,view.label):
            bpy.data.objects.remove(ob,do_unlink=True)

if 'normal-sheets' in sys.argv:sheets()
views=[View(num,a,i) for a in (False,True) for i,num in enumerate(HEIGHT)]
def render(path,f,width,samples):
    for v in views:v.set(f)
    r.resolution_x=width;r.resolution_y=width//2;s.cycles.samples=samples
    r.filepath=str(path);bpy.ops.render.render(write_still=True)
for name,frame in ([] if 'movie-only' in sys.argv or 'dock' in sys.argv else [('core',1),('open',88),('guard',138)]):
    if name=='core':
        for v in views[:4]:v.fit(0,78)
    elif name=='open':
        for v in views[:4]:v.fit(31,14)
    render(ROOT/('vrm-'+name+'.png'),frame,2400,20)
for v in views:v.fit(197,10)
if 'movie-only' not in sys.argv and 'dock' not in sys.argv:render(ROOT/'vrm-rear.png',88,2400,20)
for v in views:v.fit(24 if v.armed else 31,9 if v.armed else 14)
def crop(view,row):
    # Clip the close-up to its cell without altering the mesh or its shadows.
    mats={}
    for ob in view.objects:
        for slot in ob.material_slots:
            original=slot.material
            if original not in mats:
                mt=mats[original]=original.copy()
                nt=mt.node_tree
                def node(t):return nt.nodes.new('ShaderNode'+t)
                def mathnode(op,a,b):
                    n=node('Math');n.operation=op
                    for i,x in enumerate([a,b]):
                        if isinstance(x,float):n.inputs[i].default_value=x
                        else:nt.links.new(x,n.inputs[i])
                    return n.outputs[0]
                pos=node('SeparateXYZ')
                nt.links.new(node('NewGeometry').outputs['Position'],pos.inputs[0])
                def outside(p,c,w):
                    return mathnode('GREATER_THAN',mathnode('ABSOLUTE',mathnode('SUBTRACT',p,c),0.),w)
                mask=mathnode('MAXIMUM',outside(pos.outputs[0],view.x,.482),outside(pos.outputs[2],row+.045,.415))
                mix=node('MixShader')
                nt.links.new(mask,mix.inputs[0])
                nt.links.new(nt.nodes.get('Principled BSDF').outputs[0],mix.inputs[1])
                nt.links.new(node('BsdfTransparent').outputs[0],mix.inputs[2])
                nt.links.new(mix.outputs[0],nt.nodes.get('Material Output').inputs[0])
            slot.link='OBJECT';slot.material=mats[original]

def place(normal,armed,f,row,detail=True,caption_text=''):
    k=f-1
    # Apply one camera transform to both models, with the F1 passenger at its socket.
    focus=(armed.socket[0,:3,3]+armed.socket[102,:3,3])/2+[0,0,.20]
    if detail:
        scale=.89
        yaw,pitch=(214,24) if armed.num.startswith('6') else (211,22)
    else:
        scale={'8214':.355,'8216':.49,'6264':.47,'62256':.47}[armed.num]
        focus=np.array([0.,.10,HEIGHT[armed.num][1]/2000])
        yaw,pitch=201,12
    m=np.diag([scale,scale,scale,1.])@rotation(yaw,pitch)
    m[:3,3]=[armed.x,0,row+.047]-m[:3,:3]@focus
    for v,matrices in [(armed,m@armed.tray[k]),(normal,m@armed.socket[k]@normal.pose[0])]:
        for ob,mat in zip(v.objects,matrices):ob.matrix_world=Matrix(mat.tolist())
    normal.label.hide_render=True
    armed.label.data.body=armed.num+'   /   '+caption_text
    armed.label.location=(armed.x,-3,row-.44);armed.label.data.size=.041

def dock_views():
    # Separate view layers spatially by rendering the single row at each time.
    original=[[(slot.link,slot.material) for slot in ob.material_slots] for v in views for ob in v.objects]
    for v in views:crop(v,0.)
    s.cycles.transparent_max_bounces=64
    for name in ('opening','out'):
        for n,a in zip(views[:4],views[4:]):
            f=103 if name=='out' else 23 if a.num.startswith('6') else 19
            place(n,a,f,0,True,name.upper()+'   /   F%03d'%f)
        r.resolution_x=3200;r.resolution_y=800;s.cycles.samples=32
        r.filepath=str(tmp/(name+'.png'));bpy.ops.render.render(write_still=True)
    for ob,slots in zip((ob for v in views for ob in v.objects),original):
        for slot,(link,material) in zip(ob.material_slots,slots):slot.link=link;slot.material=material
    for n,a in zip(views[:4],views[4:]):
        n.label.hide_render=False
        a.label.data.body=a.num;a.label.location=(a.x,-2,a.z-.428);a.label.data.size=.062
if 'movie-only' not in sys.argv:dock_views()
if 'still' in sys.argv or 'dock' in sys.argv:sys.exit(0)
def png(f):return tmp/('vrm%03d.png'%f)
for f in range(1,185):
    render(png(f),f,1600,5)
    if f%10==0:print('MOVIE',f,flush=True)
for f in range(185,272):png(f).write_bytes(png(272-f).read_bytes())
copies=[]
for v in views:
    import copy
    other=copy.copy(v)
    def duplicate(o):
        ob=o.copy();s.collection.objects.link(ob);return ob
    other.objects=[duplicate(ob) for ob in v.objects]
    other.label=duplicate(v.label);other.label.data=v.label.data.copy()
    copies.append(other)
s.cycles.transparent_max_bounces=64
for v in copies:crop(v,-.5)
for f in range(1,104):
    for i in range(4):
        place(views[i],views[i+4],f,.5,False,'REAR')
        place(copies[i],copies[i+4],f,-.5,True,'TRAY')
    r.resolution_x=1600;r.resolution_y=800;s.cycles.samples=6
    r.filepath=str(png(271+f));bpy.ops.render.render(write_still=True)
    if f%10==0:print('TRAY',f,flush=True)
for f in range(104,206):png(271+f).write_bytes(png(271+206-f).read_bytes())
video=ROOT/'vrm-cycle.mp4'
subprocess.run([str(ff),'-nostdin','-hide_banner','-loglevel','error','-y','-threads','2','-filter_threads','1','-framerate','24','-start_number','1','-i',str(tmp/'vrm%03d.png'),'-frames:v','476','-an','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','15','-b:v','0','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
clip=bpy.data.movieclips.load(str(video))
assert clip.frame_duration==476 and abs(clip.fps-24)<.001 and tuple(clip.size)==(1600,800)
print('NVENC verified',clip.frame_duration,clip.fps,tuple(clip.size),sha(video),flush=True)

