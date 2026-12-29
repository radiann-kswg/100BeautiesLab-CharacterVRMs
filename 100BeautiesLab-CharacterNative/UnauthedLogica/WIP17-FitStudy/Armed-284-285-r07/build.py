"""Two standalone R07 mechanism WIPs. Blender -b --factory-startup --offline-mode -t 2 --python-exit-code 1 -P build.py -- <GeneratorsAI>"""
import ast,sys,json,struct,hashlib,runpy
from collections import defaultdict
from pathlib import Path
from math import radians
import bpy
import numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q

sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent
root=Path(sys.argv[-1]).resolve()
sys.argv=sys.argv[:sys.argv.index('--')+1]  # import geometry only, never run the upstream render loop
cache=root/'.cache/new28'
ref=root/'docs/7274-rough28/armed/r07/measurements.json'
inputs=json.loads(ref.read_text('utf8'))
if not bpy.app.background or bpy.data.filepath:
    raise SystemExit('Run in background with --factory-startup')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f in ('armed.py','rough.py','dress.py'):
    assert sha(cache/f)==inputs['sources'][f],f
# Reuse the Armed-27 writer without executing its unit-specific source configuration.
writer=home.parent/'Armed-27/Tools/export.py'
corefile=home.parent/'Armed-27/Models/7274IS93/7274IS93-Armored-WIP.vrm'
mod=ast.parse(writer.read_text('utf8'))
mod.body=[n for n in mod.body if isinstance(n,ast.FunctionDef) and n.name in ('export','mtoon')]
exec(compile(mod,str(writer),'exec'))
O=V((0,0,0))
def decode(path):
    b=path.read_bytes()
    d=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
    d['extensions']['VRMC_vrm']['meta']['version']='WIP17-Armed-R07'
    return d,None
def path(suffix):return home/(model+'-'+suffix)
def lamp_keys():return []
def weights(frame):return []
def glow(mat):return mat in ('Output','Logic')
def write(suffix,obj):
    if suffix!='lights.json':
        path(suffix).write_text(json.dumps(obj,separators=(',',':'))+'\n',encoding='utf8')


def rig(upper):
    bind={};parents={}
    def joint(key,p,parent='chest'):
        bind[key]=V(p)*.001
        parents[key]=parent
    z=900 if upper else 990
    joint('hips',(0,30,z-255),None)
    joint('spine',(0,30,z-120),'hips')
    joint('chest',(0,30,z),'spine')
    joint('neck',(0,0,z+265))
    joint('head',(0,0,z+400),'neck')
    joint('Slide',(0,40,z-188))
    joint('Tray',(0,40,z-182))
    joint('Core',(0,40,z),'Tray')
    joint('Matrix',(0,-272,z+30))
    tracks={}
    def ramp(t,a,b):
        q=min(1,max(0,(min(t,206-t)-a)/(b-a)))
        return q*q*(3-2*q)
    for side,i in [('left',1),('right',-1)]:
        a=420 if upper else 425
        hip=305 if upper else 165
        knee=305 if upper else 175
        foot=315 if upper else 185
        joint(side+'Shoulder',(330*i,20,z+120))
        joint(side+'UpperArm',(a*i,20,z+120),side+'Shoulder')
        joint(side+'LowerArm',(a*i,20,z-(45 if upper else 70)),side+'UpperArm')
        joint(side+'Hand',(a*i,-220,z-(50 if upper else 90)),side+'LowerArm')
        joint(side+'UpperLeg',(hip*i,30,z-(260 if upper else 290)),'hips')
        joint(side+'LowerLeg',(knee*i,30,330 if upper else 470),side+'UpperLeg')
        joint(side+'Foot',(foot*i,30,95),side+'LowerLeg')
        joint(side+'Door',(218*i,267,z))
        tracks[side+'Door','rotation']=[Q((0,0,1),radians(-100*i*ramp(t,1,33))) for t in range(1,206)]
    for k,travel in [('Slide',.245),('Tray',.49)]:
        tracks[k,'translation']=[V((0,travel*ramp(t,34,88),0)) for t in range(1,206)]
    return bind,parents,[('CoreTray',205,tracks)]


def assign(label,x,rail):
    side='left' if x>=0 else 'right'
    if label=='Door':return side+'Door'
    if label=='Tray rail':return ['chest','Slide','Tray'][rail%3]
    if label=='Core tray':return 'Tray'
    if label in ('Core','Core eye','Core seam'):return 'Core'
    if label in ('Cell','Stair bed','Rail shoe'):return 'Matrix'
    if label=='Neck':return 'neck'
    if label in ('Head','Ear','Groove','Eye','Visor','Lid','Crown','Crown bed','Face plate','Face hinge','Face vent') or label.startswith(('True ','Shell ','Pack ')) and label!='Pack rail':return 'head'
    if label in ('Pelvis','Hip slide','Skirt','Skirt hinge','Product low','Waist lock'):return 'hips'
    if label in ('Hip','Bus','Thigh','Thigh rod'):return side+'UpperLeg'
    if label in ('Knee','Knee cap','Knee shelf','Shin','Shin guard','Shin rod','Thigh clamp','Brace','Brace pin','Brace foot','Shelf post'):return side+'LowerLeg'
    if label in ('Boot','Sole','Ankle step','Heel'):return side+'Foot'
    if label in ('Shoulder','Arm link','Shoulder out','Stack','Stack post','Product high'):return side+'Shoulder'
    if label in ('Upper arm','Arm sleeve','Arm rod','Arm leaf','Arm spine','Arm strut','Leaf hinge','Leaf line','Strut head','Strut pin','Strut rod','Spine rod'):return side+'UpperArm'
    if label in ('Elbow','Breech','Forearm','Fold guard','Fold guard in','Fold hinge'):return side+'LowerArm'
    if label in ('Barrel','Muzzle','Bore','Out','Sleeve','Band','Heat','Heat line','Spine','Blade','Blade root'):return side+'Hand'
    return 'chest'


