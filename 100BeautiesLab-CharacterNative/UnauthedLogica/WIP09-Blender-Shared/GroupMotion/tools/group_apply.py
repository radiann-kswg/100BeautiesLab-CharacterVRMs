# Apply a grouping plan to a .blend: small parts ride with (or are fixed to) a large part instead of travelling alone.
# usage: python group_apply.py <src.blend> <out.blend> <group.pkl from group.py>
import bpy,sys,pickle,numpy as np
from mathutils import Matrix
src,out,pk=sys.argv[1:4];G=pickle.load(open(pk,'rb'));mode,anchor,X=G['mode'],G['anchor'],G['X']
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene;arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];act=arm.animation_data.action
def bags(): return [cb for l in act.layers for st in l.strips for cb in st.channelbags]
A=np.array(arm.matrix_world);Ai=np.linalg.inv(A);S=np.diag([1000,1000,1000,1.]);Si=np.diag([.001,.001,.001,1.])
rest={b.name:np.array(b.matrix_local) for b in arm.data.bones};par={b.name:(b.parent.name if b.parent else None) for b in arm.data.bones}
ch=[b for b,m in mode.items() if m in('sync','ride','fuse')];need=set(ch)|{anchor[b] for b in ch}|{par[b] for b in ch if par[b]}
NF=205;pose={}
for f in range(1,NF+1):
    s.frame_set(f);pose[f]={n:np.array(arm.pose.bones[n].matrix) for n in need}
skin=lambda n,f:pose[f][n]@np.linalg.inv(rest[n])
# the return half must mirror the deploy half (frame f <-> 206-f)
mir=max(np.abs(pose[f][n]-pose[206-f][n]).max() for n in need for f in range(118,206));print('mirror error of source (m)',mir);assert mir<1e-5
def dep(f): return f if f<=88 else (88 if f<118 else 206-f)
# 1. fuse: bind the meshes to the anchor bone (standing pose unchanged), drop the bone
nf=0;gone=[]
for b in [b for b in ch if mode[b]=='fuse']:
    a=anchor[b];T=np.linalg.inv(skin(a,88))@skin(b,88)
    for o in [o for o in bpy.data.objects if o.type=='MESH' and [g.name for g in o.vertex_groups]==[b]]:
        Mo=np.array(o.matrix_world);M=np.linalg.inv(Mo)@A@T@Ai@Mo;o.data.transform(Matrix(M.tolist()));o.data.update();o.vertex_groups[0].name=a;nf+=1
    gone.append(b)
# 2. sync / ride: re-bake the bone's local location so that the part follows the planned path
nb=0
for b in [b for b in ch if mode[b] in('sync','ride')]:
    pb=arm.pose.bones[b];p=par[b];pre='pose.bones["%s"].'%b
    L={}
    for f in range(1,89):
        Sk=Ai@Si@X[f][b]@S@A      # planned skin matrix in armature space
        Pp=(pose[f][p]@np.linalg.inv(rest[p])@rest[b]) if p else rest[b]
        L[f]=np.linalg.inv(Pp)@Sk@rest[b]
        assert np.abs(L[f][:3,:3]-np.linalg.inv(rest[b])[:3,:3]@np.linalg.inv(pose[1][p]@np.linalg.inv(rest[p]))[:3,:3]@(Ai@Si@X[1][b]@S@A)[:3,:3]@rest[b][:3,:3]).max()<1e-4,(b,f)   # rotation part constant
    fcs={(fc.data_path[len(pre):],fc.array_index):fc for cb in bags() for fc in cb.fcurves if fc.data_path.startswith(pre)}
    cb0=bags()[0]
    for i in range(3):
        fc=fcs.get(('location',i)) or cb0.fcurves.new(pre+'location',index=i)
        while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0],fast=True)
        fc.keyframe_points.add(NF)
        for f in range(1,NF+1):
            k=fc.keyframe_points[f-1];k.co=(f,L[dep(f)][i,3]);k.interpolation='LINEAR'
        fc.update()
    nb+=1
if gone:
    bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    for b in gone: arm.data.edit_bones.remove(arm.data.edit_bones[b])
    bpy.ops.object.mode_set(mode='OBJECT')
    for cb in bags():
        for fc in [c for c in cb.fcurves if any(c.data_path.startswith('pose.bones["%s"].'%b) for b in gone)]: cb.fcurves.remove(fc)
print('fused objects',nf,'bones removed',gone,'| re-baked bones',nb,'| bones now',len(arm.data.bones))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)
