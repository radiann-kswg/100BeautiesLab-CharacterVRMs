import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
import crown_logo
from collections import defaultdict
from export import export,lighting
start()
s=bpy.context.scene
s.render.fps=24
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
groups,pivots=study_parts()
hull=groups['Hull']
# Replace only the rear closure and vents. The front closure stays in place.
def midpoint(m):
    return sum((v.co for v in m.vertices),O.copy())/len(m.vertices)
hull.parts[:]=[m for m in hull.parts if not
    (m.name.startswith('Hull bridge closure') and midpoint(m).y>931 or
     m.name.startswith('Hull vent') and midpoint(m).z<1100)]
for sign in (-1,1):
    door=Carrier('Hatch'+('L' if sign==1 else 'R'))
    door.box('panel',(sign*96,1181,862.5),(190,8,413),A,3)
    for k in range(5):
        door.box('vent',(sign*116,1190,778+45*k),(149,24,19),D,4)
    for z in (718,1010):
        door.pin('knuckle',(sign*191,1176,z),5,43,D,Z,12)
        hull.box('hinge lug',(sign*198,1170,z+27),(23,11,9),A,2)
tray=Carrier('Tray')
tray.box('bed',(0,931,686.1),(354,375,14),A,4)
for sign in (-1,1):
    tray.box('skid',(sign*122,931,675),(32,368,8),D,2)
    tray.box('trim',(sign*172,931,693),(9,349,6),D,2)
    tray.box('stripe',(sign*172,931,696),(6,232,3),P,1)
rail=Carrier('Slide')
for sign in (-1,1):
    rail.box('rail',(sign*122,967,664.9),(37,414,11.8),D,3)
    hull.box('rail seat',(sign*122,966,656.5),(44,410,4),A,1)
# Planar raised mark, same paths as the spherical stamp.
deck=groups['Spine']
for shape in crown_logo.ET.parse(crown_logo.SOURCE).findall('{http://www.w3.org/2000/svg}path'):
    pts=crown_logo.outline(shape)
    npts=len(pts)
    deck.mesh('crest '+shape.attrib['id'],[(x*4.5,y*4.5-1086.5,z) for z in (704,708) for x,y in pts],
        [tuple(range(npts)),tuple(range(npts,2*npts))]+[(a,b,b+npts,a+npts) for a in range(npts) for b in [(a+1)%npts]],D)
