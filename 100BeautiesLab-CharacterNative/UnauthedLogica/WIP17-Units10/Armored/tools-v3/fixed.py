"""Compare fixed-body overlap pairs against the evaluated r2 source in mm."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *

report=json.loads((dest/'check.json').read_text(encoding='utf8'))
assert hashlib.sha256(study.read_bytes()).hexdigest()==report['sha256'][study.name]
bpy.ops.wm.open_mainfile(filepath=str(study),load_ui=False,use_scripts=False)
dg=bpy.context.evaluated_depsgraph_get()
source={}
shift=V(({'00':-5340,'07':-2670,'11':0}[unit],0,0))
for ob in bpy.data.collections[unit].objects:
    ev=ob.evaluated_get(dg)
    m=ev.to_mesh()
    source['Armor '+ob.name[3:]]=BVHTree.FromPolygons(
        [ev.matrix_world@p.co-shift for p in m.vertices],
        [t.vertices[:] for t in m.loop_triangles],all_triangles=True)
    ev.to_mesh_clear()
common=[]
new=[]
changed=[]
for a,b in report['fixed_body_surface_pairs']:
    group=new if a not in source or b not in source else common if source[a].overlap(source[b]) else changed
    group.append([a,b])
print(unit,'existing',len(common),'with new parts',len(new),'changed',len(changed),changed)
print('new interfaces',new)
(scratch/'fixed.json').write_text(json.dumps(dict(original=common,added=new,changed=changed),ensure_ascii=False),encoding='utf8')

