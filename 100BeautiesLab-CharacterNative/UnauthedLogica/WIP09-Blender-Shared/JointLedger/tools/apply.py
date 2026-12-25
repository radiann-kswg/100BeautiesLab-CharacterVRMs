# Write a joint plan (from build.py) into a .blend: re-bake the parts' locations, add link bars (new bones) and rails/shoes/pins.
# usage: python apply.py <src.blend> <out.blend> <plan.pkl>
import bpy,sys,pickle,numpy as np
from mathutils import Matrix,Vector
src,out,pk=sys.argv[1:4];P=pickle.load(open(pk,'rb'))
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene;arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];act=arm.animation_data.action
cb=[c for l in act.layers for st in l.strips for c in st.channelbags][0];NF=205
def curve(bone,prop,i):
    dp='pose.bones["%s"].%s'%(bone,prop);fc=cb.fcurves.find(dp,index=i)
    if fc is None: fc=cb.fcurves.new(dp,index=i,group_name=bone)
    return fc
def setkeys(fc,vals):
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0],fast=True)
    fc.keyframe_points.add(NF);co=np.empty(NF*2);co[0::2]=np.arange(1,NF+1);co[1::2]=vals;fc.keyframe_points.foreach_set('co',co)
    for k in fc.keyframe_points: k.interpolation='LINEAR'
    fc.update()
# 1. existing bones: location only (orientation relative to the parent is unchanged)
for bn,loc in P['loc'].items():
    for i in range(3): setkeys(curve(bn,'location',i),loc[:,i])
# 2. link bars: one new bone each, child of the parent part's bone, pivot at the parent-side pin
bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
for b in P['bars']:
    eb=arm.data.edit_bones.new(b['name']);eb.head=Vector(b['head']);eb.tail=Vector(b['head'])+Vector(b['n'])*0.012;eb.parent=arm.data.edit_bones[b['parent']];eb.use_connect=False;eb.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
rest={b.name:np.array(b.matrix_local) for b in arm.data.bones}
for b in P['bars']:
    pb=arm.pose.bones[b['name']];pb.rotation_mode='QUATERNION';rb=rest[b['name']];rp=rest[b['parent']];prev=None;loc=np.zeros((NF,3));q=np.zeros((NF,4))
    for f in range(NF):
        L=np.linalg.inv(b['Pp'][f]@np.linalg.inv(rp)@rb)@(b['Sk'][f]@rb);loc[f]=L[:3,3];qq=np.array(Matrix(L[:3,:3].tolist()).to_quaternion())
        if prev is not None and qq@prev<0: qq=-qq
        q[f]=qq;prev=qq
    assert np.abs(loc-loc[0]).max()<1e-6,(b['name'],np.abs(loc-loc[0]).max())   # a pure hinge about the pin
    for i in range(3): setkeys(curve(b['name'],'location',i),loc[:,i])
    for i in range(4): setkeys(curve(b['name'],'rotation_quaternion',i),q[:,i])
# 3. geometry
mat={'Rail':'v2_steel','Shoe':'v2_joint','Pin':'v2_brass','Link':'v2_steel'}
def add(name,bone,v,f):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(x) for x in v],[],[tuple(int(i) for i in t) for t in f]);me.update()
    o=bpy.data.objects.new(name,me);s.collection.objects.link(o);o.parent=arm;m=o.modifiers.new('Armature','ARMATURE');m.object=arm
    g=o.vertex_groups.new(name=bone);g.add(list(range(len(v))),1.0,'REPLACE');me.materials.append(bpy.data.materials[mat[name.split(' ')[0]]]);o['JointMember']=name.split(' ')[0]
for m in P['static']: add(m['name'],m['bone'],m['v'],m['f'])
for b in P['bars']: add(b['name'],b['name'],b['v'],b['f'])
print('re-baked bones',len(P['loc']),'| new link bones',len(P['bars']),'| member objects',len(P['static'])+len(P['bars']),'| bones now',len(arm.data.bones))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)
