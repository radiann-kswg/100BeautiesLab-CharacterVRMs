"""From the workspace root: python -B .../collect.py .cache/wip16 <normalBodyWip>"""
from pathlib import Path
import sys,hashlib,json,shutil,csv
import numpy as np
W=Path(__file__).resolve().parents[1]
dest=W/'Validation'
sys.path.insert(0,str(W.parent/'WIP13'))
from extract_motion import read
cache=Path(sys.argv[1]);db=Path(sys.argv[2])
J=W.parent/'WIP09-Blender-Shared/JointLedger/series'
source=json.loads((J/'vrm.json').read_text(encoding='utf8'))
units=cache/'Unity/Assets/Units'
result=cache/'Unity/ReleasePlay'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ensure(src,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not out.exists():shutil.copyfile(src,out)
    assert digest(src)==digest(out),out
def verify_tracks(path,jpath,armed):
    d,fetch=read(path)
    motion=json.loads(jpath.read_text())
    clip,=d['animations']
    assert d['extensions']['VRMC_vrm']['meta']['version']=='WIP16'
    assert clip['name']==('CoreBay' if armed else 'CoreDeploy')
    assert motion['frames']==205 and motion['fps']==24 and motion['model']==path.name[:-8]
    assert all('targets' not in p for m in d['meshes'] for p in m['primitives'])
    tracks=motion['tracks']
    assert len(clip['channels'])==len(tracks)
    for t,ch in zip(tracks,clip['channels']):
        src=clip['samplers'][ch['sampler']]
        assert ch['target']['path']==('rotation' if t['rotation'] else 'translation')
        assert d['nodes'][ch['target']['node']]['name']==t['bone']
        assert np.max(abs(np.asarray(fetch(src['input']))*24-np.arange(205)))<.0001
        sign=[1,-1,-1,1] if t['rotation'] else [-1,1,1]
        vals=np.asarray(fetch(src['output'])).reshape(205,-1)
        assert np.max(abs(vals*np.array(sign)-np.asarray(t['data']).reshape(205,-1)))<.000001
    return len(tracks)
assert digest(cache/'Unity/Assets/AutomatonDeployment.cs')==digest(Path('Assets/100BeautiesLab-CharacterVRM/7274Automata/AutomatonDeployment.cs'))
manifest={};clear=[]
for n in sorted([*source,'181'],key=int):
    tag='7274IS'+n
    rec=json.loads((cache/'geo'/('clearance-'+n+'.json')).read_text())
    rec['mount_pairs']=json.loads((cache/'geo'/('mounts-'+n+'.json')).read_text())
    if n=='181':
        assert 'Nameplate' in np.load(cache/'geo/181.npz')['names']
        rec['number']=['Nameplate']
    rec['mount_pairs']={k:[min(v),max(v),len(v)] for k,v in rec['mount_pairs'].items()}
    assert rec['core_delta_mm']<.01 and not any(x['group'] not in ('doors','arm_mount') for x in rec['intersections'])
    assert abs(rec['floor_min']-(60 if n=='27' else 0))<.01
    for armor in (False,True):
        key=tag+('-Armored' if armor else '')
        folder=(W/'series16/Armored' if armor else W/'series16')/key
        vrm=folder/(key+'-WIP.vrm');motion=folder/(key+'-motion.json')
        if not armor and n!='181':
            assert digest(units/vrm.name)==digest(db/tag/vrm.name)==source[n]['sha256']
            ensure(units/vrm.name,vrm);ensure(units/motion.name,motion)
        assert digest(vrm)==digest(units/vrm.name)==rec['sha256' if armor else 'core_sha256']
        assert digest(motion)==digest(units/motion.name)
        tr=verify_tracks(vrm,motion,armor)
        manifest[key]=dict(path=vrm.relative_to(W).as_posix(),sha256=digest(vrm),motion_sha256=digest(motion),tracks=tr)
        if armor:
            meta=json.loads((folder/'core.json').read_text(encoding='utf8'))
            assert rec['blend_sha256']==digest(folder/(key+'-jointed.blend'))
            rec['floor_fix']=meta.get('floor_fix')
    clear.append(rec)
assert len(manifest)==26
floor=json.loads((dest/'floor.json').read_text())
assert {r['unit'] for r in floor}=={*source,'181'} and len(floor)==13
for r in floor:
    assert r['sha256']==manifest['7274IS'+r['unit']]['sha256']
    assert len(r['lowest_mm'])==205 and min(r['lowest_mm'])>-.001
assert json.loads((dest/'proof-181.json').read_text())['sha256']==manifest['7274IS181']['sha256']
(dest/'clearance.json').write_text(json.dumps(clear,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
report=json.loads((result/'play.json').read_text())
assert report['playMode'] and report['fps']==24 and report['screens']==78 and report['videoFrames']==204
assert len(report['results'])==26 and {x['model'] for x in report['results']}==manifest.keys()
for row in report['results']:
    assert row['ok'] and row['checks']==205 and row['channels']==manifest[row['model']]['tracks'],row
    for frame in ['001','042','088']:
        png=row['model']+'-F'+frame+'.png'
        ensure(result/png,dest/'shots'/png)
for name in ['play.json','181-cycle.mp4']:ensure(result/name,dest/name)
with (dest/'play.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,list(report['results'][0]));writer.writeheader();writer.writerows(report['results'])
print('validated',len(manifest),'VRMs,',len(clear),'bays,',report['screens'],'screens,',report['videoFrames'],'movie frames')
