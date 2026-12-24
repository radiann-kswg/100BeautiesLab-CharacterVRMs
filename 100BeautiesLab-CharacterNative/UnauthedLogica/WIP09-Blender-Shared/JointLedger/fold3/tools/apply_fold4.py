# Write a fold plan (from fold.py) into a .blend: locations, turn-over rotations of the legs, clearance cuts, link bars, members.
# usage: python apply_fold.py <src.blend> <out.blend> <fold plan.pkl>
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
for bn,q in P.get('quat',{}).items():
    arm.pose.bones[bn].rotation_mode='QUATERNION';q=q.copy()
    for i in range(1,NF):
        if q[i]@q[i-1]<0: q[i]=-q[i]
    for i in range(4): setkeys(curve(bn,'rotation_quaternion',i),q[:,i])
# 1b. clearance cuts: what the turned-over leg would meet in the core pose is cut out of the leg part (1.2 mm of air)
import bmesh,math
def parts(bone): return [o for o in bpy.data.objects if o.type=='MESH' and len(o.vertex_groups)==1 and o.vertex_groups[0].name==bone and 'JointMember' not in o]
def weld(me):
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);nm=sum(1 for e in bm.edges if not e.is_manifold);vol=bm.calc_volume()*1e6;bm.free();me.update();return nm,vol
def harden(me,deg=30):
    bm=bmesh.new();bm.from_mesh(me);ed=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(deg)];bmesh.ops.split_edges(bm,edges=ed);bm.to_mesh(me);bm.free();me.update()
CL=0.0012;rep={};bytgt={}
import os
for c in (P.get('cuts',[]) if os.environ.get('FOLD_CUT') else []): bytgt.setdefault(c['target'],[]).append(c)   # off by default: the parts are open sheets, EXACT booleans destroy them
for tb,cl in bytgt.items():
    for tg in parts(tb):
        gname=tg.vertex_groups[0].name;nm0,v0=weld(tg.data);n0=len(tg.data.vertices)
        for c in cl:
            for src_o in parts(c['cutter']):
                me=src_o.data.copy();co=np.array([v.co[:] for v in me.vertices]);W=np.array(src_o.matrix_world);Ti=np.linalg.inv(np.array(tg.matrix_world))
                w=(np.c_[co,np.ones(len(co))]@(c['M']@W).T)[:,:3];ctr=(w.min(0)+w.max(0))/2;ext=np.maximum(w.max(0)-w.min(0),1e-6);w=ctr+(w-ctr)*((ext+2*CL)/ext)
                l=(np.c_[w,np.ones(len(w))]@Ti.T)[:,:3];me.vertices.foreach_set('co',l.ravel());me.update();weld(me)
                cu=bpy.data.objects.new('tmp_cut',me);s.collection.objects.link(cu);cu.vertex_groups.clear()
                m=tg.modifiers.new('cut','BOOLEAN');m.operation='DIFFERENCE';m.object=cu;m.solver='EXACT'
                bpy.context.view_layer.objects.active=tg
                for o in bpy.context.selected_objects: o.select_set(False)
                tg.select_set(True);bpy.ops.object.modifier_move_to_index(modifier='cut',index=0);bpy.ops.object.modifier_apply(modifier='cut')
                bpy.data.objects.remove(cu,do_unlink=True);bpy.data.meshes.remove(me)
        nm1,v1=weld(tg.data);harden(tg.data);tg.vertex_groups.clear();tg.vertex_groups.new(name=gname).add(list(range(len(tg.data.vertices))),1.0,'REPLACE')
        rep[tg.name]=dict(cuts=len(cl),verts=(n0,len(tg.data.vertices)),open_edges=(nm0,nm1),volume_cm3=(round(v0,1),round(v1,1)))
