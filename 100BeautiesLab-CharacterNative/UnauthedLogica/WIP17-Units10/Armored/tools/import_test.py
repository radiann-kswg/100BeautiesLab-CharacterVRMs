"""Optional, independent import into a fresh background Blender process."""
from pathlib import Path
import bpy,sys,json
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
folder=dest
doc=json.loads((folder/'check.json').read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
assert bpy.ops.import_scene.vrm(filepath=str(path('WIP.vrm')),
    extract_textures_into_folder=False)=={'FINISHED'}
rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
ext=rig.data.vrm_addon_extension
human=ext.vrm1.humanoid.human_bones.human_bone_name_to_human_bone()
actual={k.value:v.node.bone_name for k,v in human.items() if v.node.bone_name}
custom={e.custom_name:len(e.material_color_binds) for e in ext.vrm1.expressions.custom}
print('REIMPORT',ext.spec_version,len(rig.data.bones),len(actual),custom,flush=True)
assert ext.spec_version=='1.0'
assert len(rig.data.bones)==doc['bones'] and len(set(actual.values()))==19
assert sum(o.type=='MESH' for o in bpy.context.scene.objects)==doc['parts']
assert custom==({'sel'+str(i):i.bit_count() for i in range(8)} if unit=='381' else {})
toon={m.name for m in bpy.data.materials if m.vrm_addon_extension.mtoon1.enabled}
assert len(toon)==doc['lights']['mtoon_materials'],toon
for e in ext.vrm1.expressions.custom:
    assert all(b.material.name in toon and b.type=='emissionColor' for b in e.material_color_binds)
print('MToon verified',len(toon),flush=True)
doc['reimport']=dict(version=ext.spec_version,bones=len(rig.data.bones),humanoid=len(actual),custom=custom,mtoon=len(toon))
(folder/'check.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
