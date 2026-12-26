"""Offline release consistency test. Does not run Unity or solve another route."""
from pathlib import Path
import json,hashlib
here=Path(__file__).resolve().parent
paired=here.parent.parent/'Armed-27-r3/Paired'
source=here/'755IU-LD1'
receiver=here.parent/'Receiver'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def check(folder=here):
    source=folder/'755IU-LD1'
    records=receiver/'Verification' if folder==here else folder/'Unity'
    vrm=sha(next(source.glob('*.vrm')))
    g=read(source/'cuda.json')
    dims=read(source/'dimensions.json')
    check=read(source/'pairs.json')
    assert vrm==check['sha256']==dims['output']==g['sha']
    assert g['triangles']==dims['triangles']<=250000
    assert abs(g['motion']['CoreTray']['rest'][1][1]-1300)<.001
    for name,clip in check['clips'].items():
        assert clip['frames']==g['motion'][name]['frames']
        assert g['motion'][name]['orthogonal']<1e-5
        assert clip['hit_pairs']==len(clip['pairs'])
        if name.startswith('To'):
            assert all('Fold' in p or 'Bridge' in p for p in clip['pairs'])
            dim=dims['motion'][name]
            assert dim['lengthMm']==([800,800] if name=='ToTwin' else [1100])
            assert dim['axisGapMaxMm']<.001 and dim['supportErrorMm']<.002
            assert dim['initialMatrixMaxDelta']<1e-5
            assert str(clip['hit_pairs']) in (folder/'index.html').read_text(encoding='utf8')
        else:
            assert clip['hit_pairs']==0
        print(name,clip['frames'],'frames, internal pairs',clip['hit_pairs'])
    for unit in ('LE2','LR1','LR3'):
        host=paired/('755IU-'+unit)
        a=read(records/(unit+'-vs-LD1.json'))
        b=read(folder/'Unity'/(unit+'.json'))
        assert a['guestSha256']==vrm and sha(next(host.glob('*.vrm')))==a['hostSha256']
        assert a['surfaceClear'] and a['samples']==b['steps']+1 and b==a['playMode']
        assert b['ok'] and b['waitHands'] and b['waitCore'] and b['attached']
        assert b['firstRelease']==(121 if unit=='LR3' else -1)
        for name,expected in a['motionAndDriverSha256'].items():
            path,=[p/name for p in (here,here.parent,receiver,source,host) if (p/name).is_file()]
            assert sha(path)==expected,name
        for i in (1,36,51,83,111,120,134,145):
            assert (folder/'Unity'/f'{unit}-{i}.png').read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
        print(unit,a['samples'],'poses, inter-unit and hardware surface pairs zero')
if __name__=='__main__':check()
