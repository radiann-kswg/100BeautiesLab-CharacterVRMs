# extract rig + meshes from .blend into a pickle the optimiser can use without bpy
import bpy,sys,re,pickle,numpy as np
from mathutils import Matrix,Quaternion,Euler,Vector
src,out=sys.argv[1],sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene;arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
a=bpy.data.actions['CoreDeploy'];fcs=[fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
NF=205;bones={}
for b in arm.data.bones:
    pb=arm.pose.bones[b.name]
    bones[b.name]=dict(parent=b.parent.name if b.parent else None,rest=np.array(b.matrix_local),mode=pb.rotation_mode,loc=np.zeros((NF,3)),rot=None,scl=np.ones((NF,3)))
for fc in fcs:
    m=re.match(r'pose\.bones\["(.+?)"\]\.(\w+)',fc.data_path);B=bones[m.group(1)];v=np.array([fc.evaluate(f) for f in range(1,NF+1)])
    if m.group(2)=='location': B['loc'][:,fc.array_index]=v
    elif m.group(2)=='scale': B['scl'][:,fc.array_index]=v
    else:
        if B['rot'] is None: B['rot']=np.zeros((NF,4 if 'quat' in m.group(2) else 3));B['rk']=m.group(2)
        B['rot'][:,fc.array_index]=v
order=[b.name for b in arm.data.bones]  # parents first
A=np.array(arm.matrix_world)
# validation matrices
val={}
for f in(1,40,60,88):
    s.frame_set(f);val[f]={pb.name:np.array(pb.matrix) for pb in arm.pose.bones}
# rest meshes
arm.data.pose_position='REST';s.frame_set(1);dg=bpy.context.evaluated_depsgraph_get();meshes={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    bn=o.parent_bone if o.parent_type=='BONE' and o.parent_bone else (o.vertex_groups[0].name if len(o.vertex_groups)==1 else None)
    e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
    v=np.array([e.matrix_world@x.co for x in m.vertices])*1000;t=np.array([lt.vertices[:] for lt in m.loop_triangles]);e.to_mesh_clear()
    if len(t): meshes[o.name]=(bn,v,t)
print('meshes',len(meshes),'no-bone',[n for n,(b,_,_) in meshes.items() if b is None])
pickle.dump(dict(bones=bones,order=order,A=A,val=val,meshes=meshes),open(out,'wb'))
