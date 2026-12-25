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
dest.mkdir(exist_ok='trial' in sys.argv,parents=True)
data=defaultdict(list)
def add(key,mat,label,v,f):
    data[key,key,mat].append((label,np.asarray(v),np.asarray(f)))
palette=assemble(add)
for name,v,f,mat in core():
    p=np.asarray((v+center)*.001,'f')
    a,b,c=p[f].transpose(1,0,2)
    keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14
    add('Core',mat,name,v+center,f[keep])

bind={};parents={}
def joint(key,xyz,parent='chest'):
    bind[key]=V(xyz)*.001
    parents[key]=parent
joint('hips',(0,0,766),None)
joint('spine',(0,0,822),'hips')
joint('chest',center,'spine')
joint('Hatch',(0,-214,1158))
joint('neck',(0,-304,972),'Hatch')
joint('head',(0,-433,958),'neck')
joint('Slide',(0,0,765))
joint('Tray',(0,0,760))
joint('Core',center,'Tray')
for side,i in [('left',1),('right',-1)]:
    joint(side+'Shoulder',(i*234,0,970))
for i,t in legs:
    hip,knee=points(i,t)
    upper,lower,foot=limb(i,t)
    joint(upper,hip,('left' if i>0 else 'right')+'Shoulder' if t<0 else 'hips')
    joint(lower,knee,upper)
    joint(foot,(knee.x,knee.y,260),lower)

def motions():
    frames=[min(f,206-f) for f in range(1,206)]
    tray={('Hatch','rotation'):[rot(X,-90*smooth(f,1,33)) for f in frames]}
    for key,d in [('Slide',.245),('Tray',.490)]:
        tray[key,'translation']=[-Y*(d*smooth(f,34,88)) for f in frames]
    cycle={}
    for j,(i,t) in enumerate(legs):
        hip,knee=points(i,t)
        axis=(hip-knee).normalized()
        lower=limb(i,t)[1]
        # Smooth extension with a slight twist. Only one ram retracts at once.
        u=[min(1,max(0,(f-24*j-1)/21)) for f in range(96)]
        lift=[sin(pi*a)**2 if 0<a<1 else 0 for a in u]
        cycle[lower,'translation']=[axis*(.024*h) for h in lift]
        cycle[lower,'rotation']=[rot(axis,i*t*1.5*h) for h in lift]
    return [('CoreTray',205,tray),('BladeCycle',96,cycle)]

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