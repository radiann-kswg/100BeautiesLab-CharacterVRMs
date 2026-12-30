"""Assemble OptiX contact sheets and synchronize checked armed files, preserving Unity GUIDs."""
from pathlib import Path
import hashlib,json,shutil,sys
from PIL import Image
base=Path(__file__).resolve().parents[2]
repo=base.parents[2]
tmp=repo/'.cache/72ius-dock-r02'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sheets():
    dock=Image.new('RGB',(3200,1600))
    for i,name in enumerate(['opening','out']):
        with Image.open(tmp/(name+'.png')) as im:
            assert im.size==(3200,800)
            dock.paste(im,(0,800*i))
    dock.save(base/'vrm-dock.png',compress_level=4)
    sheet=Image.new('RGB',(2400,4800))
    for row,(name,half) in enumerate([('core',0),('open',0),('mid',0),('open',1),('rear',1),('guard',1),('dock',0),('dock',1)]):
        with Image.open(tmp/'vrm044.png' if name=='mid' else base/('vrm-'+name+'.png')) as im:
            assert im.width==2*im.height
            y=im.height//2
            panel=im.crop((0,half*y,im.width,(half+1)*y))
            sheet.paste(panel.resize((2400,600),Image.Resampling.LANCZOS),(0,600*row))
    sheet.save(base/'vrm-sheet.png',compress_level=4)
def sync():
    manifest=read(base/'models.json')
    assert len(manifest['models'])==8 and set(manifest['versions'].values())=={'WIP-IUS350-r02'}
    assets=repo/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/72IUSAutomatons'
    def meta_snapshot():
        return {f:sha(f) for f in assets.rglob('*.meta')}
    before=meta_snapshot()
    assert len(before)==36
    entries=[]
    for rec in manifest['models']:
        if rec['form']!='Armed':continue
        unit=rec['unit']
        orig=read(base/'Armed'/unit/'vrm-check.json')['files']
        for f in [rec['vrm'],*rec['motions']]:
            p=base/f['file']
            dst=assets/'Armed'/unit/p.name
            assert p.parent==base/'Armed/r02'/unit and sha(p)==f['sha256']
            assert sha(dst) in (orig[p.name],f['sha256']),dst
            meta=Path(str(dst)+'.meta')
            entries.append((p,dst,meta,sha(meta)))
    assert len(entries)==16
    for p,dst,meta,h in entries:
        if sha(p)!=sha(dst):shutil.copyfile(p,dst)
        assert sha(p)==sha(dst) and sha(meta)==h
    assert before==meta_snapshot()
    print('16 armed copies checked, all 36 GUID files unchanged')

def pin():
    # Explicit release step. Derive counts independently of vrm-check and the manifest.
    import struct
    out=dict(modelsSHA256=sha(base/'models.json'),counts={},vrm={})
    for num in ['8214','8216','6264','62256']:
        unit='72IUS'+num
        path=base/'Armed/r02'/unit/(unit+'-Armored-WIP.vrm')
        raw=path.read_bytes()
        size=struct.unpack_from('<I',raw,12)[0]
        gltf=json.loads(raw[20:20+size]);buf=memoryview(raw)[28+size:]
        weighted=set();count=0
        for pr in gltf['meshes'][0]['primitives']:
            count+=gltf['accessors'][pr['indices']]['count']//3
            a=gltf['accessors'][pr['attributes']['JOINTS_0']]
            v=gltf['bufferViews'][a['bufferView']]
            i=v.get('byteOffset',0)
            weighted.update(buf[i:i+v['byteLength']].cast('H')[::4])
        out['counts'][num]=[count,len(gltf['skins'][0]['joints']),len(weighted),len(gltf['materials'])]
        out['vrm'][num]=sha(path)
        assert count<=250000 and gltf['extensions']['VRMC_vrm']['meta']['version']=='WIP-IUS350-r02'
    (base/'UnityCheck/armed-r02.json').write_text(json.dumps(out,indent=2)+'\n','utf8')
if __name__=='__main__':
    {'sheets':sheets,'sync':sync,'pin':pin}[sys.argv[1]]()
