"""Independent source check using per-bone pairs and connected-shell winding."""
from pathlib import Path
import bpy,bmesh,numpy as np,sys,json
from mathutils.bvhtree import BVHTree
source,dest,*ids=sys.argv[sys.argv.index('--')+1:]
results={}
for n in ids:
    tag='7274IS'+n
    bpy.ops.wm.open_mainfile(filepath=str((Path(source)/tag/(tag+'-jointed.blend')).resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    active=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o.vertex_groups]
    negatives=[]; opened=0;closed=0
    for o in active:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
        left=set(bm.faces)
        while left:
            island=[left.pop()]
            for f in island:
                for e in f.edges:
                    for g in e.link_faces:
                        if g in left:left.remove(g);island.append(g)
            if not all(e.is_manifold for f in island for e in f.edges):
                opened+=1
                continue
            closed+=1
            org=np.mean([v.co[:] for f in island for v in f.verts],axis=0)
            volume=0.
            for f in island:
                a,b,c=[v.co[:] for v in f.verts[:3]]
                A,B,C=np.array([a,b,c])-org
                volume+=float(np.linalg.det([A,B,C]))
                for v in f.verts[3:]:
                    B,C=C,np.asarray(v.co[:])-org
                    volume+=float(np.linalg.det([A,B,C]))
            if volume<0:negatives.append([o.name,len(island),volume*1e9/6])
        bm.free()
    counts={}
    for frame in [1,43,88]:
        scene.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        bounds=[]
        for o in active:
            e=o.evaluated_get(dg)
            me=e.to_mesh()
            v=[e.matrix_world@x.co for x in me.vertices]
            f=[tuple(x.vertices) for x in me.polygons]
            e.to_mesh_clear()
            if not f:continue
            a=np.array(v)
            bounds.append((a.min(0),a.max(0),o.vertex_groups[0].name,BVHTree.FromPolygons(v,f)))
        bounds.sort(key=lambda t:t[0][0])
        pairs=0;seen=[]
        for lo,hi,k,t in bounds:
            seen=[x for x in seen if x[1][0]>=lo[0]]
            for l,h,b,u in seen:
                if b!=k and l[1]<=hi[1] and l[2]<=hi[2] and h[1]>=lo[1] and h[2]>=lo[2] and u.overlap(t):pairs+=1
            seen.append((lo,hi,k,t))
        counts[frame]=pairs
    results[n]=dict(closed=closed,open_surfaces=opened,inverted=negatives,all_bones=counts)
    print('AUDIT',n,counts,len(negatives),opened,flush=True)
    Path(dest).write_text(json.dumps(results,indent=2)+'\n')
