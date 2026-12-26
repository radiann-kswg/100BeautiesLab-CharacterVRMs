"""Make the two armless WIP17 variants from the checked jointed sources.
All dimensions below are millimetres in the stowed frame. The display, case,
number, maker's part code and piston ends move on just one bone per side.
"""
from pathlib import Path
import sys, math, re, json
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
U=Path(__file__).resolve().parents[2]
fit=U/'WIP17-FitStudy'
out,font,*units=sys.argv[sys.argv.index('--')+1:]
out=Path(out).resolve()
if not hasattr(bpy.types.Armature,'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
bpy.context.preferences.filepaths.save_version=0

def matrix(name):
    p=rig.pose.bones[name]
    return p.matrix@p.bone.matrix_local.inverted()

def attach(key,v,f,mat,group):
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata((np.asarray(v)/1000).tolist(),[],f)
    mesh.update()
    mesh.materials.append(bpy.data.materials[mat])
    mesh.transform(matrix(group).inverted())
    ob=bpy.data.objects.new(key,mesh)
    s.collection.objects.link(ob)
    ob.vertex_groups.new(name=group).add(list(range(len(v))),1,'REPLACE')
    ob.modifiers.new('Rigid','ARMATURE').object=rig
    return ob

def casting(label,bm,mat,bevel=0,group=None):
    if sg<0:
        for v in bm.verts:v.co.x*=-1
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bevel:
        edges=[e for e in bm.edges if e.calc_face_angle()>.16]
        if edges:bmesh.ops.bevel(bm,geom=edges,offset=bevel,segments=3,affect='EDGES',clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),label
    bm.verts.index_update()
    ob=attach(prefix+label,[v.co[:] for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],mat,group or slide)
    bm.free()
    return ob

def box(label,x,y,z,w,d,h,mat,edge=1,group=None):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bmesh.ops.scale(bm,vec=(w,d,h),verts=list(bm.verts))
    bmesh.ops.translate(bm,vec=(x,y,z),verts=list(bm.verts))
    return casting(label,bm,mat,min(edge,min(w,d,h)*.38),group)

def lathe(label,y,z,profile,mat,group=None):
    bm=bmesh.new()
    rings=[[bm.verts.new((x,y+r*math.cos(j*math.pi/12),z+r*math.sin(j*math.pi/12))) for j in range(24)]for x,r in profile]
    for row,nxt in zip(rings,rings[1:]+rings[:1]):
        for i in range(24):bm.faces.new([row[i-1],row[i],nxt[i],nxt[i-1]])
    return casting(label,bm,mat,0,group)

def print_legend(text,label,centre,w,h,mat,top=False):
    fontdata=bpy.data.curves.new('Press','FONT')
    fontdata.font=face;fontdata.body=text;fontdata.resolution_u=4;fontdata.size=100
    obj=bpy.data.objects.new('Press',fontdata);s.collection.objects.link(obj)
    bpy.context.view_layer.update()
    me=obj.to_mesh();me.calc_loop_triangles()
    verts=np.asarray([p.co[:2] for p in me.vertices])
    f=[list(t.vertices) for t in me.loop_triangles]
    obj.to_mesh_clear();bpy.data.objects.remove(obj,do_unlink=True)
    v=(verts-(verts.min(0)+verts.max(0))*.5)*min(np.array((w,h))/np.ptp(verts,axis=0))
    X,Y,Z=centre
    pos=[(X-b,Y+a,Z) if top else (X+a,Y,Z+b) for a,b in v]
    attach(prefix+label,pos,f,mat,slide)

def add_slide(parent):
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    k=rig.data.edit_bones.new(slide)
    k.head=(sg*.12,0,.355);k.tail=(sg*.12,.012,.355)
    k.parent=rig.data.edit_bones[parent]
    k.use_connect=False;k.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    # Side rails lead the hips at the start of deployment, then seat in the flank.
    frame=np.minimum(np.arange(1,206),np.arange(205,0,-1))
    def ramp(lo,hi):
        t=np.clip((frame-lo)/(hi-lo),0.,1.)
        return t*t*(3-2*t)
    delta=sg*(14*ramp(1,9)-18*ramp(16,29))
    c=curves.new('pose.bones["'+slide+'"].location',index=0,group_name=slide)
    c.keyframe_points.add(205)
    c.keyframe_points.foreach_set('co',np.c_[np.arange(1,206),delta*.001].ravel())
    c.keyframe_points.foreach_set('interpolation',[1]*205)
    c.update()
    s.frame_set(1);bpy.context.view_layer.update()

def flank():
    # Chamfered upper and lower facets share a single casting. The flat strip
    # at the top carries the part number. Curved leg shells close underneath.
    bm=bmesh.new()
    for x,ylo,yhi,zlo,zhi in [
        (107,-74,69,185,241),(109,-58,57,177,259),
        (113,-46,46,164,265),(124,-46,46,146,265),
        (126,-67,67,145,247),(130,-74,69,170,238),
        (138,-74,67,185,226),(144,-66,63,151,230),
        (148,-50,49,138,231),(155,-46,46,149,221),
        (158,-42,42,157,209)]:
        for y in (ylo,yhi):
            for z in (zlo,zhi):bm.verts.new((x,y,z))
    hull=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    orphan=[v for v in bm.verts if not v.link_faces]
    if orphan:bmesh.ops.delete(bm,geom=orphan,context='VERTS')
    casting('cheek',bm,'v2_ivory',2.2)
    # Rectangular displays seat in one dark bezel. No light or pin animates separately.
    box('display rim',157.5,0,184,7,90,41,'v2_dark',2.5)
    box('inlay',161,0,184,2,82,34,'v2_black',.7)
    box('sill',155.5,0,158,4,73,3,'v2_brass',1)
    for i in range(-3,4):
        box('cooling '+str(i),154.8,i*8,149.5,3,4.2,7,'v2_dark',1)
    for y in (-40,40):
        for z in (169,199):
            lathe('fastener '+str((y,z)),y,z,[(160,2.1),(161.7,2.1),(162.2,1.7),(162.2,.8),(160,.8)],'v2_brass')
    box('number seat',125.2,-74.7,213,32,3,23,'v2_black' if n=='182' else 'v2_white',1)
    print_legend(n,'serial',(sg*125.2,-76.26,213),29.5,16,'v2_white' if n=='182' else 'v2_dark')
    if sg>0:
        print_legend('AM-LG 7274IS'+n,'part code',(118.5,0,265.08),81,7.5,'Burnt umber',True)
    for i in range(8):
        stem=side+' pin%02d'%i
        seat=parts['Seat '+stem]
        # Preserve the spacing between the original seat and its coloured contact.
        center=(seat[0].max(0)+seat[0].min(0))/2
        r=np.array(Matrix.Rotation(sg*math.pi/2,3,'Z'))
        for key,kind in [('Seat '+stem,'seat'),('V2_'+stem,'signal')]:
            v,f,mat=parts[key]
            q=(v-center)@r.T+[sg*162,(3.5-i)*10,184]
            attach(prefix+kind+'%02d'%i,q,f,mat,slide)
    # Two hollow tapered guide bushes seated in the moving torso half.
    # Matching steel rods remain keyed into the casting across the whole stroke.
    box('mount',70,14,243,6.5,57,19,'v2_dark',2,base)
    for y in (-5,33):
        lathe('bush '+str(y),y,243,[(73,7),(94,7),(96,6),(96,4.45),(73,4.45)],'v2_dark',base)
        lathe('rim '+str(y),y,243,[(92,7.4),(94,7.4),(94,6.8),(92,6.8)],'v2_brass',base)
        lathe('ram '+str(y),y,243,[(78.5,4),(110,4),(110,2.7),(78.5,2.7)],'v2_brass')
        lathe('socket '+str(y),y,243,[(101,7),(110,7),(110,3.7),(101,3.7)],'v2_dark')

def return_leaf():
    hinge='Louvre pivot '+side
    fixed='Cheek '+side
    inv=matrix(fixed).inverted()
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    k=rig.data.edit_bones.new(hinge)
    k.head=(0,0,0);k.tail=(0,.02,0)
    k.parent=rig.data.edit_bones[fixed]
    k.matrix=inv@Matrix.Translation((sg*.074,-.094,.215))
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    f=np.minimum(np.arange(1,206),np.arange(205,0,-1))
    u=np.clip((f-7)/19,0,1)
    ang=sg*(math.pi/2)*u*u*(3-2*u)
    for j,t in enumerate([np.cos(ang/2),np.zeros(205),np.zeros(205),np.sin(ang/2)]):
        c=curves.new('pose.bones["'+hinge+'"].rotation_quaternion',index=j,group_name=hinge)
        c.keyframe_points.add(205)
        c.keyframe_points.foreach_set('co',np.c_[np.arange(1,206),t].ravel())
        c.keyframe_points.foreach_set('interpolation',[1]*205);c.update()
    s.frame_set(1);bpy.context.view_layer.update()
    # Cheek-mounted vertical hinge with a drilled barrel and two end bearings.
    box('return jamb',66.7,-94,215,7.4,5,85,'v2_ivory',1.0,fixed)
    for h in (178,252):box('knuckle '+str(h),69,-94,h,6,4.2,7,'v2_ivory',.6,fixed)
    def ring(name,lo,hi,r,R,bind):
        bm=bmesh.new()
        rings=[[bm.verts.new((74+rr*math.cos(i*math.pi/12),-94+rr*math.sin(i*math.pi/12),h)) for i in range(24)] for rr,h in [(R,lo),(R,hi),(r,hi),(r,lo)]]
        for a,b in zip(rings,rings[1:]+rings[:1]):
            for i in range(24):bm.faces.new([a[i-1],a[i],b[i],b[i-1]])
        casting(name,bm,'v2_brass' if 'pin' in name else 'v2_dark',.23,bind)
    ring('return pin',172,258,.65,1.5,fixed)
    ring('return bottom',173,183,1.4,3.4,fixed)
    ring('return top',247,257,1.4,3.4,fixed)
    ring('return bearing',183.5,246.5,1.8,3.3,hinge)
    box('return leaf',91,-94,215,29,4.0,62,'v2_ivory',1.3,hinge)
    box('return inset',91,-96,213,19,1.6,35,'v2_dark',.6,hinge)
    for k in range(4):
        box('louvre '+str(k+1),91,-97,203+k*7,16,1.5,3.5,'v2_steel' if 'v2_steel' in bpy.data.materials else 'v2_ivory',.5,hinge)
    box('hinge stripe',91,-96,240,22,1.5,2.2,'v2_brass',.4,hinge)

for n in units:
    tag='7274IS'+n
    target=out/tag/(tag+'-jointed.blend')
    assert n in ('182','382') and not target.exists()
    src=(U/'WIP09-Blender-Shared/JointLedger/series/182' if n=='182' else fit/'Pilot-382'/tag)/(tag+'-jointed.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.frame_set(88);bpy.context.view_layer.update()
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    face=bpy.data.fonts.load(str(Path(font).resolve()))
    meta=rig.data.vrm_addon_extension.vrm1.meta
    meta.vrm_name=tag+' / WIP17 A';meta.version='WIP17-A'
    curves=rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    arms={p.name for p in rig.pose.bones if any(re.fullmatch('(left|right)(Shoulder|UpperArm|LowerArm|Hand)',q.name) for q in [p,*p.parent_recursive])}
    arms.update(('Sleeve L','Sleeve R','Shoe wrist L','Shoe wrist R'))
    parts={}
    for ob in list(s.objects):
        if ob.type!='MESH':continue
        group=ob.vertex_groups[0].name if ob.vertex_groups else ''
        if re.match(r'^(V2_|Seat )[LR] pin\d\d$',ob.name):
            m=matrix(group)@ob.matrix_world
            v=np.array([(m@p.co)[:] for p in ob.data.vertices])*1000
            parts[ob.name]=(v,[list(f.vertices) for f in ob.data.polygons],ob.active_material.name)
        if group in arms or ob.name.startswith('Shoe shoulder bearing') or ob.hide_render or ob.hide_viewport:
            bpy.data.objects.remove(ob,do_unlink=True)
    assert len(parts)==32,len(parts)
    for c in list(curves):
        if c.data_path.split('"')[1] in arms:curves.remove(c)
    for k in arms:rig.pose.bones[k].matrix_basis=Matrix.Identity(4)
    s.frame_set(1);bpy.context.view_layer.update()
    for sg,side,base in [(1,'L','Guide004'),(-1,'R','Guide003')]:
        prefix='Flank '+side+' '
        slide='Side panel '+side
        add_slide(base)
        flank()
        return_leaf()
    if n=='182':
        # Match the already corrected pilot at subframes.
        lift={}
        for key,mm in json.loads((fit/'host-space.json').read_text())['units']['382']['sampled_lift_mm'].items():
            for t in (math.floor(float(key)),math.ceil(float(key))):
                for j in (t,206-t):lift[j]=max(lift.get(j,0),mm+.003)
        c=curves.find('pose.bones["hips"].location',index=1)
        for j,h in lift.items():c.keyframe_points[j-1].co.y+=h*.001
        c.update()
    for o in s.objects:
        if o.type=='MESH':assert o.vertex_groups[0].name not in arms
    s['source']=src.name
    s['display']='8 original contacts per side, attached to the torso'
    s.frame_set(88);bpy.context.view_layer.update()
    target.parent.mkdir(parents=True)
    bpy.data.fonts.remove(face)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)=={'FINISHED'}
