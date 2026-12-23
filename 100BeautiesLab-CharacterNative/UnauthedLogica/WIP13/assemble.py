"""Build coverless rigid variants. Run in background Blender with VRM installed."""
import bpy,sys,json,numpy as np,hashlib,re
from mathutils import Vector,Matrix
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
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
def add_translation(bone,vec):
    if np.max(abs(vec))<1.e-11:return
    # Parent-space basis for sliders. All translated guide parents have fixed axes.
    p=arm.pose.bones[bone]
    a=np.array(p.bone.matrix_local)[:3,:3]
    loc=vec@a
    path=p.path_from_id('location')
    for axis in range(3):
        if abs(loc[:,axis]).max()<1.e-11:continue
        f=next((c for c in channels[0].fcurves if c.data_path==path and c.array_index==axis),None)
        if not f:f=channels[0].fcurves.new(path,index=axis)
        values=np.array([f.evaluate(i) for i in range(1,206)])+loc[:,axis]
        f.keyframe_points.clear();f.keyframe_points.add(205)
        f.keyframe_points.foreach_set("co",np.c_[np.arange(1,206),values].astype('f').ravel())
        for k in f.keyframe_points:k.interpolation='LINEAR'
        f.update()
def ground(vertices):
    lowest=[]
    rest={key:arm.data.bones[key].matrix_local.inverted() for key in vertices}
    for frame in range(1,206):
        s.frame_set(frame)
        out=1.e3
        for key,(v,lo,hi) in vertices.items():
            z=np.array((arm.pose.bones[key].matrix@rest[key])[2])
            if np.minimum(lo*z[:3],hi*z[:3]).sum()+z[3]<out:
                out=min(out,(v@z[:3]).min()+z[3])
        lowest.append(out)
    target=np.zeros(205)
    if n=='27':
        target=.016*np.clip((np.minimum(np.arange(205),np.arange(204,-1,-1))-20)/54,0,1)
    stage=np.minimum(np.arange(205),np.arange(204,-1,-1))
    t=np.clip(stage/15.,0.,1.); t=t*t*(3-2*t)
    target=lowest[0]+t*((.016 if n=='27' else 0.)-lowest[0])
    adjust=target-np.array(lowest)
    adjust[stage==0]=0
    audit['ground_delta_mm']=[float(adjust.min()*1000),float(adjust.max()*1000)]
    print('ground',n,lowest[0],lowest[87],max(adjust),flush=True)
    delta=np.zeros((205,3));delta[:,2]=adjust
    add_translation('hips',delta)
    audit['max_ground_lift_mm']=1000*max(adjust)
