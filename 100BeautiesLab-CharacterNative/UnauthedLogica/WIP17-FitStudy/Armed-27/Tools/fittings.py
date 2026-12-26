"""Export fitted assemblies from the approved study while preserving original VRM data."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[3]
src=root/'WIP17-FitStudy/Armed-Detail/Fit'
cache=root.parents[1]/'.cache/wip17/detail27'
for unit in '181 381 182 382 LE2 LR1 LR3 LD1 ID1'.split():
    folder=src/unit
    bpy.ops.wm.open_mainfile(filepath=str(folder/(unit+'-service.blend')),load_ui=False,use_scripts=False)
    col=bpy.data.collections['Service fittings '+unit]
    tags={}
    for ob in col.objects:
        k=ob['mount']
        if unit in ('181','381') and not ob.name.startswith(('Service Pin','Service Keeper')):continue
        assert len(ob.vertex_groups)==1 and ob.vertex_groups[0].name==k
        m=ob.data
        v,n,f=tags.setdefault((k,m.materials[0].name),([],[],[]))
        m.calc_loop_triangles()
        for tri in m.loop_triangles:
            f.extend(range(len(v),len(v)+3))
            for j in tri.loops:
                x,y,z=ob.matrix_world@m.vertices[m.loops[j].vertex_index].co
                v.append([x,z,-y])
                x,y,z=m.corner_normals[j].vector
                n.append([x,z,-y])
    rec=[[bone,mat,v,n,f] for (bone,mat),(v,n,f) in tags.items()]
    print(unit,len(rec),sum(len(x[-1])//3 for x in rec),flush=True)
    (cache/(unit+'-fittings.json')).write_text(json.dumps(rec))
