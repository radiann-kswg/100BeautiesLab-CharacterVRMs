import sys,hashlib,json,bpy
from pathlib import Path
assert bpy.app.background
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
folders=sorted([root/'181-comparison.blend',*(root/'series10').rglob('*.blend'),*(root/'ArmStudy').rglob('*.blend')])
assert len(folders)==29
rows=[]
for p in folders:
    bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False)
    s=bpy.context.scene
    row={'file':p.relative_to(root).as_posix(),'objects':len(s.objects),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if p.name.endswith('-WIP.blend'):
        src=p.relative_to(root).with_suffix('.vrm')
        row['vrm']=hashlib.sha256(src.read_bytes()).hexdigest()
        assert s.get('Source VRM SHA256')==row['vrm'],src
        assert s.frame_end==205
        rig=next(o for o in s.objects if o.type=='ARMATURE')
        assert rig.animation_data and rig.animation_data.action
        keys={o.name for o in s.objects if o.type=='MESH'}
        info=json.loads((src.parent/'audit.json').read_text(encoding='utf-8'))
        assert set(info['inlay']).issubset(keys) and len(keys)==info['parts']
        row['model']=info['part_number']
        if 'Armored' in p.name:
            assert not any(k.startswith('LTI_') for k in keys) and any(k.startswith('Core_LTI_') for k in keys)
        else: assert any(k.startswith('LTI_V2_L ') or k.startswith('LTI_Arm181') for k in keys)
    assert len(s.objects)>10
    rows.append(row)
Path('blend-verified.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
print('Verified',len(rows),'editable files')
