"""Extract 06 face labels from the unmodified r3 source. Run inside Blender."""
import bpy
import json
from pathlib import Path
r3 = Path(__file__).resolve().parents[2]
cache = r3.parents[3]/'.cache/stance-drive06'
cache.mkdir(parents=True, exist_ok=True)
source = next((r3/'Blender/Axis/7274IS06').glob('*.blend'))
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
parts = {o.name: json.loads(o['parts']) for o in bpy.context.scene.objects if o.type == 'MESH'}
(cache/'labels.json').write_text(json.dumps(parts), encoding='utf8')
