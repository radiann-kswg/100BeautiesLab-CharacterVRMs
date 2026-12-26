"""Check all local variants and archived docking reports. --collect imports only test records."""
import json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
folder=root/'755IU-LD1'
old=root.parent/'Swivel/755IU-LD1'
rigs=root.parents[1]/'Armed-27-r3'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
candidate=read(root/'candidate.json')
models=[sha(next(d.glob('*.vrm'))) for d in (old,folder)]
assert models==[candidate['base'],candidate['candidate']]
assert candidate['endFaceCornerErrorMm']<.001
assert len(candidate['motion'])==5
for f,h in candidate['motion'].items():assert sha(old/f)==h==sha(folder/f)
pairs=read(folder/'pairs.json')
gpu=read(folder/'cuda.json')
assert gpu['sha']==pairs['sha256']==models[1] and gpu['triangles']==244568
for name,clip in pairs['clips'].items():
    prev=set(read(old/'pairs.json')['clips'][name]['pairs'])
    current=set(clip['pairs'])
    assert prev-current==({'BeltL | FoldL0_0'} if name=='ToTwin' else set()) and not current-prev
    assert gpu['motion'][name]['frames']==clip['frames'] and gpu['motion'][name]['orthogonal']<1e-5
    print(name,clip['frames'],len(prev),'->',len(current))
sub=read(root/'subframes.json')
assert sub['steps']==64
for ind,variant in enumerate(['before','trial']):
    data=sub[variant]
    assert data['sha256']==models[ind]
    assert len(data['ToTwin']['hits'])==[124,0][ind] and len(data['ToGatling']['hits'])==13
    assert all(data[k]['samples']==9217 for k in ('ToTwin','ToGatling'))
repro=read(root/'reprojection.json')
assert [repro['testedGuest'],repro['candidate']]==models
drivers=[root.parent/'GripGate.cs',root.parent/'Receiver/LD1Docking.cs',root.parent/'Clearance/LD1Test.cs']
for idx,kind in enumerate(('selected','guide')):
    session=Path('.cache/ld1-'+kind+'-coop')
    capt=session/'.cache/wip17/Unity/DockResults'
    output=root/'Unity'/['Swivel','ReturnGuide'][idx]
    if '--collect' in sys.argv:output.mkdir(exist_ok=True,parents=True)
    for unit in ('LE2','LR1','LR3'):
        name=unit+'-vs-LD1.json'
        host=(rigs/('Paired' if unit=='LR3' else 'Stance/Selected'))/('755IU-'+unit)
        record=read(session/'Audit'/name if '--collect' in sys.argv else output/name)
        assert record['hostSha256']==sha(next(host.glob('*.vrm')))
        assert record['guestSha256']==models[idx]
        assert record['surfaceClear'] and not record['pairs'] and not record['hits']
        assert not record['fittings']['guest'] and not record['fittings']['host']
        log=record['playMode']
        assert log['ok'] and log['play'] and log['waitCore'] and log['waitHands'] and log['attached']
        assert log['firstRelease']==(121 if unit=='LR3' else -1)
        assert record['samples']==log['steps']+1==(370 if unit=='LR3' else 366)
        other=repro['units'][unit]
        assert not other['leafVsHost'] and not other['leafVsFittings'] and other['hostSha256']==record['hostSha256']
        if idx==0:assert other['posesSha256']==record['posesSha256']
        if idx:
            reference=read(root/'Unity/Swivel'/name)
            assert all(record[k]==reference[k] for k in ('posesSha256','namesSha256','hostSha256'))
        for key,value in record['motionAndDriverSha256'].items():
            path,=[p for p in [*drivers,host/key,folder/key] if p.is_file() and p.name==key]
            assert sha(path)==value
        if '--collect' in sys.argv:
            assert record['posesSha256']==sha(capt/(unit+'.bin'))
            assert record['namesSha256']==sha(capt/(unit+'.txt'))
            assert log==read(capt/(unit+'.json'))
            (output/name).write_bytes((session/'Audit'/name).read_bytes())
            if idx:
                for frame in (36,120,145):
                    png=unit+'-'+str(frame)+'.png'
                    data=(capt/png).read_bytes()
                    assert data[:8]==b'\x89PNG\r\n\x1a\n'
                    (output/png).write_bytes(data)
        if idx:
            for f in (36,120,145):assert (output/(unit+'-'+str(f)+'.png')).is_file()
        print(kind,unit,record['samples'],log['firstRelease'],log['wristError'])
