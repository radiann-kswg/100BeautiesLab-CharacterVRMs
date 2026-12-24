"""Build the 181 twin-rail variant in a clean background Blender with the VRM extension."""
from pathlib import Path
import sys, json, hashlib, math
import bpy, bmesh
from mathutils import Vector, Matrix
assert bpy.app.background
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
source=Path(bpy.data.filepath)
s=bpy.context.scene
arm=next(o for o in s.objects if o.type=='ARMATURE')
base=Path('series11/7274IS181')
normal='Armored' not in source.name
root=base if normal else base.parent/'Armored/7274IS181-Armored'
root.mkdir(parents=True,exist_ok=True)
stem=root.name
audit=json.loads((root/'audit.json').read_text(encoding='utf-8-sig'))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
s.frame_set(88)
bpy.context.preferences.filepaths.save_version=0
def rigid(name,mesh,bone,material):
    o=s.objects.get(name)
    if not o:
        o=bpy.data.objects.new(name,mesh)
        s.collection.objects.link(o)
        o.parent=arm
        o.modifiers.new("Rigid","ARMATURE").object=arm
    else:
        o.data=mesh
        o.vertex_groups.clear()
    o.vertex_groups.new(name=bone).add(range(len(mesh.vertices)),1.0,"REPLACE")
    mesh.materials.append(material)
    mesh.update()
    assert o.name==name
    return o
def mesh_for(name,v,faces):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],faces)
    mesh.update()
    return mesh
def datum(name,points,faces,mat,bone):
    mesh=mesh_for(name,[tuple(c*.001 for c in v) for v in points],faces)
    b=bmesh.new();b.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    assert all(e.is_manifold for e in b.edges) and min(f.calc_area() for f in b.faces)>1e-12,name
    b.to_mesh(mesh);b.free()
    assert not mesh.validate(),name
    rigid(name,mesh,bone,bpy.data.materials[mat])
def turn(name,x,z,profile,mat,bone='chest',bore=True,y=106):
    # Cross section of a lathed metal part. Ring profiles have a real open bore.
    N=32
    v=[(x+r*math.cos(j*math.tau/N),y+r*math.sin(j*math.tau/N),z+h) for h,r in profile for j in range(N)]
    faces=[]
    size=len(v)
    for i in range(len(profile)-(not bore)):
        for j in range(N):
            a=i*N+j; b=i*N+(j+1)%N
            faces.append([a,b,(b+N)%size,(a+N)%size])
    if not bore:faces.extend([list(reversed(range(N))),list(range(size-N,size))])
    datum(name,v,faces,mat,bone)
    mesh=s.objects[name].data
    for poly in mesh.polygons:poly.use_smooth=abs(poly.normal.z)<.05
    mesh.set_sharp_from_angle(angle=.42)
def block(name,center,widths,r,mat,bone='chest'):
    b=bmesh.new()
    bmesh.ops.create_cube(b,size=1)
    for v in b.verts:
        v.co=Vector([center[i]+v.co[i]*widths[i] for i in range(3)])
    bmesh.ops.bevel(b,geom=list(b.edges),offset=r,segments=2,affect='EDGES',profile=.5,clamp_overlap=True)
    b.verts.index_update()
    v=[list(p.co) for p in b.verts]
    faces=[[p.index for p in f.verts] for f in b.faces];b.free()
    datum(name,v,faces,mat,bone)
