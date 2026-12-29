import bpy,json,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
all_data={}
for p in sorted(root.parent.glob('Armed37-Check-r07/symphony/*blend')):
    if p.parent==root:continue
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    rec=[]
    for o in bpy.context.scene.objects:
        if o.type not in ('MESH','CURVE','FONT'):continue
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m=ev.to_mesh()
        v=np.array([tuple(ev.matrix_world@pt.co) for pt in m.vertices])
        m.calc_loop_triangles()
        rec.append([o.name,*np.round((v.min(0)+v.max(0))/2,1),*np.round(v.max(0)-v.min(0),1),len(m.loop_triangles),[mat.name for mat in m.materials]])
        ev.to_mesh_clear()
    all_data[p.name]=rec
    print(p.name,len(rec),sum(r[-2] for r in rec))
(root/'armed-parts.json').write_text(json.dumps(all_data,indent=1),'utf8')
