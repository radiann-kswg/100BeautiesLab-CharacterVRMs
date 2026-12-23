import bpy,sys,json,numpy as np
from pathlib import Path
s=bpy.context.scene
s.frame_set(1)
arm=next(x for x in s.objects if x.type=='ARMATURE')
B={o.name:o.vertex_groups[0].name for o in s.objects if o.type=='MESH'}
print('armature',arm.name, arm.data.name, arm.pose.bones['Carrier0'].parent.name)
print('file',s.get('Source VRM SHA256'))
data={}
for o in s.objects:
 if o.name not in B:continue
 m=o.data;m.calc_loop_triangles(); mat=np.array(o.matrix_world)
 data['v'+o.name]=np.asarray([v.co[:] for v in m.vertices])@mat[:3,:3].T+mat[:3,3]
 data['f'+o.name]=np.asarray([list(t.vertices) for t in m.loop_triangles])
mats=[];names=list(arm.pose.bones.keys())
ib=np.linalg.inv(np.array([b.bone.matrix_local for b in arm.pose.bones]))
for i in range(1,206):
 s.frame_set(i)
 mats.append(np.array([b.matrix for b in arm.pose.bones]))
data['motion']=np.array(mats)@ib
data['bones']=np.array(names);data['links']=json.dumps(B)
data['rest']=np.linalg.inv(ib)
np.savez(sys.argv[-1],**data)
print(len(B),len(names),arm.pose.bones['Carrier0'].location[:])

