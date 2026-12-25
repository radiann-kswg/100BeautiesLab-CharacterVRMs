# dockcheck.py <dock07.py> <181.blend> <182.blend> <tag>: the combined machine (181 with 182 on its back) in Codex's docking motion, with the given armed files
import bpy,sys,re,json,numpy as np,fcl,itertools,collections
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import dockmotion;code=dockmotion.code(sys.argv[1],sys.argv[4]=='new')
import math
from mathutils import Matrix,Vector
exec(compile(code,'dock','exec'))
def load(p,alice):
    bpy.ops.wm.open_mainfile(filepath=p);bpy.context.scene.frame_set(1);arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];P={q.name:np.array(q.matrix)@np.linalg.inv(np.array(arm.data.bones[q.name].matrix_local)) for q in arm.pose.bones};O={}
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name.startswith('Core_'): continue
        me=o.data;me.calc_loop_triangles();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);t=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get('vertices',t);bn=o.vertex_groups[0].name;M=P[bn];O[o.name]=(owner(alice,o.name,bn),(v.reshape(-1,3)@M[:3,:3].T+M[:3,3])*1000,t.reshape(-1,3))
    return O
A,B=load(sys.argv[2],True),load(sys.argv[3],False);print('groups 182',sorted({x[0] for x in B.values()}))
def bvh(v,t): m=fcl.BVHModel();m.beginModel(len(v),len(t));m.addSubModel(v,t);m.endModel();return m
X=[('181',n)+x+(bvh(x[1],x[2]),np.array(list(itertools.product(*zip(x[1].min(0),x[1].max(0)))))) for n,x in A.items()]+[('182',n)+x+(bvh(x[1],x[2]),np.array(list(itertools.product(*zip(x[1].min(0),x[1].max(0)))))) for n,x in B.items()]
res={}
SELF=len(sys.argv)>5
PAIRS=[(i,j) for i,j in itertools.combinations(range(len(A),len(X)),2) if X[i][2]!=X[j][2]] if SELF else list(itertools.product(range(len(A)),range(len(A),len(X))))
for f in (1,30,60,90,110,130,150,165,180,205):
    d={k:np.array(m) for k,m in transforms(f).items()};ap=lambda M,v:v@M[:3,:3].T+M[:3,3]*1000
    bx=[(lambda q:(q.min(0),q.max(0)))(ap(d[x[2]],x[6])) for x in X];tf=[fcl.CollisionObject(x[5],fcl.Transform(d[x[2]][:3,:3],d[x[2]][:3,3]*1000)) for x in X];n=0
    for i,j in PAIRS:
        if (bx[i][0]>bx[j][1]).any() or (bx[j][0]>bx[i][1]).any(): continue
        r=fcl.CollisionResult()
        if fcl.collide(tf[i],tf[j],fcl.CollisionRequest(num_max_contacts=300,enable_contact=True),r): s=float(np.ptp(np.array([c.pos for c in r.contacts]),axis=0).max());res.setdefault((X[i][1],X[j][1]),{})[f]=round(s,1);n+=1
    lo=min((ap(d[x[2]],x[3])[:,2].min(),x[1]) for x in X[len(A):]);print(f,'pairs',n,'lowest 182 part',round(float(lo[0]),1),lo[1])
if SELF:
    G={x[1]:x[2] for x in X[len(A):]};H=collections.defaultdict(lambda:collections.defaultdict(list))
    for (p,q),v in res.items():
        for f,s in v.items(): H[tuple(sorted((G[p],G[q])))][f].append((s,p,q))
    for g,v in sorted(H.items()): print(g,{f:(len(x),max(x)) for f,x in v.items()})
    raise SystemExit
for k,v in sorted(res.items(),key=lambda q:-max(q[1].values()))[:45]: print(k,v)
