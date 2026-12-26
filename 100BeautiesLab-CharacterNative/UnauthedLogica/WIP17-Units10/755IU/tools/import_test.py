"""Optional independent read with the VRM extension in a disposable background process."""
import sys
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
folder=Path(__file__).resolve().parents[1]/sys.argv[-1]
path=next(folder.glob('*-WIP.vrm'))
assert bpy.ops.import_scene.vrm(filepath=str(path),extract_textures_into_folder=False)=={'FINISHED'}
rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
print(path.name,rig.data.vrm_addon_extension.vrm1.meta.vrm_name,len(rig.data.bones),
      sum(o.type=='MESH' for o in bpy.context.scene.objects),flush=True)


import json
report=json.loads((folder/'check.json').read_text())
assert len(rig.data.bones)==report['bones']
assert sum(o.type=='MESH' for o in bpy.context.scene.objects)==report['parts']
ext=rig.data.vrm_addon_extension
assert ext.spec_version=='1.0'
mapping=ext.vrm1.humanoid.human_bones.human_bone_name_to_human_bone()
actual={k.value:v.node.bone_name for k,v in mapping.items() if v.node.bone_name}
assert len(actual)==19 and len(set(actual.values()))==19,actual
print('VRM1 VERIFIED',path.name,actual)