def scene(key):
    env=runpy.run_path(str(cache/'armed.py'))
    ctx=env['u284S'].__globals__
    col=ctx['group']('Build'+key)
    ctx.update(n=key,col=col,g=col,offset=O)
    ctx['u'+key]()
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    buckets=defaultdict(list); palette={}; label=ctx['nm']; mapping={}; rails=0
    for item in col.objects:
        ev=item.evaluated_get(deps)
        mesh=ev.to_mesh()
        mesh.calc_loop_triangles()
        xyz=np.array([ev.matrix_world@p.co for p in mesh.vertices],dtype='f')
        faces=np.array([t.vertices[:] for t in mesh.loop_triangles],dtype='i')
        mat=mesh.materials[0]
        palette[mat.name]=list(mat.diffuse_color)
        ev.to_mesh_clear()
        owner=ctx['ROOT'].get(item,item)
        if owner not in mapping:
            mid=xyz[:,0].mean()
            mapping[owner]=assign(label(owner),mid,rails)
            rails+=int(label(owner)=='Tray rail')
        keymat=mapping[owner],mat.name
        a,b,c=(xyz[faces]*.001).astype(float).transpose(1,0,2)
        faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.e-13]
        buckets[keymat].append((label(item),xyz,faces))
    assert rails==6
    assert len(col.objects)==inputs['drafts'][key]['objects']
    return buckets,palette


def build(key):
    global model
    model='7274IS'+key[:-1]+'-Armored'
    data,palette=scene(key)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    sc.render.fps=24
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    arm=bpy.data.objects.new(model,bpy.data.armatures.new(model))
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bind,parents,clips=rig(key=='284S')
    bpy.ops.object.mode_set(mode='EDIT')
    for name,head in bind.items():
        b=arm.data.edit_bones.new(name)
        b.head=head;b.tail=head+V((0,.025,0))
        if parents[name]:b.parent=arm.data.edit_bones[parents[name]]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.data.display_type='STICK'
    mats={}
    for kind,rgba in palette.items():
        mat=bpy.data.materials.new('IS '+kind)
        mat.use_nodes=True
        mat.diffuse_color=rgba
        bs=mat.node_tree.nodes['Principled BSDF'].inputs
        bs['Base Color'].default_value=rgba
        bs['Metallic'].default_value=.38 if kind=='Steel' else .18
        bs['Roughness'].default_value=.4
        if kind=='Output':
            bs['Emission Color'].default_value=rgba
            bs['Emission Strength'].default_value=.25
        mats[kind]=mat
    objs=[]
    for (bone,kind),parts in data.items():
        verts=[];faces=[];ranges=[]
        for name,xyz,fs in parts:
            used,remap=np.unique(fs,return_inverse=True)
            ranges.append([name,len(faces),len(fs)])
            faces.extend((remap.reshape(-1,3)+len(verts)).tolist())
            verts.extend(xyz[used].tolist())
        mesh=bpy.data.meshes.new(bone+' '+kind)
        mesh.from_pydata((np.array(verts,dtype='f')*.001).tolist(),[],faces)
        mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        mesh.set_sharp_from_angle(angle=.58)
        mesh.materials.append(mats[kind])
        obj=bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(obj)
        obj['parts']=json.dumps(ranges)
        obj.vertex_groups.new(name=bone).add(range(len(verts)),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=arm
        objs.append(obj)
    for (bone,prop),values in clips[0][2].items():
        pb=arm.pose.bones[bone]
        attr='location' if prop=='translation' else 'rotation_quaternion'
        for f,value in enumerate(values,1):
            setattr(pb,attr,value)
            pb.keyframe_insert(attr,frame=f,group=bone)
    action=arm.animation_data.action
    action.name='CoreTray'
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for p in fc.keyframe_points:p.interpolation='LINEAR'
    sc.frame_start=1;sc.frame_end=205;sc.frame_set(1)
    sc['source']=inputs['sources']['armed.py'];sc['unit']=key
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active
            sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
            sp.region_3d.view_location=V((0,0,.78));sp.region_3d.view_distance=3.2
            sp.region_3d.view_rotation=V((.55,-1,.4)).to_track_quat('Z','Y')
            sp.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(path('WIP.blend')),compress=True)
    export(objs,bind,parents,clips)
    print('DONE',key,len(objs),sum(len(o.data.polygons) for o in objs),len(bind),'bones')
    return {path(s).name:sha(path(s)) for s in ('WIP.vrm','WIP.blend','tray.json')}


record={'inputs':dict(inputs['sources'],writer=sha(writer),metadata=sha(corefile),measurements=sha(ref)),'artifacts':{}}
for k in ('284S','285S'):
    record['artifacts'].update(build(k))
(home/'hashes.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
