import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assembly import *
rig=bpy.data.objects.new(model,bpy.data.armatures.new(model))
s.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for key,p in bind.items():
    bone=rig.data.edit_bones.new(key)
    bone.head=p;bone.tail=p+.02*Y
    if parents[key]:bone.parent=rig.data.edit_bones[parents[key]]
bpy.ops.object.mode_set(mode='OBJECT')
rig.data.display_type='STICK'
materials=lighting(data,palette)
objects=[]
for (key,area,mat),items in data.items():
    vs=[];fs=[];ranges=[]
    for label,v,f in items:
        # Weld only within a part, never across touching parts.
        used,ix=np.unique(f,return_inverse=True)
        v,inv=np.unique(v[used],axis=0,return_inverse=True)
        faces=inv.ravel()[ix.ravel()].reshape(-1,3)
        ranges.append([label,len(fs),len(faces)])
        fs.extend((faces+len(vs)).tolist());vs.extend(v.tolist())
    m=bpy.data.meshes.new(key+' '+mat)
    m.from_pydata((np.array(vs)*.001).tolist(),[],fs);m.update()
    for face in m.polygons:face.use_smooth=True
    m.set_sharp_from_angle(angle=.58)
    if key=='Core':
        # Very small F1 triangles can fall below Blender's normalization epsilon.
        normals=np.array([n.vector for n in m.corner_normals])
        bad=np.linalg.norm(normals,axis=1)<.99
        if bad.any():
            a,b,c=np.array([p.co for p in m.vertices],float)[fs].transpose(1,0,2)
            n=np.cross(b-a,c-a)
            normals[bad]=(n/np.linalg.norm(n,axis=1,keepdims=True))[np.flatnonzero(bad)//3]
            m.normals_split_custom_set(normals.tolist())
            print(mat,'repaired corner normals',sum(bad))
    m.materials.append(materials[mat])
    obj=bpy.data.objects.new(m.name,m)
    obj['parts']=json.dumps(ranges,ensure_ascii=False)
    obj['area']=area
    s.collection.objects.link(obj)
    obj.vertex_groups.new(name=key).add(range(len(vs)),1,'REPLACE')
    obj.modifiers.new('Rigid','ARMATURE').object=rig
    objects.append(obj)
print('tris',sum(len(o.data.polygons) for o in objects),'meshes',len(objects),flush=True)
clips=motions()
for name,count,tracks in clips:
    rig.animation_data_create()
    action=bpy.data.actions.new(name)
    action.use_fake_user=True
    rig.animation_data.action=action
    for (key,prop),values in tracks.items():
        pb=rig.pose.bones[key]
        attr='location' if prop=='translation' else 'rotation_quaternion'
        for frame,value in enumerate(values,1):
            setattr(pb,attr,value)
            pb.keyframe_insert(attr,frame=frame,group=key)
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    rig.animation_data.action=None
    for pb in rig.pose.bones:pb.matrix_basis=M.Identity(4)
rig.animation_data.action=bpy.data.actions['CoreTray']
s.frame_start=1;s.frame_end=205;s.frame_set(1)
for f,label in [(1,'Stored'),(39,'Open'),(88,'Out'),(118,'Return'),(205,'Stored')]:
    s.timeline_markers.new(label,frame=f)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active
        sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=Z*.76;sp.region_3d.view_distance=4.8
        sp.region_3d.view_rotation=V((.55,-1,.53)).to_track_quat('Z','Y')
        sp.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(path('jointed.blend')),compress=True)
export(objects,bind,parents,clips)
