"""Read Claude's four proportions and the four VRMs. No modification of the roughs.
Run with Blender in offline background mode, -- <armed.blend> <new report.json>.
All lengths in mm. Static centreline clearance, not an animation or mesh edit.
"""
from pathlib import Path
import bpy, numpy as np, sys, hashlib, json
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.dont_write_bytecode=True
fit=Path(__file__).resolve().parents[1]
U=fit.parent
sys.path.insert(0,str(U/'WIP13'))
from capture import Capture
src,target=map(Path,sys.argv[sys.argv.index('--')+1:])
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sha=digest(src)
assert sha=='35e12cbf2d0d9297459ff3a995ba3238f8edb65976e56ec1bdd2dcdf1ac8238b'
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),use_scripts=False,load_ui=False)
assert abs(bpy.context.scene.unit_settings.scale_length-.001)<1.e-7
dg=bpy.context.evaluated_depsgraph_get()
result=dict(armed_sha256=sha,nominal_radius=175,travel=490,step=.5,units={})
for idx,n in enumerate((181,381,182,382)):
    body=fit/f'Pilot-{n}' if n>=300 else U/'WIP16/series16'
    cap=Capture(body/f'7274IS{n}')
    D=cap.mats(0)
    cloud=np.concatenate([v@D[cap.bind[k]][:3,:3].T+D[cap.bind[k]][:3,3] for k,v in cap.V.items()])
    core=cloud[:,[0,2,1]]*[1000,-1000,1000]-[0,0,174.7]
    radius=float(np.linalg.norm(core,axis=1).max())
    assert radius<175
    z=939 if n in (181,381) else 938
    origin=Vector(((idx-1.5)*1570,0,z))
    parts=[]
    for obj in bpy.data.collections[str(n)].objects:
        ob=obj.evaluated_get(dg)
        mesh=ob.to_mesh()
        try:
            pts=[ob.matrix_world@v.co-origin for v in mesh.vertices]
            tree=BVHTree.FromPolygons(pts,[list(f.vertices) for f in mesh.polygons])
            key=obj.name.split(' ',1)[1]
            parts.append((key,tree,np.min(pts,0),np.max(pts,0)))
        finally:ob.to_mesh_clear()
    static=min((t.find_nearest((0,0,0))[3],k) for k,t,lo,hi in parts)
    height=float(max(hi[2] for k,t,lo,hi in parts)-min(lo[2] for k,t,lo,hi in parts))
    assert abs(height-(1500 if n in (181,381) else 1380))<.02
    assert static[0]>175
    rec=result['units'][str(n)]=dict(height=height,centre_z=z,vrm_sha256=cap.source,radius=radius,static_nearest=static,
        static_margin_lower_bound=static[0]-radius,paths={})
    print(n,'static',static,'radius',round(radius,4))
    for label,side in [('front',-1),('back',1)]:
        # Distance to a closed surface is 1-Lipschitz. At 0.5 mm steps
        # the true minimum on the segment is at worst 0.25 mm below samples.
        flagged={};left=[]
        for key,t,lo,hi in parts:
            if min(hi[0],hi[2]) < -210 or max(lo[0],lo[2]) > 210:continue
            d=[t.find_nearest((0,side*j*.5,0))[3] for j in range(981)]
            near=min(d)
            if near<=175.25:
                hits=[j*.5 for j,v in enumerate(d) if v<=175.25]
                flagged[key]=[hits[0],hits[-1],round(near,3)]
            else:left.append((near,key))
        remain=min(left)
        rec['paths'][label]=dict(blockers=flagged,remaining_nearest=remain,
            remaining_margin_lower_bound=min(210,remain[0])-175.25)
        print(label,len(flagged),sorted(set(k.split('.')[0] for k in flagged)),remain)
assert digest(src)==sha
with target.open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
