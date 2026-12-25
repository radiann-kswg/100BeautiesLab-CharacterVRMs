# write a jointed plan (plan.py) into a .blend   usage: apply.py <src.blend> <out.blend> <plan.pkl>
import bpy,sys,pickle,math,bmesh,numpy as np
from mathutils import Matrix,Vector
src,out,pk=sys.argv[1:4];P=pickle.load(open(pk,'rb'));NF=205
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene;arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];act=arm.animation_data.action
cb=[c for l in act.layers for st in l.strips for c in st.channelbags][0]
def curve(b,prop,i):
    dp='pose.bones["%s"].%s'%(b,prop);fc=cb.fcurves.find(dp,index=i);return fc or cb.fcurves.new(dp,index=i,group_name=b)
def setkeys(fc,vals):
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0],fast=True)
    fc.keyframe_points.add(NF);co=np.empty(NF*2);co[0::2]=np.arange(1,NF+1);co[1::2]=vals;fc.keyframe_points.foreach_set('co',co);fc.keyframe_points.foreach_set('interpolation',[1]*NF);fc.update()
def keys(bn,M):       # M: (NF,4,4) local pose matrices
    loc=M[:,:3,3];q=np.array([Matrix(m[:3,:3].tolist()).to_quaternion()[:] for m in M])
    for i in range(1,NF):
        if q[i]@q[i-1]<0: q[i]=-q[i]
    arm.pose.bones[bn].rotation_mode='QUATERNION'
    for fc in [c for c in cb.fcurves if c.data_path=='pose.bones["%s"].rotation_euler'%bn]: cb.fcurves.remove(fc)
    for i in range(3): setkeys(curve(bn,'location',i),loc[:,i])
    for i in range(4): setkeys(curve(bn,'rotation_quaternion',i),q[:,i])
def harden(me,deg=30):
    bm=bmesh.new();bm.from_mesh(me);ed=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(deg)];bmesh.ops.split_edges(bm,edges=ed);bm.to_mesh(me);bm.free();me.update()
def fill(o,bone,v,t,mat,smooth):
    Ti=np.linalg.inv(np.array(o.matrix_world));me=bpy.data.meshes.new(o.name);w=(np.c_[np.asarray(v),np.ones(len(v))]@Ti.T)[:,:3];me.from_pydata(w.tolist(),[],np.asarray(t).tolist());me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update()
    if smooth: harden(me)
    o.data=me;o.vertex_groups.clear();o.vertex_groups.new(name=bone).add(list(range(len(me.vertices))),1.0,'REPLACE')
# new bones
bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT');Ai=np.linalg.inv(np.array(arm.matrix_world))
for b in P['bones']:
    eb=arm.data.edit_bones.new(b['name']);h=(Ai@np.r_[b['head'],1])[:3];eb.head=Vector(h);eb.tail=Vector(h+Ai[:3,:3]@np.array([0,0,.012]));eb.parent=arm.data.edit_bones[b['parent']];eb.use_connect=False;eb.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
rest={b.name:np.array(b.matrix_local) for b in arm.data.bones};A=np.array(arm.matrix_world);par={b.name:b.parent.name if b.parent else None for b in arm.data.bones}
# armature-space pose matrices: moved bones from the plan (world displacement W of the standing geometry), the others from their own keys
W={k:np.asarray(v) for k,v in P['W'].items()};stand={n:np.asarray(m) for n,m in P['stand'].items()};loc0=P['local'];order=[b.name for b in arm.data.bones];PM={}
for n in order:
    p=par[n]
    if n in W: PM[n]=np.einsum('ij,fjk,kl->fil',Ai,W[n],A@stand.get(n,rest[n]))
    base=np.broadcast_to(rest[n],(NF,4,4)) if p is None else PM[p]@(np.linalg.inv(rest[p])@rest[n])
    if n in W: keys(n,np.linalg.inv(base)@PM[n])
    else: PM[n]=base@loc0[n]
# meshes
mats={'Rail':'v2_steel','Shoe':'v2_joint','Pin':'v2_brass','Link':'v2_steel','Lid':'v2_joint'};one=0
for m in P['meshes']:
    o=bpy.data.objects.get(m['obj']) if m['obj'] else None
    mat=(o.data.materials[0] if o else bpy.data.materials[mats[m['kind']]])
    if o: one=max(one,len(o.data.materials))
    if o and m.get('keep'):
        if len(m['v']): fill(o,m['bone'],m['v'],m['t'],mat,True)
        else: o.hide_render=True;o.hide_viewport=True
        continue
    n=bpy.data.objects.new(m['name'],bpy.data.meshes.new(m['name']));s.collection.objects.link(n);n.parent=arm;md=n.modifiers.new('Armature','ARMATURE');md.object=arm;bpy.context.view_layer.update();fill(n,m['bone'],m['v'],m['t'],mat,bool(o) or m.get('smooth',False))
    if not o: n['JointMember']=m['kind']
print('materials per object at most',one,'| moved bones',len(W),'new bones',len(P['bones']),'meshes',len(P['meshes']))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)