for k,v in rep.items(): print('cut',k,v)
# 1c. closed leg solids with the core-pose recesses (pocket.py) replace the open skins, same bone and material
if os.environ.get('FOLD_LEGS'):
    LP=pickle.load(open(os.environ['FOLD_LEGS'],'rb'))['parts']
    for bone,(name,v,t) in LP.items():
        ob=parts(bone);assert len(ob)==1,(bone,[o.name for o in ob]);o=ob[0];old=o.data;Ti=np.linalg.inv(np.array(o.matrix_world))
        me=bpy.data.meshes.new(old.name+'_closed');w=(np.c_[np.asarray(v)/1000,np.ones(len(v))]@Ti.T)[:,:3];me.from_pydata(w.tolist(),[],np.asarray(t).tolist());me.materials.append(old.materials[0]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.update()
        bm=bmesh.new();bm.from_mesh(me);ne=sum(1 for e in bm.edges if not e.is_manifold);bm.free();harden(me);o.data=me
        g=bone;o.vertex_groups.clear();o.vertex_groups.new(name=g).add(list(range(len(me.vertices))),1.0,'REPLACE');print('leg part',o.name,'verts',len(old.vertices),'->',len(me.vertices),'open edges before hardening',ne);bpy.data.meshes.remove(old)
# 1d. thick armour plates (chest_build.py) replace the open skins of the chest, back and frame: same bone, same material
def solid(o,bone,v,t):
    old=o.data;Ti=np.linalg.inv(np.array(o.matrix_world));me=bpy.data.meshes.new(old.name+'_plate');w=(np.c_[np.asarray(v)/1000,np.ones(len(v))]@Ti.T)[:,:3]
    me.from_pydata(w.tolist(),[],np.asarray(t).tolist());me.materials.append(old.materials[0]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.update()
    bm=bmesh.new();bm.from_mesh(me);ne=sum(1 for e in bm.edges if not e.is_manifold);bm.free();harden(me);o.data=me
    o.vertex_groups.clear();o.vertex_groups.new(name=bone).add(list(range(len(me.vertices))),1.0,'REPLACE');print('plate',o.name,'verts',len(old.vertices),'->',len(me.vertices),'open edges',ne);return old
LIKE={}
for bone,(v,t) in P.get('rep',{}).items():
    ob=parts(bone);assert len(ob)==1,(bone,[o.name for o in ob]);LIKE[bone]=ob[0].data.materials[0];solid(ob[0],bone,v,t)
# 2. link bars: one new bone each, child of the parent part's bone, pivot at the parent-side pin
bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
for b in P['bars']:
    eb=arm.data.edit_bones.new(b['name']);eb.head=Vector(b['head']);eb.tail=Vector(b['head'])+Vector(b['n'])*0.012;eb.parent=arm.data.edit_bones[b['parent']];eb.use_connect=False;eb.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
rest={b.name:np.array(b.matrix_local) for b in arm.data.bones}
for b in P['bars']:
    pb=arm.pose.bones[b['name']];pb.rotation_mode='QUATERNION';rb=rest[b['name']];rp=rest[b['parent']];prev=None;loc=np.zeros((NF,3));q=np.zeros((NF,4))
    for f in range(NF):
        L=np.linalg.inv((b['PSk'][f] if 'PSk' in b else b['Pp'][f]@np.linalg.inv(rp))@rb)@(b['Sk'][f]@rb);loc[f]=L[:3,3];qq=np.array(Matrix(L[:3,:3].tolist()).to_quaternion())
        if prev is not None and qq@prev<0: qq=-qq
        q[f]=qq;prev=qq
    assert b.get('slide') or np.abs(loc-loc[0]).max()<1e-6,(b['name'],np.abs(loc-loc[0]).max())   # a pure hinge about the pin
    for i in range(3): setkeys(curve(b['name'],'location',i),loc[:,i])
    for i in range(4): setkeys(curve(b['name'],'rotation_quaternion',i),q[:,i])
# 3. geometry
mat={'Rail':'v2_steel','Shoe':'v2_joint','Pin':'v2_brass','Link':'v2_steel'}
def add(name,bone,v,f,like=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(x) for x in v],[],[tuple(int(i) for i in t) for t in f]);me.update()
    o=bpy.data.objects.new(name,me);s.collection.objects.link(o);o.parent=arm;m=o.modifiers.new('Armature','ARMATURE');m.object=arm
    g=o.vertex_groups.new(name=bone);g.add(list(range(len(v))),1.0,'REPLACE');k=name.split(' ')[0];me.materials.append(like or bpy.data.materials[mat[k]])
    if like: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));harden(me);g.add(list(range(len(me.vertices))),1.0,'REPLACE')
    else: o['JointMember']=k
for m in P['static']: add(m['name'],m['bone'],m['v'],m['f'])
for b in P['bars']: add(b.get('geo',b['name']),b['name'],b['v'],b['f'],LIKE.get(b.get('like')))
print('re-baked bones',len(P['loc']),'| new link bones',len(P['bars']),'| member objects',len(P['static'])+len(P['bars']),'| bones now',len(arm.data.bones))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)
