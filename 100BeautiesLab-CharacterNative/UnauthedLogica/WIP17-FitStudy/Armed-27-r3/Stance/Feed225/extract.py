"""Read only the labels on r3. Geometry and colours come from its paired VRM."""
from pathlib import Path
import json
import bpy

r3 = Path(__file__).resolve().parents[2]
work = r3.parents[3] / '.cache/stance-feed225'
work.mkdir(exist_ok=True, parents=True)
p = next((r3/'Blender/Axis/7274IS225').glob('*.blend'))
bpy.ops.wm.open_mainfile(filepath=str(p), load_ui=False, use_scripts=False)
records = {o.name: json.loads(o['parts']) for o in bpy.context.scene.objects if o.type == 'MESH'}
(work/'225.json').write_text(json.dumps(records), encoding='utf8')
