"""blender -b --factory-startup -P gap.py -- 88 <機番または .blend>...   離れた部品の塊と、最も近い相手までの隙間 (mm) を出す。1 mm 以内はつながりとみなす"""
import bpy,sys,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; FR=[int(x) for x in a[0].split(",")]; TOL=1.0
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","out","")
def gap(A,B,cap):
    if A[0].overlap(B[0]): return 0,None
    best=(cap,None)
    for p,q in ((A,B),(B,A)):
        v=p[1]; v=v[((v>=q[2]-best[0])&(v<=q[3]+best[0])).all(1)]
        for x in v[::max(1,len(v)//1500)]:
            r=q[0].find_nearest(Vector(x),best[0])
            if r[0] is not None and r[3]<best[0]: best=(r[3],tuple(round(c) for c in x))
    return best
for n in a[1:]:
    bpy.ops.wm.open_mainfile(filepath=n if n.endswith(".blend") else f"{W}7274IS{n}/7274IS{n}-jointed.blend"); sc=bpy.context.scene
    for fr in FR:
        sc.frame_set(fr); dg=bpy.context.evaluated_depsgraph_get(); P=[]
        for o in bpy.data.objects:
            if o.type!="MESH" or o.hide_render: continue
            e=o.evaluated_get(dg); me=e.to_mesh()
            if not me.polygons: continue
            m=np.array(e.matrix_world); v=np.array([x.co[:] for x in me.vertices]); v=(v@m[:3,:3].T+m[:3,3])*1000; ed=np.array([x.vertices[:] for x in me.edges]); L=np.linalg.norm(v[ed[:,0]]-v[ed[:,1]],axis=1); s=[v]
            for i,l in zip(ed,L):
                k=min(int(l/1.5),40)
                if k: t=(np.arange(1,k+1)/(k+1))[:,None]; s.append(v[i[0]]*(1-t)+v[i[1]]*t)
            P.append((BVHTree.FromPolygons(v.tolist(),[p.vertices[:] for p in me.polygons]),np.concatenate(s),v.min(0),v.max(0),o.name)); e.to_mesh_clear()
        N=len(P); lo=np.array([p[2] for p in P]); hi=np.array([p[3] for p in P]); r=list(range(N)); E=[]
        def fd(i):
            while r[i]!=i: i=r[i]
            return i
        for i in range(N):
            for j in np.nonzero(((lo[i]-16<=hi)&(lo-16<=hi[i])).all(1))[0]:
                if j>i:
                    g=gap(P[i],P[j],16.)
                    if g[0]<16: E.append((g[0],i,j,g[1]))
        E.sort(key=lambda q:q[0]); out=[]
        for g,i,j,x in E:                      # 近い順につなぐ。1mmを超える所が隙間
            if fd(i)!=fd(j):
                if g>TOL:
                    A=[P[k][4] for k in range(N) if fd(k)==fd(i)]; B=[P[k][4] for k in range(N) if fd(k)==fd(j)]; out.append(f"{g:.1f} {P[i][4]} ~ {P[j][4]} @{x} ({min(len(A),len(B))}部品)")
                r[fd(i)]=fd(j)
        print("GAP",n,fr,"つながらない塊(16mm超)",len({fd(k) for k in range(N)})-1,"|"," ; ".join(out))