def recess(part,x,r):
    # Machine a saddle in the mount to match the circular boss, with 0.04 mm fit clearance.
    o=s.objects[part]
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=(r+.04)*.001,depth=.18,location=(x*.001,.106,.345))
    cutter=bpy.context.object
    mod=o.modifiers.new('Radial seat','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    assert len(o.data.vertices)>16
    o.vertex_groups[0].add(list(range(len(o.data.vertices))),1.,'REPLACE')
    b=bmesh.new();b.from_mesh(o.data)
    assert all(e.is_manifold for e in b.edges)
    b.free()
if normal:
    assert sha(source)=='037b700c4f4b8696848b1464cd202bf10b203ac48d3e5d629b86b1977971f965'
    # Recover the flush, split shoulder digits from the decorated plate-arm source.
    import numpy as np
    ref=np.load('Source/shoulder181.npz')
    host='Arm181.L.pauldron 0'
    for k in (host,'LTI_'+host):
        m=mesh_for(k,ref['v'+k].tolist(),ref['f'+k].tolist())
        mat=s.objects[host].active_material if k==host else bpy.data.materials['Burnt umber']
        o=rigid(k,m,'Arm181.L.pauldron',mat)
        if k!=host:o['InlayHost']=host
    # Keep Claude's controller and its 205-key timing. Map the original travel to a vertical stroke.
    act=arm.animation_data.action
    assert act.name=='CoreDeploy'
    fc={c.array_index:c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves if c.data_path=='pose.bones["Carrier0"].location'}
    assert len(fc)==3 and all(len(c.keyframe_points)==205 for c in fc.values())
    ratios=[-k.co.y/.098 for k in fc[1].keyframe_points]
    assert abs(ratios[0]-1)<1e-5 and abs(ratios[87])<1e-5
    for idx,c in fc.items():
        for i,k in enumerate(c.keyframe_points):
            value=ratios[i]*.04 if idx==2 else 0.
            k.co.y=k.handle_left.y=k.handle_right.y=value
            k.interpolation='LINEAR'
        c.update()
    # 52 mm centres and 80 mm rails. Feet follow the fixed chest. Only the bushes, collars and bridge translate.
    for sign in (-1,1):
        tag='Carrier0'+str(sign)+' '
        x=sign*26.
        turn(tag+'rail',x,345,[(-40,4.7),(-39.2,5.5),(39.2,5.5),(40,4.7)],'Steel',bore=False)
        turn(tag+'sleeve',x,325,[(-10,8.4),(-9,9.4),(-6,9.4),(-5,8.9),(5,8.9),(6,9.4),(9,9.4),(10,8.4),(10,6.95),(9.3,6.25),(-9.3,6.25),(-10,6.95)],'Charcoal','Carrier0')
        turn(tag+'collar',x,325,[(-3.5,9.8),(-2.9,10.4),(2.9,10.4),(3.5,9.8),(3.5,9.05),(-3.5,9.05)],'Brass','Carrier0')
        for i,z in enumerate([309,381]):
            turn(tag+'stop'+str(i),x,z,[(-4,7.4),(-3,8.4),(3,8.4),(4,7.4),(4,5.6),(-4,5.6)],'v2_navy')
            start=(81.7,87.65)[i]
            block(tag+'foot'+str(i),(x,(start+98.4)/2,z),(12,98.4-start,7.2),.9,'Steel')
            block(tag+'pin'+str(i),(x,114.55,z),(6,1.7,3.4),.6,'Brass')
            recess(tag+'foot'+str(i),x,8.4)
            recess(tag+'pin'+str(i),x,8.4)
    block('Carrier bridge',(0,106,325),(33.5,8,12),1.7,'v2_ivory','Carrier0')
    for x in (-26.,26.):recess('Carrier bridge',x,10.4)
    block('Carrier bridge well',(0,110.64,325),(22,1.2,6.8),.45,'v2_black','Carrier0')
    for i in range(4):
        block('Carrier digit '+str(i),((i-1.5)*4.7,111.655,325),(3.0,.75,3.35),.24,'v2_cyan','Carrier0')
    s['Scope']='181 plate arms. Claude retimed action. Twin linear slide on 52 mm centres; 40 mm travel at F77-85, reversed at F121-129.'
    audit['retimed_sha256']=sha(source)
    audit['rail_mm']=dict(length=80,centres=52,stroke=40,shaft_d=11,bore_d=12.5)
else:
    # Keep the complete exterior of the two-track model; seat the new, unscaled F1 core in its original tray.
    s.frame_set(1)
    take=Capture(base)
    for o in list(s.objects):
        if o.type=='MESH' and o.name.startswith('Core_'):bpy.data.objects.remove(o,do_unlink=True)
    dz=(audit['center_mm'][2]-174.7)*.001
    for k,(points,tris,color,_) in take.at(1).items():
        n='Core_'+k
        m=mesh_for(n,[(v.x,v.y,v.z+dz) for v in points],tris)
        mat=min(bpy.data.materials,key=lambda a:sum((q-r)**2 for q,r in zip(color,a.diffuse_color)))
        if sum((q-r)**2 for q,r in zip(color,mat.diffuse_color))>.0002:
            mat=bpy.data.materials.new('Internal '+k);mat.diffuse_color=color
        rigid(n,m,'CoreTray',mat)
    audit['source_sha256']=sha(base/(base.name+'-WIP.blend'))
    audit['core_objects']=len(take.bind)
    audit['core_radius_mm']=174.6301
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
arm.data.vrm_addon_extension.vrm1.meta.version='WIP-11'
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