textmesh(hull,'АМ-ЛГ 755ИУ.ИД1',285,53,lambda x,y,z:V((x,-1382.5-z*5,559+y)),A)
# Four isolated material zones on the actual sill. Keep its outer bevel.
readout=groups['Readout']
sill=next(m for m in readout.parts if m.name.startswith('Readout bevelled'))
readout.parts.remove(sill)
for bit,x in zip((8,4,2,1),(-132,-44,44,132)):
    group=groups['Slot'+str(bit)]
    bm=bmesh.new()
    bm.from_mesh(sill)
    for limit,direction in [(x-44,-1),(x+44,1)]:
        if abs(limit)==176:continue
        cut=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=(limit,0,0),plane_no=(direction,0,0),clear_outer=True)
        edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid]
        bmesh.ops.holes_fill(bm,edges=edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    m=bpy.data.meshes.new(group.key+' sill')
    bm.to_mesh(m);bm.free()
    m.materials.append(material('Spill'))
    group.parts.append(m)

# One armature. All bone axes are parallel in bind space.
bind={};parents={}
def joint(key,xyz,parent='chest'):
    bind[key]=V(xyz)*.001
    parents[key]=parent
joint('hips',(0,0,450),None)
joint('spine',(0,0,520),'hips')
joint('chest',(0,0,610),'spine')
joint('neck',(0,931,1080))
joint('head',(0,931,1206),'neck')
pods={}
for side,sign in [('left',1),('right',-1)]:
    parent='chest'
    for i,part in enumerate(['Shoulder','UpperArm','LowerArm','Hand']):
        joint(side+part,(sign*(12+i*14),0,613),parent)
        parent=side+part
    for j in (-1,1):
        prefix=side+('Rear' if j>0 else '')
        pods['Pod%d%d'%(sign,j)]=prefix
        joint(prefix+'UpperLeg',(sign*319,j*585,480),'hips')
        joint(prefix+'LowerLeg',(sign*630,j*748,588),prefix+'UpperLeg')
        joint(prefix+'Foot',(sign*734,j*861,321),prefix+'LowerLeg')
    joint('Hatch'+('L' if sign==1 else 'R'),(sign*191,1176,862))
joint('Slide',(0,967,665))
joint('Tray',(0,931,686))
joint('Core',center,'Tray')
for i,p in enumerate(pivots):joint('Rocker'+str(i),p)

def motions():
    traykeys={}
    frames=[min(f,206-f) for f in range(1,206)]
    for key,sign in [('HatchL',-1),('HatchR',1)]:
        traykeys[key,'rotation']=[rot(Z,sign*90*smooth(f,1,33)) for f in frames]
    for key,travel in [('Slide',.292),('Tray',.584)]:
        traykeys[key,'translation']=[Y*(travel*smooth(f,34,88)) for f in frames]
    cycle={('Rocker'+str(i),'rotation'):[rot(X,-74*state(f)[1][i]) for f in range(480)] for i in range(10)}
    return [('CoreTray',205,traykeys),('TurretCycle',480,cycle)]

# Merge parts with the same bone, region and finish. Keep part ranges for audits.
data=defaultdict(list)
def add(key,area,mat,label,v,f):
    data[key,area,mat].append((label,np.asarray(v),np.asarray(f)))
for name,group in groups.items():
    for m in group.parts:
        mid=midpoint(m)
        key='chest'
        area=name
        trans=M.Translation(group.at(0))
        if name in pods:key=pods[name]+'Foot'
        if name in ('HatchL','HatchR','Tray','Slide'):key=name
        if name=='Hull':
            if m.name.startswith(('Hull strut','Hull piston','Hull sleeve','Hull boot','Hull knee','Hull bearing','Hull lock','Hull ankle')) or (abs(mid.x)>700 and 300<mid.z<690 and abs(mid.y)>650 and m.name.startswith(('Hull rivet','Hull hex'))):
                leg=pods['Pod%d%d'%(1 if mid.x>0 else -1,1 if mid.y>0 else -1)]
                key=leg+('LowerLeg' if abs(mid.x)>590 else 'UpperLeg')
            elif mid.z>1140:key='head'
            elif m.name.startswith(('Hull pin','Hull hinge','Hull well','Hull runner','Hull pivot')):area='Mount'
            elif m.name.startswith('Hull mark'):area='Plate'
        if m.name.startswith('Spine crest'):area='Crest'
        if name.startswith('Rocker'):
            key=name
            trans=M.Translation(pivots[int(name[-1])])@M.Rotation(pi/2,4,'X')
        vs=np.array([trans@v.co for v in m.vertices])
        m.calc_loop_triangles()
        faces=np.array([t.vertices[:] for t in m.loop_triangles])
        ids=np.array([t.material_index for t in m.loop_triangles])
        if name.startswith('Console') and 'enamel' in m.name:
            # Remove coincident opposite triangle pairs left by the Boolean graver.
            _,weld=np.unique(np.asarray(vs*.001,'f'),axis=0,return_inverse=True)
            mapped=weld.ravel()[faces]
            _,idx,counts=np.unique(np.sort(mapped,axis=1),axis=0,return_inverse=True,return_counts=True)
            keep=counts[idx.ravel()]==1
            if not keep.all():
                for pair in np.unique(idx.ravel()[~keep]):
                    a,b=mapped[idx.ravel()==pair]
                    assert any(np.array_equal(a,np.roll(b[::-1],n)) for n in range(3))
                faces=faces[keep];ids=ids[keep]
        for idx in np.unique(ids):
            mat=m.materials[idx].name
            if name.startswith('Slot'):mat=name
            if name.startswith(('Digit','Console','Rocker')) and mat in ('Nickel','Neon',B):
                mat=('Gas' if mat=='Neon' else 'Wire')+name[-1]
            tris=faces[ids==idx]
            add(key,area,mat,m.name,vs,tris)
# Retain complete parts on the outside, including recessed panels, crown and markings.
normal=list(core())
visible=keep_core(normal)
for name,v,f,mat in normal:
    if name in visible:
        add('Core','Core',mat,name,v+center,f)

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
materials=lighting(data)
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
    m=bpy.data.meshes.new(key+' '+area+' '+mat)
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
    if mat.startswith('Slot'):
        x={8:-132,4:-44,2:44,1:132}[int(mat[4:])]
        uv=m.uv_layers.new()
        for loop in m.loops:
            a,b,z=m.vertices[loop.vertex_index].co*1000
            # Two halves of the emission map, with a dark border around the foot.
            u=.5+(a-x)/116
            w=(.73+(z-760)/34 if ranges[0][2]>loop.index//3 else .22+(b+754)/54)
            uv.data[loop.index].uv=(u,1-w)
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