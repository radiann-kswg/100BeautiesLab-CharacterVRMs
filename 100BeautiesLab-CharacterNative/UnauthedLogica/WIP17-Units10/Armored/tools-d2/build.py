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
assembled(add)
for name,v,f,mat in core():

    p=np.asarray((v+center)*.001,'f')
    a,b,c=p[f].transpose(1,0,2)
    keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
    add('Core',mat,name,v+center,f[keep])

bind={};parents={}
def joint(key,xyz,parent='chest'):
    bind[key]=V(xyz)*.001
    parents[key]=parent

joint('hips',(0,110,620),None)
joint('spine',(0,50,710),'hips')
joint('chest',center,'spine')
joint('neck',(0,0,1170))
joint('head',(0,-38,1330),'neck')
joint('HatchGuide',(0,-266,1136))
joint('Hatch',(0,-266,1136),'HatchGuide')
if unit=='LE2':
    joint('Shutter',(0,-321,935),'Hatch')

for prefix,y in [('',0),('Guest',430)]:
    for k,z in [('SlideA',731),('SlideB',734),('Tray',738)]:joint(prefix+k,(0,y,z))
    joint(prefix+'Core',(0,y,915),prefix+'Tray')
for side,i in [('left',1),('right',-1)]:
    h=side[0].upper()
    joint('Door'+h,(i*95,657,915))
    joint(side+'Shoulder',(i*216,0,1040))
    joint(side+'UpperArm',(i*239,0,1001),side+'Shoulder')
    joint(side+'LowerArm',(i*522,-53,978),side+'UpperArm')
    socket=i<0 or unit=='LR3'
    joint(side+'Hand',(i*522,wrist if socket else -318,952 if socket else 822),side+'LowerArm')
    if socket:joint('GunSocket'+h,(i*522,wrist,860),side+'Hand')
    if unit=='LR1':
        for j in (-1,1):joint(fork(h,j),(i*(352 if j<0 else 362),j*79,1156),side+'Shoulder')
    x,y,z,ax,ay={'LE2':(265,4,446,234,82),'LR1':(265,311,438,297,-64),'LR3':(477,-176,470,456,-217)}[unit]
    joint(side+'UpperLeg',(i*179,-83 if unit=='LR3' else 110,680),'hips')
    joint(side+'LowerLeg',(i*x,y,z),side+'UpperLeg')
    joint(side+'Foot',(i*ax,ay,127),side+'LowerLeg')
    if unit=='LR3':joint('Rear'+h,(i*456,555,127),'hips')
if unit=='LE2':joint('Blade',(522,-397,719),'leftHand')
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
