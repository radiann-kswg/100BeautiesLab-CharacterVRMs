"""Read part names and triangle ranges shared by each r3 VRM and Blender source."""
from pathlib import Path
import bpy, json
base=Path(__file__).resolve().parents[2]
work=base.parents[3]/'.cache/wip17/detail27/stanceP'
work.mkdir(exist_ok=True,parents=True)
for n in ['89','189']:
    p=next((base/'Blender/Axis'/('7274IS'+n)).glob('*.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    desc={o.name:json.loads(o['parts']) for o in bpy.context.scene.objects if o.type=='MESH'}
    (work/(n+'.json')).write_text(json.dumps(desc),encoding='utf8')
