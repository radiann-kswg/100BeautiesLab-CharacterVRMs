import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
from collections import defaultdict
from export import export,lighting
start()
s=bpy.context.scene
s.render.fps=24
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
from geometry import assembled
if 'trial' not in sys.argv and dest.exists():raise FileExistsError(dest)
dest.mkdir(exist_ok=True,parents=True)
data=defaultdict(list)
def add(key,mat,label,v,f):
    data[key,key,mat].append((label,np.asarray(v),np.asarray(f)))
poses=assembled(add)
for name,v,f,mat in core():

    p=np.asarray((v+center)*.001,'f')
    a,b,c=p[f].transpose(1,0,2)
    keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
    add('Core',mat,name,v+center,f[keep])

bind={};parents={}
def joint(key,xyz,parent='chest'):
    bind[key]=V(xyz)*.001
    parents[key]=parent
joint('hips',(0,0,560),None)
joint('spine',(0,0,672),'hips')
joint('chest',center,'spine')
joint('neck',(0,0,965))
joint('head',(0,0,1015),'neck')
for key,z in [('BaseRail',608),('SlideA',610),('SlideB',612),('Tray',614.16)]:joint(key,(0,0,z))
joint('Core',center,'Tray')
for side,i in [('left',1),('right',-1)]:
    h=side[0].upper()
    joint(side+'Shoulder',(i*216,0,940))
    joint(side+'UpperArm',(i*249,0,893),side+'Shoulder')
    joint(side+'LowerArm',(i*249,0,820),side+'UpperArm')
    joint(side+'Hand',(i*249,0,800),side+'LowerArm')
    joint(side+'UpperLeg',(i*155,0,560),'hips')
    joint(side+'LowerLeg',(i*155,0,389),side+'UpperLeg')
    joint(side+'Foot',(i*155,-28,120),side+'LowerLeg')
    root='GunGrip'+h
    joint(root,(i*155,-28,268),side+'Foot')
    for section,k in [('Rotor','GunSpin'),('Pylon','Latch'),('Belt','Belt'),('Shin','Shin'),('Hood','Hood')]:
        joint(k+h,poses[0][h+'.'+section+'.000'].translation,root)
    for j in range(4):
        a=rad(45*j-67.5)
        joint('Barrel'+h+str(j+1),poses[0][h+'.Rotor.000']@V((100*cos(a),-450,100*sin(a))),'GunSpin'+h)

from motion import motions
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
    m.materials.append(materials[mat])
    obj=bpy.data.objects.new(m.name,m)
    obj['parts']=json.dumps(ranges,ensure_ascii=False)
    obj['area']=area
    if key!='Core':
        ids=[k for k,_,_ in ranges if k[:2] in ('L.','R.')]
        if ids:obj['armor_id']=json.dumps(ids)
    s.collection.objects.link(obj)
    obj.vertex_groups.new(name=key).add(range(len(vs)),1,'REPLACE')
    obj.modifiers.new('Rigid','ARMATURE').object=rig
    objects.append(obj)
print('tris',sum(len(o.data.polygons) for o in objects),'meshes',len(objects),flush=True)
clips=motions(poses,bind)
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
for f,label in [(1,'Stored'),(88,'Out'),(118,'Return'),(205,'Stored')]:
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
