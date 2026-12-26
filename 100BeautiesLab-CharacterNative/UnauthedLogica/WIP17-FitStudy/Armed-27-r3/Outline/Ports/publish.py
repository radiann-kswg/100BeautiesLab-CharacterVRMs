"""Publish only verified variants to a new per-unit directory."""
from pathlib import Path
import json, shutil, hashlib

here=Path(__file__).resolve().parent
r3=here.parents[1]
tmp=r3.parents[3]/'.cache/wip17/detail27/ports'
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_bytes())
for unit in ['7274IS89','7274IS189']:
    src=tmp/unit
    original=r3/'Axis'/unit
    dest=here/unit
    check=read(src/'check.json')
    pairs=read(src/'pairs.json')
    assert check['vrm']==pairs['sha256']==digest(src/pairs['file'])
    assert check['blend']==digest(next(src.glob('*.blend')))
    assert check['sourceVRM']==digest(next(original.glob('*.vrm')))
    assert check['sourceBlend']==digest(next((r3/'Blender/Axis'/unit).glob('*.blend')))
    assert {key:v['frames'] for key,v in pairs['clips'].items()}=={'CoreTray':205,'ArmsCycle':96}
    assert not any(v['hit_pairs'] for v in pairs['clips'].values())
    assert not read(src/'connections.json')['unseated']
    assert check['triangles']<=250000 and check['materials']<=40
    files=['check.json','connections.json','pairs.json',pairs['file'],next(src.glob('*.blend')).name]
    for key in ('tray','cycle','lights'):
        name=unit+'-Armored-'+key+'.json'
        assert digest(src/name)==digest(original/name)
        files.append(name)
    if dest.exists():
        assert all(digest(src/k)==digest(dest/k) for k in files),dest
        continue
    dest.mkdir()
    for k in files:shutil.copyfile(src/k,dest/k)
    print(unit,check['triangles'],check['vrm'])
for name in ['ports.png','iou.json']:
    if not (here/name).exists():shutil.copyfile(tmp/name,here/name)
