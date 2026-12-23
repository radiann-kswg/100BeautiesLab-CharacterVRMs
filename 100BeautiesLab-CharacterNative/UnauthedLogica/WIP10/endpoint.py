"""Cross-check evaluated Blender surfaces against exported VRM at closed and open endpoints."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
assert bpy.app.background
def check(folder):
    name=folder.name
    bpy.ops.wm.open_mainfile(filepath=str((folder/(name+"-WIP.blend")).resolve()),use_scripts=False)
    s=bpy.context.scene
    ref=Capture(folder)
    stats={}
    for frame in [1,88,205]:
        s.frame_set(frame)
        deps=bpy.context.evaluated_depsgraph_get()
        mats=ref.mats(frame-1)
        points={};faces={};errors={}
        for k in ref.bind:
            ob=s.objects[k].evaluated_get(deps)
            m=ob.data
            verts=np.empty(len(m.vertices)*3,dtype=np.float32)
            m.vertices.foreach_get('co',verts)
            obj=np.array(ob.matrix_world)
            p=(np.asarray(verts.reshape(-1,3),dtype=float)@obj[:3,:3].T+obj[:3,3])*1000
            points[k]=p
            m.calc_loop_triangles()
            tris=np.empty(len(m.loop_triangles)*3,dtype=np.int32)
            m.loop_triangles.foreach_get('vertices',tris)
            faces[k]=tris.reshape(-1,3).tolist()
            a=mats[ref.bind[k]]
            q=(ref.V[k]@a[:3,:3].T+a[:3,3])[:,[0,2,1]]*[1000,-1000,1000]
            errors[k]=float(np.abs(np.stack([p.min(0)-q.min(0),p.max(0)-q.max(0)])).max())
        keys=list(points)
        lo=np.array([p.min(0) for p in points.values()])
        hi=np.array([p.max(0) for p in points.values()])
        i,j=np.triu_indices(len(keys),1)
        candidates=(np.minimum(hi[i],hi[j])-np.maximum(lo[i],lo[j])).min(axis=1)>=0
        trees={}
        def load(k):
            if k not in trees:trees[k]=BVHTree.FromPolygons(points[k].tolist(),faces[k],all_triangles=True)
            return trees[k]
        pairs=[]
        for a,b in zip(i[candidates],j[candidates]):
            k,h=keys[a],keys[b]
            if ref.bind[k]!=ref.bind[h] and load(k).overlap(load(h)):pairs.append([k,h])
        stats[frame]=dict(intersections=pairs,max_bound_error_mm=max(errors.values()),worst=max(errors,key=errors.get))
        print(folder.name,frame,len(pairs),max(errors.values()),max(errors,key=errors.get),pairs[:4],flush=True)
    return stats
root=Path(sys.argv[sys.argv.index('--')+1])
output={str(p.relative_to(root).as_posix()):check(p) for p in sorted((root/'series10').glob("7274IS*"))+[root/'ArmStudy/7274IS181']}
Path('endpoint.json').write_text(json.dumps(output,indent=2),encoding='utf8')

