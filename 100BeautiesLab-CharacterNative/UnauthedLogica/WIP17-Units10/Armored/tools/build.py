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
from geometry import assemble
if 'trial' not in sys.argv and dest.exists():raise FileExistsError(dest)
dest.mkdir(exist_ok=True,parents=True)
data=defaultdict(list)
def add(key,mat,label,v,f):
    data[key,key,mat].append((label,np.asarray(v),np.asarray(f)))
palette=assemble(add)
for name,v,f,mat in core():
    if reduced(name):v,f=reduce_frame(v,f)
    p=np.asarray((v+center)*.001,'f')
    a,b,c=p[f].transpose(1,0,2)
    keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
    add('Core',mat,name,v+center,f[keep])

bind={};parents={}
def joint(key,xyz,parent='chest'):
    bind[key]=V(xyz)*.001
    parents[key]=parent
joint('hips',(0,0,598),None)
joint('spine',(0,0,691),'hips')
joint('chest',center,'spine')
joint('neck',(0,0,1160))
joint('head',(0,-24,1210),'neck')
joint('Hatch',(0,-214,1159))
joint('Slide',(0,0,763))
joint('Tray',(0,0,761))
joint('Core',center,'Tray')
for side,i in [('left',1),('right',-1)]:
    x=416*i
    joint(side+'Shoulder',(i*234,0,1068))
    joint(side+'UpperArm',(x,6,1030),side+'Shoulder')
    joint(side+'LowerArm',(x,14,791),side+'UpperArm')
    joint(side+'Hand',(x,14,706),side+'LowerArm')
    joint(side+'Drum',(x,-380,587),side+'Hand')
    joint(side+'Sight',(x,-276,731),side+'Hand')
    joint(side+'UpperLeg',(i*207,0,548),'hips')
    joint(side+'LowerLeg',(i*207,0,339),side+'UpperLeg')
    joint(side+'Foot',(i*207,0,202),side+'LowerLeg')
    for j,(y,z) in enumerate([(-247,110),(-102,143),(91,155),(258,128)]):
        joint(side+'Wheel'+str(j),(i*207,y,z),side+'Foot')

def motions():
    frames=[min(f,206-f) for f in range(1,206)]
    tray={('Hatch','rotation'):[rot(X,-90*smooth(f,1,33)) for f in frames]}
    for key,d in [('Slide',.245),('Tray',.490)]:
        tray[key,'translation']=[-Y*(d*smooth(f,34,88)) for f in frames]
    cycle={}
    for side,i in [('left',1),('right',-1)]:
        def keys(key,axis,angle):
            qs=[rot(axis,angle(f/95)) for f in range(96)]
            qs[-1]=Q((-1,0,0,0)) if 'Wheel' in key else Q()
            cycle[side+key,'rotation']=qs
        keys('Hand',Z,lambda t:2.3*sin(2*pi*t)*i)
        keys('Sight',Z,lambda t:4*sin(4*pi*t)*i)
        keys('Drum',Y,lambda t:720*t*i)
        for j in range(4):keys('Wheel'+str(j),X,lambda t:360*t)
    return [('CoreTray',205,tray),('GunCycle',96,cycle)]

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
for f,label in [(1,'Stored'),(33,'Open'),(88,'Out'),(118,'Return'),(205,'Stored')]:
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