"""Build coverless rigid variants. Run in background Blender with VRM installed."""
import bpy,sys,json,numpy as np,hashlib
from mathutils import Vector,Matrix
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"WIP13"))
from capture import Capture
assert bpy.app.background
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def make(obj,name,verts,faces,mat,bone):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts.tolist(),[],faces.tolist())
    m.update()
    if not obj:
        obj=bpy.data.objects.new(name,m);s.collection.objects.link(obj)
        obj.parent=arm
        obj.modifiers.new("Rigid","ARMATURE").object=arm
    else:
        obj.data=m;obj.vertex_groups.clear()
    m.materials.append(mat)
    obj.vertex_groups.new(name=bone).add(list(range(len(verts))),1.,'REPLACE')
    assert obj.name==name
def remove(o):bpy.data.objects.remove(o,do_unlink=True)

sys.path.insert(0,str(Path(__file__).resolve().parent))
from linkage import Joints,action
import math
def ease(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)
def channels_for(pb,attr,values):
    action(channels[0],pb,attr,values)
def skin(pb):
    return pb.matrix@pb.bone.matrix_local.inverted()

def group_parts():
    if n in ('11','14','30'):return
    visor=n in ('00','05','06','07','20','27','112','273')
    bones=arm.pose.bones
    def bone(k):return bones[s.objects['V2_'+k].vertex_groups[0].name]
    if n=='181':
        targets={bone(k).name:k for k in ('breast1','breast-1','core frame A','core frame B','F0','carry chain')}
        start={};finish={}
        for f,q in ((46,start),(67,finish)):
            s.frame_set(f)
            for key in targets:q[key]=skin(bones[key]).translation
    elif n=='182':
        targets={bone(side+' '+part).name:side for side in 'LR' for part in ('pod','elbow','conductor','forearm','connector')}
        s.frame_set(88)
        dock={side:bone(side+' forearm').matrix.inverted()@bone(side+' connector').matrix for side in 'LR'}
        axle_center={}
        for side in 'LR':
            xyz=np.array([v.co[:] for v in s.objects['V2_'+side+' shoulder axle'].data.vertices])
            axle_center[side]=Vector((xyz.min(0)+xyz.max(0))*.5)
    elif visor:
        targets={bone('visor').name:'visor'}
        shift=(1.1 if n in ('112','273') else .75)*.001
        enter,lock=(25,38) if n in ('112','273') else (31,43) if n=='07' else (28,40)
        def seat_y():
            return skin(bone('visor')).translation.y-skin(bone('helmet A')).translation.y
        s.frame_set(1)
        y0=seat_y()
        s.frame_set(88)
        y1=seat_y()-shift
    else:raise ValueError(n)
    assert all(not bones[k].children and bones[k].rotation_mode=='QUATERNION' for k in targets)
    loc={k:[] for k in targets}
    rot={k:[] for k in targets}
    for f in range(1,206):
        s.frame_set(f)
        t=min(f,206-f)
        for k,part in targets.items():
            pb=bones[k]
            mat=pb.matrix_basis.copy()
            if visor and t>enter:
                v=Vector((0,y0+(y1-y0)*ease(t,enter,lock)-seat_y(),0))
                mat=arm.convert_space(pose_bone=pb,matrix=Matrix.Translation(v)@pb.matrix,from_space='POSE',to_space='LOCAL')
            if n=='181' and 46<t<67:
                p=start[k].lerp(finish[k],ease(t,58,65))
                if part.startswith('breast'):p.x=start[k].lerp(finish[k],ease(t,58,64)).x
                moved=Matrix.Translation(p-skin(pb).translation)@pb.matrix
                mat=arm.convert_space(pose_bone=pb,matrix=moved,from_space='POSE',to_space='LOCAL')
            if n=='182' and 51<t<88:
                axle=part+' shoulder axle'
                pivot=skin(bone(axle))@axle_center[part]
                angle=math.radians(-21 if part=='L' else 21)*(ease(t,51,65)-ease(t,78,88))
                rotator=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,'Y')@Matrix.Translation(-pivot)
                base=pb.matrix.copy()
                if k==bone(part+' connector').name:
                    target=bone(part+' forearm').matrix@dock[part]
                    assert base.to_quaternion().rotation_difference(target.to_quaternion()).angle<.0001
                    base.translation=base.translation.lerp(target.translation,ease(t,54,64))
                mat=arm.convert_space(pose_bone=pb,matrix=rotator@base,from_space='POSE',to_space='LOCAL')
            pos,quat,scale=mat.decompose()
            assert max(abs(v-1) for v in scale)<1.e-5
            if rot[k] and sum(x*y for x,y in zip(rot[k][-1],quat))<0:quat.negate()
            loc[k].append(list(pos));rot[k].append(list(quat))
    for k in targets:
        channels_for(bones[k],'location',loc[k])
        if n=='182':channels_for(bones[k],'rotation_quaternion',rot[k])
