from pathlib import Path
import bpy,json,numpy as np
for n in ['89','189']:
    tag='7274IS'+n
    root=Path(__file__).resolve().parents[2]
    out=root.parents[3]/'.cache/wip17/detail27/ports'
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(root/'Blender/Axis'/tag/(tag+'-Armored-jointed.blend')),load_ui=False,use_scripts=False)
    lines=[]
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.name.startswith('Core'): continue
        m=o.data
        v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v)
        v=v.reshape(-1,3)[:,[0,2,1]]*[1000,1000,-1000]
        ix=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ix)
        for part,f,c in json.loads(o.get('parts','[]')):
            pts=v[ix[3*f:3*(f+c)]]
            lines.append(dict(mesh=o.name,name=part,first=f,count=c,lo=pts.min(0).round(3).tolist(),hi=pts.max(0).round(3).tolist()))
    (out/(n+'.json')).write_text(json.dumps(lines),encoding='utf8')
    print(n,out,len(lines))
