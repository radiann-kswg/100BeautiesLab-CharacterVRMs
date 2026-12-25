"""異なる骨に付いた部品どうしの面の交差を、F1・F43・F88 で部品の組として数える"""
import bpy,sys,glob,collections
from mathutils.bvhtree import BVHTree
d=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=glob.glob(d+'/*.blend')[0])
obs=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.vertex_groups]
for f in (1,43,88):
    bpy.context.scene.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); L=[]
    for o in obs:
        e=o.evaluated_get(dg); m=e.to_mesh(); v=[e.matrix_world@x.co for x in m.vertices]; p=[tuple(x.vertices) for x in m.polygons]; e.to_mesh_clear()
        if not p: continue
        L.append((o.name,o.vertex_groups[0].name,[min(x[i] for x in v) for i in range(3)],[max(x[i] for x in v) for i in range(3)],BVHTree.FromPolygons(v,p)))
    L.sort(key=lambda t:t[2][0]); hit=[]; act=[]
    for t in L:
        act=[a for a in act if a[3][0]>=t[2][0]]
        for a in act:
            if a[1]!=t[1] and all(a[2][i]<=t[3][i] and t[2][i]<=a[3][i] for i in (1,2)) and a[4].overlap(t[4]): hit.append((a[1],t[1]))
        act.append(t)
    c=collections.Counter(tuple(sorted(h)) for h in hit)
    print('CROSS',d,'F',f,'pairs',len(hit),'bones',c.most_common(6),flush=True)
