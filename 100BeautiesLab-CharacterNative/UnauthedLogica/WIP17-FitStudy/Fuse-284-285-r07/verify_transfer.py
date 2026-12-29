"""Verify the actual transformed vertices of the saved tray trial against the predicted centre."""
import bpy, json, numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent/'Study'
assert bpy.app.background
results={}
for ident,z in [('7274IS284',900),('7274IS285',990)]:
    bpy.ops.wm.open_mainfile(filepath=str(root/(ident+'-Transfer.blend')),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    obj=bpy.data.objects['Folded R3']
    centers=[];radii=[];offset=[]
    for k in range(1,206):
        sc.frame_set(k)
        e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=e.to_mesh()
        v=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',v)
        t=np.array(e.matrix_world)
        pts=(v.astype('d').reshape(-1,3)@t[:3,:3].T+t[:3,3])*1000
        e.to_mesh_clear()
        if k==1:first=pts
        center=(pts-first).mean(0)+[0,40,z]
        offset.append(np.abs(pts-first-center+[0,40,z]).max())
        radii.append(np.linalg.norm(pts-center,axis=1).max())
        centers.append(center)
    print('DATA',len(pts),centers[87],min(radii),max(radii),max(offset),pts.min(0),pts.max(0),flush=True)
    assert np.max(radii)<174.701 and np.max(offset)<.001
    assert np.linalg.norm(centers[87]-[0,530,z])<.001
    assert np.max(np.abs(pts-first))<.001
    results[ident]=dict(maxRadiusMm=max(radii),maxDriftMm=max(offset),travelMm=float(centers[87][1]-centers[0][1]),frames=205)
print(results)
(root/'readback.json').write_text(json.dumps(results,indent=2)+'\n','utf8')
