import bpy,hashlib,json,sys
from pathlib import Path
assert bpy.app.background
p=Path(bpy.data.filepath)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=bpy.context.scene
s['Source VRM SHA256']=sha(p.with_suffix('.vrm'))
info=json.loads((p.parent/'audit.json').read_text(encoding='utf8'))
keys={o.name for o in s.objects if o.type=='MESH'}
print('inlay adjust',set(info['inlay'])-keys)
if 'Armored' in p.name:
    assert not any(k.startswith('LTI_') for k in keys)
    assert any(k.startswith('Core_LTI_') for k in keys)
    info['inlay']={k:k.replace('Core_LTI_','Core_',1) for k in sorted(keys) if k.startswith('Core_LTI_')}
    info['core_vrm_sha256']=sha(Path('series11/7274IS181/7274IS181-WIP.vrm'))
else:
    info['inlay']={k:k[4:] for k in sorted(keys) if k.startswith('LTI_')}
    assert 'LTI_Arm181.L.pauldron 0' in info['inlay']
assert set(info['inlay'].values())<=keys
assert len(keys)==info['parts']
assert next(o for o in s.objects if o.type=='ARMATURE').animation_data.action
(p.parent/'audit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
print(p.name,s['Source VRM SHA256'])
