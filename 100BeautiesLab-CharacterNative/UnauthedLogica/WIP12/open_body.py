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
def delete_tracks():
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    discarded=[]
    for bone in list(arm.data.edit_bones):
        if 'Pivot' in bone.name and re.search(r'[LR](belt|guard|mantle)',bone.name) or n!='181' and bone.name.startswith('Carrier'):
            discarded.append(bone.name)
            arm.data.edit_bones.remove(bone)
    bpy.ops.object.mode_set(mode='OBJECT')
    for bag in channels:
        for c in list(bag.fcurves):
            if any(('["'+k+'"]') in c.data_path for k in discarded):bag.fcurves.remove(c)
    return discarded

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
    adjust=np.maximum(target-np.array(lowest),0)
    print('ground',n,lowest[0],lowest[87],max(adjust),flush=True)
    delta=np.zeros((205,3));delta[:,2]=adjust
    add_translation('hips',delta)
    audit['max_ground_lift_mm']=1000*max(adjust)
def repack():
    fit=json.loads((root/'fit.json').read_text())
    panels=np.load(root/'panels.npz')
    raw=np.load(root/'raw.npz')
    links=json.loads(str(raw['links']))
    offsets=fit['offsets'];seat=fit['seat']
    orig=np.load('pose'+n+'.npz')
    bones=list(orig['bones'])
    original_motion=orig['motion']
    geometry={}
    s.frame_set(88)
    notches=np.load(root/'finish.npz') if (root/'finish.npz').exists() else {}
    if (root/'burr.npz').exists():
        burr=np.load(root/'burr.npz')
        notches={k:np.concatenate([s[k] for s in (notches,burr) if k in s]) for k in set(notches)|set(burr)}
    if (root/'finish2.npz').exists():
        burr=np.load(root/'finish2.npz')
        notches={k:np.concatenate([s[k] for s in (notches,burr) if k in s]) for k in set(notches)|set(burr)}
    allowance=0.
    for o in list(s.objects):
        if o.type!='MESH':continue
        k=o.name
        if k not in links:
            assert re.match(r'^(LTI_)?[LR](belt|guard|mantle)',k) or n!='181' and k.startswith('Carrier'),k
            remove(o);continue
        b=links[k]
        assert b==o.vertex_groups[0].name,(b,k)
        mat=o.active_material
        if 'Storage' in o:del o['Storage']
        triangles=panels[k]
        if k in notches:
            # Small residual facets where two slots meet. Remove only the
            # identified chip, once in the manufactured mesh, never at runtime.
            index=[]
            for tri in notches[k]:
                ids=np.where(np.linalg.norm(tri.mean(0)-triangles.mean(1),axis=1)<.001)[0]
                match=min(ids,key=lambda i:np.linalg.norm(np.sort(tri,axis=0)-np.sort(triangles[i],axis=0)))
                assert np.linalg.norm(np.sort(tri,axis=0)-np.sort(triangles[match],axis=0))<.001
                index.append(match)
            chip=triangles[np.unique(index)]
            allowance+=np.linalg.norm(np.cross(chip[:,1]-chip[:,0],chip[:,2]-chip[:,0]),axis=1).sum()/2
            triangles=np.delete(triangles,index,axis=0)
        t=triangles.reshape(-1,3)
        m=original_motion[0,bones.index(b)]
        v=(t+[0,0,174.7]-np.array(offsets.get(b,[0,0,0]))-m[:3,3]*1000)@m[:3,:3]+np.array(seat.get(b,[0,0,0]))
        v,idx=np.unique(np.round(v,5),axis=0,return_inverse=True)
        f=idx.reshape(-1,3)
        keep=(f[:,0]!=f[:,1])&(f[:,0]!=f[:,2])&(f[:,1]!=f[:,2])
        f=f[keep]
        assert len(f)>0,k
        v*=.001
        make(o,k,v,f,mat,b)
        geometry.setdefault(b,[]).append(v)
        if not k.startswith(('Carrier','Arm181','LTI_Arm181')):
            for face in o.data.polygons:face.use_smooth=True
            o.data.set_sharp_from_angle(angle=.52)
    assert allowance<19.
    audit['final_relief_mm2']=allowance
    removed=delete_tracks()
    # Shift original guides at the core stop; let the new offsets unwind once,
    # before the original standard stance. Keep each link as a single rigid mesh.
    stage=np.minimum(np.arange(205),np.arange(204,-1,-1))
    add={}
    for b in arm.pose.bones:
        B=b.name
        value=np.array(offsets.get(B,[0.,0.,0.]))-np.array(seat.get(B,[0.,0.,0.]))
        if B in ['chest','Carrier0','Guide007','Guide009'] and n=='181':start,end=9,29
        elif B=='Guide001':start,end=(8,30) if n=='181' else (30,58)
        else:start,end=(4,26) if n=='181' else (12,34)
        u=np.clip((stage-start)/(end-start),0.,1.)
        add[B]=np.outer(1-u*u*(3-2*u),value)*.001
    for b in arm.pose.bones:
        shift=add[b.name]-(add[b.parent.name] if b.parent else 0)
        if b.parent and np.max(abs(shift))>1.e-9:
            r=original_motion[np.minimum(stage,87),bones.index(b.parent.name),:3,:3]
            shift=np.einsum('ij,ijk->ik',shift,r)
        add_translation(b.name,shift)
    ground({b:(v,v.min(0),v.max(0)) for b,l in geometry.items() for v in [np.vstack(l)]})
    audit['removed_bones']=removed
    audit.pop('guard_mounts',None)
    audit['diameter_mm']=float(2*max(np.linalg.norm(panels[k].reshape(-1,3),axis=1).max() for k in links))
    audit['inlay']={k:k[4:] for k in links if k.startswith('LTI_')}
    s['Scope']='Body parts only. No folding shell, morphs, scale or visibility keys. Single rigid binding per component.'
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
    base=Path('series12')/stem
    root=base if normal else Path('series12/Armored')/(stem+'-Armored')
    root.mkdir(parents=True,exist_ok=True)
    stem=root.name
    donor=(Path('series11') if n=='181' else src)/root.relative_to('series12')
    print('begin',stem,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str((donor/(stem+'-WIP.blend')).resolve()),use_scripts=False)
    s=bpy.context.scene
    arm=next(o for o in s.objects if o.type=='ARMATURE')
    channels=[bag for l in arm.animation_data.action.layers for st in l.strips for bag in st.channelbags]
    audit=json.loads((donor/'audit.json').read_text(encoding='utf8'))
    audit['source_file']=stem+'-WIP.blend'
    audit['source_blend_sha256']=sha(donor/audit['source_file'])
    bpy.context.preferences.filepaths.save_version=0
    if normal:repack()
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
    arm.data.vrm_addon_extension.vrm1.meta.version='WIP-12'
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
