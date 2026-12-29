"""Only publish captures from the exact VRM files in this study. Run after run-unity."""
import json,struct,shutil,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
out=root.parents[3]/'.cache/pr8-core35/StampOutput'
read=lambda p:json.loads(p.read_text('utf8'))
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
data=read(out/'unity.json')
assert data['play'] and data['compute'] and data['api']=='Direct3D11'
assert len(data['models'])==len(set(x['id'] for x in data['models']))==16
marks={(m['id'],m['pixels']):m for m in data['marks']}
assert len(marks)==116
files=['unity.json']
for m in data['models']:
    key=m['id'];folder=root/'Models'/key
    p=lambda suffix:folder/(key+'-'+suffix)
    info=read(p('check.json'));v=p('WIP.vrm')
    assert digest(v)==m['sha']==info['sha'],key
    assert info['sourceSha']==digest(root.parent/info['source']),(key,'source changed')
    assert m['human'] and m['shaders'] and m['fps']==24 and abs(m['returnMm'])<.01
    assert m['triangles']==info['triangles']
    armed='Armored' in key
    assert m['frames']==(301 if armed else 205)
    with v.open('rb') as f:
        n=struct.unpack('<4s4I',f.read(20))[3];obj=json.loads(f.read(n))
    human=obj['extensions']['VRMC_vrm']['humanoid']['humanBones']
    assert len(human)==19 and len(obj['skins'])==1
    toon=[mat['name'] for mat in obj['materials'] if 'VRMC_materials_mtoon' in mat.get('extensions',{})]
    assert sorted(toon)==['TS Lamp','TS Signal'],(key,toon)
    nodes={a['name'] for a in obj['nodes'] if 'name' in a}
    for suffix in (['tray','cycle'] if armed else ['motion']):
        clip=read(p(suffix+'.json'));assert clip['model']==key and clip['fps']==24
        for t in clip['tracks']:
            assert t['bone'] in nodes and len(t['data'])==(4 if t['rotation'] else 3)*clip['frames']
    variants=[key]
    files.extend(key+'-'+x+'.png' for x in ('front','side','back'))
    if armed:
        assert info['radiusMm']<=175 and abs(m['excursionMm']-info['stroke'])<.1 and m['lamps']==2 and m['lightError']<.0001
        light=read(p('lights.json'))
        assert light['model']==key and light['expressions']==['Lamp','Signal']
        assert light['weights']==[[int(4<=i<90),int(58<=i<90)] for i in range(96)]
        motion={t['bone']:t for t in clip['tracks']}
        for n in info['movingParts']:
            frame=next(i for i in range(96) if any(abs(v)>1.e-5 for v in motion[n]['data'][4*i:4*i+3]))
            assert frame==(13 if n.startswith('Input') else 31)
        core=key.replace('Armored','Core');variants.append(core)
        files+= [key+'-lit.png',core+'-service.png']
        if 'flank' in info:
            files.append(key+'-right.png')
            label=key+'-left'
            for px in (24,48,96,128):
                assert marks[label,px]['iou']>(.89 if px==128 else .68),(label,px)
            files.extend(label+'-'+str(x)+'.png' for x in ('detail','angle',24,48,96,128))
        if '4052' in key:files+=[core+'-release.png']
    for label in variants:
        for px in (24,48,96,128):
            x=marks[label,px]
            assert x['iou']>(.89 if px==128 else .68),(label,px,x['iou'])
        files.extend(label+'-'+str(x)+'.png' for x in ('full','locator','detail','angle',24,48,96,128))
assert len(files)==len(set(files))
for f in files:
    assert (out/f).stat().st_size>100
target=root/'Unity';target.mkdir(exist_ok=True)
for f in files:
    shutil.copy2(out/f,target/f)
    assert digest(out/f)==digest(target/f)
print(data['gpu'],len(files)-1,'captures',sum(m['frames'] for m in data['models']),'frames')
for px in (24,48,96,128):
    vals=[m['iou'] for m in data['marks'] if m['pixels']==px]
    print(px,min(vals),max(vals))