def group_parts():
    import shutil
    s.frame_set(88)
    meshes={o.name:o for o in s.objects if o.type=='MESH'}
    plan=json.loads(Path(__file__).with_name('mounts.json').read_text(encoding='utf8'))[n]
    from plates import seat
    before=set(o.vertex_groups[0].name for o in meshes.values())
    def skin(key):
        p=arm.pose.bones[key]
        return np.array(p.matrix@p.bone.matrix_local.inverted())
    def move(points,W):
        return points@W[:3,:3].T+W[:3,3]
    for k,change in plan.items():
        obj=meshes[k]
        src_bone=obj.vertex_groups[0].name
        dst=change['bone']
        assert len(obj.vertex_groups)==1 and obj.data.users==1 and obj.data.shape_keys is None
        assert np.max(abs(np.eye(4)-np.array(obj.matrix_world)))<1e-5
        v=np.empty(len(obj.data.vertices)*3,dtype='f')
        obj.data.vertices.foreach_get('co',v)
        p=move(v.reshape(-1,3),skin(src_bone))
        if change['yaw']:
            mid=(p.min(0)+p.max(0))*.5
            p=((p-mid)*change['print_ratio'])@np.array(Matrix.Rotation(change['yaw'],3,'Z')).T+mid
        if change.get('fitted_plate'):
            q=move(p,np.linalg.inv(skin(dst)))
            s.frame_set(1)
            core=skin(dst)
            q=move(seat(k,move(q,core)*1000,n)*.001,np.linalg.inv(core))
            s.frame_set(88)
        else:
            q=move(p+np.array(change['mounted_shift_mm'])*.001,np.linalg.inv(skin(dst)))
        obj.data.vertices.foreach_set('co',q.astype('f').ravel())
        obj.data.update()
        obj.vertex_groups.clear()
        obj.vertex_groups.new(name=dst).add(list(range(len(q))),1.,'REPLACE')
    B={k:o.vertex_groups[0].name for k,o in meshes.items()}
    unused=before-set(B.values())
    assert all(k.startswith('Guide') and not arm.pose.bones[k].children for k in unused)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    for key in sorted(unused):arm.data.edit_bones.remove(arm.data.edit_bones[key])
    bpy.ops.object.mode_set(mode='OBJECT')
    for bag in channels:
        for fc in list(bag.fcurves):
            if any('["'+k+'"]' in fc.data_path for k in unused):bag.fcurves.remove(fc)
    stage=np.minimum(np.arange(205),np.arange(204,-1,-1))
    def ease(a,b):
        t=np.clip((stage-a)/(b-a),0,1)
        return t*t*(3-2*t)
    def carriage(key,parent,start,end,visor=False):
        # Hold the seated pose, extend on a common slide, then lock to the carrier.
        rel=[];axes=[]
        child=arm.pose.bones[key]
        for f in range(1,206):
            s.frame_set(f)
            a=skin(parent);b=skin(key)
            rel.append(b[:3,3]-a[:3,3])
            axes.append(skin(child.parent.name)[:3,:3])
        assert np.max(abs(np.array(axes)-np.eye(3)))<1e-5
        v=rel[0]+np.outer(ease(start,end),rel[87]-rel[0])
        if visor:
            # Slide up the face, then reseat against the brow.
            v[:,1]=rel[0][1]+ease(31,44)*(rel[87][1]-rel[0][1])
        add_translation(key,v-rel)
    if n not in ['14','181','182']:
        carriage(B['V2_visor'],'Guide001',22,35,True)
    if n=='181':
        carriage(B['V2_carry chain'],B['V2_F0'],51,60)
    bpy.context.view_layer.update()
    vertices={}
    for k,obj in meshes.items():
        v=np.empty(len(obj.data.vertices)*3,dtype='f');obj.data.vertices.foreach_get('co',v)
        vertices.setdefault(B[k],[]).append(v.reshape(-1,3))
    ground({b:(v,v.min(0),v.max(0)) for b,l in vertices.items() for v in [np.vstack(l)]})
    s.frame_set(1)
    bound=0
    for k,obj in meshes.items():
        W=skin(B[k])
        v=np.empty(len(obj.data.vertices)*3,dtype='f');obj.data.vertices.foreach_get('co',v)
        bound=max(bound,np.linalg.norm(move(v.reshape(-1,3),W)*1000-[0,0,174.7],axis=1).max())
    print('Radius',bound,flush=True)
    assert bound<175.
    audit.update(mounts=plan,removed_sliders=sorted(unused),used_before=len(before),used_after=len(set(B.values())),diameter_mm=float(bound*2))
    (root/'machining.json').write_bytes((donor/'machining.json').read_bytes())
    s['Scope']='Rigid face assemblies, connector combs and fitted trim. No scale, morphs or visibility keys.'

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
    audit['core_objects']=len(take.bind)
    audit['core_radius_mm']=json.loads((base/'audit.json').read_text(encoding='utf8'))['diameter_mm']/2
    s['Scope']='CoreTray is the rigid closed body from the coverless VRM, seated at 1:1.'

args=sys.argv[sys.argv.index('--')+1:]
src=Path(args[0])
armed=args[1]=='arm'
for n in args[2:]:
    normal=not armed
    stem='7274IS'+n
    base=Path('series13')/stem
    root=base if normal else Path('series13/Armored')/(stem+'-Armored')
    root.mkdir(parents=True,exist_ok=True)
    stem=root.name
    donor=src/root.relative_to('series13')
    print('begin',stem,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str((donor/(stem+'-WIP.blend')).resolve()),use_scripts=False)
    s=bpy.context.scene
    arm=next(o for o in s.objects if o.type=='ARMATURE')
    channels=[bag for l in arm.animation_data.action.layers for st in l.strips for bag in st.channelbags]
    audit=json.loads((donor/'audit.json').read_text(encoding='utf8'))
    audit['source_file']=stem+'-WIP.blend'
    audit['source_blend_sha256']=sha(donor/audit['source_file'])
    bpy.context.preferences.filepaths.save_version=0
    if normal:group_parts()
    else:install()
    s.frame_set(88)
    bpy.context.view_layer.update()
    selected=[o for o in s.objects if o.type=='MESH']
    names={o.name:o.vertex_groups[0].name for o in selected}
    assert all(len(o.vertex_groups)==1 for o in selected)
    assert s.frame_start==1 and s.frame_end==205
    audit['parts']=len(names)
    audit['bones']=len(arm.data.bones)
    (root/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    (root/'bindings.json').write_text(json.dumps(dict(source_sha256=audit['source_sha256'],bindings=names,ground=.1747 if normal else audit['center_mm'][2]/1000),indent=2),encoding='utf8')
    arm.data.vrm_addon_extension.vrm1.meta.version='WIP-13'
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
