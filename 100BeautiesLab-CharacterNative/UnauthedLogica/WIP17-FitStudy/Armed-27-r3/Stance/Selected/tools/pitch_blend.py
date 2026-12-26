"""Cache-only 225 phase trial. Reads an existing selected rig and the adjusted VRM."""
from pathlib import Path
import sys
import json
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ports_blend import read, compare, unpack, renew, digest, File, out

folder = out/'7274IS225'
cache = out.parents[5]/'.cache/stance-selected/pitch'
model = File(next(cache.glob('*.vrm')))
src = next(folder.glob('*.blend'))
scene,rig = read(src)
for node in model.nodes:
    name = node['name']
    if not (name.startswith('Service Pallet') or
            (name.startswith('Pallet') and name.endswith(' Frame'))):
        continue
    key,mat,points = unpack(model,node)
    obj = scene.objects[name]
    renew(obj,key,mat,points,json.loads(obj['parts']))
bpy.context.view_layer.update()
compare(scene,rig,model)
bpy.context.preferences.filepaths.save_version = 0
dst = cache/src.name
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=True)
scene,rig = read(dst)
report = compare(scene,rig,model)
print('Verified',report)
(cache/'check.json').write_text(json.dumps(dict(source=digest(src),output=digest(dst),**report),indent=2)+'\n')
