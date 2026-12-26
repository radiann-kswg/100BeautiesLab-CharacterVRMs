import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unit import *
bones=start()
hips=Carrier('hips',-73*Z,parent=None)
spine=Carrier('spine',-38*Z)
chest=Carrier('chest',parent='spine')
helmet(chest);body(chest);arms(chest);legs(hips)
def asarray(m):
    v=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',v)
    return v.reshape(-1,3).astype(float)
def world(v,m):
    a=np.array(m);return v@a[:3,:3].T+a[:3,3]
data={k:np.vstack([asarray(m) for m in c.parts]) for k,c in bones.items() if c.parts}
floors=[]
for i in range(88):
    floors.append(-min(world(data[k],bones[k].frames[i])[:,2].min() for k in data))
print('height offset',floors[0],floors[-1])
bad=[]
for k,c in bones.items():
    for m in c.parts:
        v=world(asarray(m),c.frames[0])+[0,0,floors[0]-174.7]
        r=np.linalg.norm(v,axis=1).max()
        if r>175:bad.append((m.name,round(float(r),2)))
print('over',len(bad),sorted(bad,key=lambda a:-a[1])[:35],flush=True)
print('parts',sum(len(c.parts) for c in bones.values()),'bones',len(bones))
assert not bad


s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
s.frame_start=1;s.frame_end=205;s.render.fps=24
rig=bpy.data.objects.new(tag,bpy.data.armatures.new(tag))
s.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig
rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
# F88 becomes the actual rest pose. All Blender bone bases are parallel.
for k,c in bones.items():
    c.bind=tr((c.at(87)+base*Z)*.001)
    b=rig.data.edit_bones.new(k)
    b.head=c.bind.translation;b.tail=b.head+.018*Y
for k,c in bones.items():
    if c.parent:rig.data.edit_bones[k].parent=rig.data.edit_bones[c.parent]
bpy.ops.object.mode_set(mode='OBJECT')
rig.data.display_type='STICK'
groups={}
for k,c in bones.items():
    for mesh in c.parts:
        if k not in groups:
            groups[k]=bpy.data.collections.new(k)
            s.collection.children.link(groups[k])
        mesh.transform(M.Diagonal((.001,.001,.001,1))@M.Translation(base*Z)@c.frames[87])
        obj=bpy.data.objects.new(mesh.name,mesh)
        groups[k].objects.link(obj)
        obj.vertex_groups.new(name=k).add(range(len(mesh.vertices)),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=rig
    c.worlds=[]
    for i in range(88):
        m=c.frames[i]@c.frames[87].inverted()
        m.translation=(m.translation+float(floors[i])*Z-m.to_3x3()@(base*Z))*.001
        c.worlds.append(m@c.bind)
for k,c in bones.items():
    c.local=[bones[c.parent].worlds[i].inverted()@m if c.parent else m for i,m in enumerate(c.worlds)]
    c.rest=bones[c.parent].bind.inverted()@c.bind if c.parent else c.bind
    c.track=[];prev=I
    for i in range(205):
        m=c.local[min(i,204-i,87)]
        q=m.to_quaternion()
        if q.dot(prev)<0:q.negate()
        c.track.append((m.translation,q));prev=q
    pb=rig.pose.bones[k]
    for i,(p,q) in enumerate(c.track):
        pb.location=p-c.rest.translation;pb.rotation_quaternion=q
        pb.keyframe_insert('location',frame=i+1,group=k)
        pb.keyframe_insert('rotation_quaternion',frame=i+1,group=k)
act=rig.animation_data.action;act.name='CoreDeploy'
for layer in act.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for key in fc.keyframe_points:key.interpolation='LINEAR'
s.frame_set(88);bpy.context.view_layer.update()
for f,name in [(1,'Core'),(88,'Deploy'),(118,'Return'),(205,'Core')]:s.timeline_markers.new(name,frame=f)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        space=a.spaces.active
        space.overlay.show_overlays=False;space.shading.color_type='MATERIAL'
        space.region_3d.view_location=Z*.32;space.region_3d.view_distance=1.12
        space.region_3d.view_rotation=V((-.29,-1,.19)).to_track_quat('Z','Y');space.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(out/(tag+'-jointed.blend')),compress=True)
from pack755 import export
export(bones)

