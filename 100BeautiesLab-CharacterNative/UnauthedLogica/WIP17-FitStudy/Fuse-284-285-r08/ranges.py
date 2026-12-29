"""Dump per-part face ranges from the saved authoring scene for the independent VRM reader."""
import bpy,json
from pathlib import Path
home=Path(__file__).resolve().parent
assert bpy.app.background
bpy.ops.wm.open_mainfile(filepath=str(home/'7274IS284-285-FuseR08-WIP.blend'),load_ui=False,use_scripts=False)
mapping={o.name:json.loads(o['parts']) for o in bpy.data.objects if 'parts' in o}
assert sum(map(len,mapping.values()))>369
(home/'ranges.json').write_text(json.dumps(mapping,separators=(',',':'))+'\n','utf8')
