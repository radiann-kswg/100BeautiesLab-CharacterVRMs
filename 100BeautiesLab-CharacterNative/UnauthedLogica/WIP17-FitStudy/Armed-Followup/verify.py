"""Validate recorded evidence and the actual local binary models. Python 3.12 + NumPy."""
import json
import sys
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
fit = here.parent
selected = fit/'Armed-27-r3/Stance/Selected'
ld = fit/'LD1-fold'
sys.path.insert(0, str(fit/'Armed-27/Tools'))
from packet import File, digest


def read(p):
    return json.loads(p.read_bytes())


def verify_armed(n):
    tag = '7274IS'+n
    folder = here/tag
    src = selected/tag
    target = next(folder.glob('*.vrm'))
    info = read(folder/'fit.json')
    assert info['candidate']==digest(target)
    assert info['normal35']==digest(fit/'Normal-35/Models'/tag/(tag+'-WIP.vrm'))
    assert info['selected']==digest(src/target.name)
    proof = read(folder/'blend-proof.json')
    assert digest(next(folder.glob('*.blend')))==proof['blend']
    assert proof['candidate']==info['candidate'] and proof['maxVertexMm']<.001
    pairs = read(folder/'pairs.json')
    assert pairs['sha256']==info['candidate']
    log = read(here/'Unity'/(n+'.json'))
    assert log['ok'] and log['humanoid'] and log['tray']==205 and log['cycle']==96
    assert abs(log['travel']-490)<.001 and log['hold']<.001
    old, model = File(src/target.name), File(target)
    for field in ('nodes','skins','materials','animations'):
        assert old.doc[field]==model.doc[field]
    for name,frames in [('CoreTray',205),('ArmsCycle',96)]:
        check = pairs['clips'][name]
        assert not check['pairs'] and check['frames']==frames and proof['actions'][name]['frames']==frames
    for clip in model.doc['animations']:
        for sampler in clip['samplers']:
            for k in ('input','output'):
                assert np.array_equal(old.get(sampler[k]),model.get(sampler[k]))
    for p in folder.glob('*-Armored-*.json'):
        assert digest(p)==digest(src/p.name)
    total, radius = 0,0.
    for obj,orig in zip(model.doc['meshes'],old.doc['meshes'],strict=True):
        p, = obj['primitives']
        source, = orig['primitives']
        total += len(model.get(p['indices']))//3
        if obj['name'].startswith('Core Core '):
            v = model.get(p['attributes']['POSITION']).astype(float)*1000-info['centerMm']
            radius = max(radius,float(np.linalg.norm(v,axis=1).max()))
        elif obj['name']!='Tray Frame':
            assert p==source
            for j in [p['indices'],*p['attributes'].values()]:
                assert np.array_equal(model.get(j),old.get(j))
    assert abs(radius-info['radiusMm'])<.001 and radius<=175
    assert total==info['triangles']==proof['triangles'] and total<=250000
    print(tag,info['candidate'][:12],total,'triangles; core radius mm',round(radius,5))


def verify_ld():
    folder = here/'755IU-LD1'
    target = next(folder.glob('*.vrm'))
    sha = digest(target)
    original = ld/'BearingFit'/folder.name/target.name
    q, m = File(target),File(original)
    assert read(here/'before.json')['sha256']==digest(original)
    assert m.nodes==q.nodes and m.skin==q.skin and q.doc['materials']==m.doc['materials']
    assert len(q.joints)==86 and len(q.doc['materials'])==11
    assert q.bin[:len(m.bin)]==m.bin
    diff = [a['name'] for a,b in zip(q.doc['meshes'],m.doc['meshes'],strict=True) if a!=b]
    assert diff==['ShinL Ivory']
    assert sum(len(q.get(p['indices']))//3 for obj in q.doc['meshes'] for p in obj['primitives'])==249968
    for key in ['tray','cycle','lights']:
        p = next(folder.glob('*-'+key+'.json'))
        assert digest(p)==digest(original.parent/p.name)
    assert m.doc['animations'][:2]==q.doc['animations'][:2]
    worst = 0.
    for clip,prev in zip(q.doc['animations'][2:],m.doc['animations'][2:],strict=True):
        key = {'ToGatling':'gatling','ToTwin':'twin'}[clip['name']]
        js = read(next(folder.glob('*-'+key+'.json')))
        tracks = {(t['bone'],t['rotation']):t['data'] for t in js['tracks']}
        assert js['frames']==145 and js['fps']==24 and prev['channels']==clip['channels']
        for c in clip['channels']:
            bone = q.nodes[c['target']['node']]['name']
            prop = c['target']['path']
            assert prop in ('translation','rotation')
            rot = prop=='rotation'
            s = clip['samplers'][c['sampler']]
            if not bone.startswith(('Bridge','Clevis')):
                assert s==prev['samplers'][c['sampler']]
            frames = q.get(s['input']).ravel().astype(float)*24
            assert np.all(np.diff(frames)>0)
            sel = np.searchsorted(frames,np.arange(145)-.00003)
            assert abs(frames[sel]-np.arange(145)).max()<.00003
            v = q.get(s['output'])[sel]
            ext = np.reshape(tracks[bone,rot],v.shape)*([1,-1,-1,1] if rot else [-1,1,1])
            if rot:
                ext = np.where((v*ext).sum(1,keepdims=True)<0,-ext,ext)
            worst = max(worst,float(np.max(abs(ext-v))))
    assert worst<.000001
    for name,step,count in [('clearance',64,1171),('dense',128,1171),('rim',64,44),('joints',256,0)]:
        data = read(here/(name+'.json'))
        assert data['sha256']==sha and data['subdivision']==step
        assert set(data['clips'])=={'ToGatling','ToTwin'}
        for mode,r in data['clips'].items():
            assert r['pairs']==count and not r['hits']
            if name!='dense':
                assert r['poses']==step*144+1
            if name=='joints':
                peak = max(r['gapsMmAndFrame'].values())
                assert peak[0]<.05
                print(mode,'peak bridge offset [mm, frame]',peak)
    for host,count in [('LE2',366),('LR1',366),('LR3',370)]:
        o = read(here/'Unity'/(host+'-vs-LD1.json'))
        assert o['guestSha256']==sha and o['samples']==count and o['surfaceClear']
        assert o['playMode']['ok'] and o['playMode']['firstRelease']==(121 if host=='LR3' else -1)
        rig = (selected if host!='LR3' else selected.parents[1]/'Paired')/('755IU-'+host)
        assert o['hostSha256']==digest(next(rig.glob('*.vrm')))
        for k,v in o['motionAndDriverSha256'].items():
            p = next(root/k for root in [folder,rig,ld,ld/'Receiver',ld/'Clearance'] if (root/k).exists())
            assert digest(p)==v, k
    print('755IU-LD1',sha[:12],'Unity and VRM track error',worst)


if __name__=='__main__':
    for n in ('82','225'):
        verify_armed(n)
    verify_ld()