def install():
    s.frame_set(1)
    take=Capture(base)
    for o in list(s.objects):
        if o.type=='MESH' and o.name.startswith('Core_'):remove(o)
    dz=(audit['center_mm'][2]-174.7)*.001
    for k,(points,tris,color,_) in take.at(1).items():
        mat=min(bpy.data.materials,key=lambda a:sum((q-r)**2 for q,r in zip(color,a.diffuse_color)))
        if sum((q-r)**2 for q,r in zip(color,mat.diffuse_color))>.0002:
            mat=bpy.data.materials.new('Internal '+k);mat.diffuse_color=color
        make(None,'Core_'+k,np.array(points)+[0,0,dz],np.array(tris),mat,'CoreTray')
    audit['inlay']={'Core_'+k:'Core_'+k[4:] for k in take.bind if k.startswith('LTI_')}
    audit['source_sha256']=sha(base/(base.name+'-WIP.blend'))
    audit['core_vrm_sha256']=take.source
    audit['validated_normal_vrm_sha256']=take.source
    audit['validated_normal_blend_sha256']=audit['source_sha256']
    audit['core_objects']=len(take.bind)
    audit['core_radius_mm']=json.loads((base/'audit.json').read_text(encoding='utf8'))['diameter_mm']/2
    s['Scope']='CoreTray is the rigid closed body from the coverless VRM, seated at 1:1.'

args=sys.argv[sys.argv.index('--')+1:]
src=Path(args[0])
armed=args[1]=='arm'
for n in args[2:]:
    normal=not armed
    stem='7274IS'+n
    base=Path('series14')/stem
    root=base if normal else Path('series14/Armored')/(stem+'-Armored')
    root.mkdir(parents=True,exist_ok=True)
    stem=root.name
    donor=src/root.relative_to('series14')
    print('begin',stem,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str((donor/(stem+'-WIP.blend')).resolve()),use_scripts=False)
    s=bpy.context.scene
    arm=next(o for o in s.objects if o.type=='ARMATURE')
    channels=[bag for l in arm.animation_data.action.layers for st in l.strips for bag in st.channelbags]
    audit=json.loads((donor/'audit.json').read_text(encoding='utf8'))
    audit['source_file']=stem+'-WIP.blend'
    audit['source_blend_sha256']=sha(donor/audit['source_file'])
    bpy.context.preferences.filepaths.save_version=0
    if normal:
        group_parts()
        plan=json.loads(Path('mounts14.json').read_text())[n]
        mech=Joints(s,arm,channels[0],make)
        mech.measure(plan)
        for tag,spec in plan.items():
            for side in ['L','R']:mech.build(tag,side,spec)
        if n=='181':mech.rocker()
        mech.finish()
        audit['linkage']=mech.joints
        audit['baseline']='WIP13'
        audit.pop('used_after',None)
        audit.pop('used_before',None)
    else:install()
    s.frame_set(88)
    bpy.context.view_layer.update()
    selected=[o for o in s.objects if o.type=='MESH']
    names={o.name:o.vertex_groups[0].name for o in selected}
    assert all(len(o.vertex_groups)==1 for o in selected)
    assert s.frame_start==1 and s.frame_end==205
    audit['used_bones']=len(set(names.values()))
    audit['parts']=len(names)
    audit['bones']=len(arm.data.bones)
    (root/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    (root/'bindings.json').write_text(json.dumps(dict(source_sha256=audit['source_sha256'],bindings=names,ground=.1747 if normal else audit['center_mm'][2]/1000),indent=2),encoding='utf8')
    arm.data.vrm_addon_extension.vrm1.meta.version='WIP-14'
    bpy.ops.object.select_all(action='DESELECT')
    for o in [arm]+selected:o.select_set(True)
    bpy.context.view_layer.objects.active=arm
    if 'Source VRM SHA256' in s:del s['Source VRM SHA256']
    act=arm.animation_data.action
    print('rig',arm.name,act.name,len(names))
    bpy.ops.wm.save_as_mainfile(filepath=str((root/(stem+'-WIP.blend')).resolve()),compress=True)
    # The add-on samples a neutral armature during export.
    assert bpy.ops.export_scene.gltf(filepath=str((root/(stem+'-motion.glb')).resolve()),export_format="GLB",use_selection=True,
        export_animations=True, export_animation_mode="SCENE", export_force_sampling=True,
        export_frame_range=True,export_optimize_animation_size=True)=={"FINISHED"}
    arm.animation_data.action=None
    for pb in arm.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    assert bpy.ops.export_scene.vrm(filepath=str((root/(stem+'-WIP.vrm')).resolve()),use_addon_preferences=False,
        export_only_selections=True,armature_object_name=arm.name,export_gltf_animations=False,
        ignore_warning=True)=={"FINISHED"}
