"""Verify the CUDA and Unity receipts against the very same VRM packets, then publish a local inspection page."""
from packet import cache,root,digest,tag,target
import json,struct,shutil
from pathlib import Path

out=target.parent
src=cache.parent/'Unity/Play27Results'
validation=out/'Validation'
media=out/'Review'
for folder in [validation,media]:folder.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_bytes())
def save(p,body):p.write_text(json.dumps(body,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
inputs=read(cache/'input.json')
assert len(inputs)==len(set(x['id'] for x in inputs))==27
cards=[];tests={};cuda={};groups=[]
total=0
for entry in inputs:
    n=entry['id']
    model=root/entry['source']
    vrm=next(model.glob('*-Armored-WIP.vrm'))
    for name,sha in entry['files'].items():
        assert digest(model/name)==sha, name
    play=read(src/(n+'.json'))
    gpu=read(cache/(n+'-cuda.json'))
    assert gpu['sha']==digest(vrm) and play['ok'] and play['id']==gpu['id']==n
    assert play['device']==gpu['device'] and 'lampError' in play
    motion=gpu['motion']
    count=sum(m['frames'] for m in motion.values())
    assert count==sum(play[k] for k in ('tray','cycle','dock','gatling','twin'))
    assert all(m['orthogonal']<1e-5 for m in motion.values())
    assert motion['CoreTray']['returnMm']<.001
    if n=='225':assert motion['ArmsCycle']['nextSeatMm']<.001
    if n=='LD1':assert max(x['railGapMm'] for x in motion.values())<.001
    for val,key in zip(motion['CoreTray']['rest'],('low','high')):
        assert abs(val[1]-play[key])<.02,(n,val[1],play[key])
    total+=count
    cuda[n]=gpu;tests[n]=play
    record='同一版を再生'
    detail=None
    if model.parent==target:
        if (model/'check.json').exists():
            detail='check.json'
            check=read(model/detail)
            assert check['sha256'][vrm.name]==gpu['sha']
            assert min(check['sweep']['radius_margin_lower_mm'].values())>=1
            assert not any(set(k.split(' | '))&{'Tray','Slide','Core','Hatch','leftDoor','rightDoor'}
                           for a in check['motion'].values() for k in a['region_pair_hit_frames'])
            pairs=[len(m['peak_triangles_by_part']) for m in check['motion'].values()]
            record='表面交差 '+str(pairs[0])+' / '+str(pairs[1])+' 組'
        else:
            detail='service.json'
            assert read(model/detail)['output']==gpu['sha']
            record='レール試作' if n=='LD1' else '追加部品を装着'
    path='../../'+entry['source']+'/'
    cards.append(dict(id=n,title=tag(n),vrm=path+vrm.name,dir=path,record=record,
                      report=path+detail if detail else path,frames=count,travel=round(play['travel'],1)))
for i in range(3):
    group=cards[9*i:9*i+9]
    clip='Group'+str(i+1)
    expected=max(c['frames'] for c in group)
    b=(src/(clip+'.mp4')).read_bytes()
    # Unity emits one AVC video track. Check MP4 sample count and presentation duration.
    assert b[4:8]==b'ftyp' and b'avc1' in b
    k=b.rindex(b'stsz')
    assert struct.unpack_from('>I',b,k+12)[0]==expected
    k=b.rindex(b'stts')
    size=struct.unpack_from('>I',b,k+8)[0]
    data=[struct.unpack_from('>II',b,k+12+8*j) for j in range(size)]
    tick=struct.unpack_from('>I',b,b.rindex(b'mdhd')+16)[0]
    assert abs(sum(x*y for x,y in data)/tick-expected/24)<.003
    groups.append(dict(name=clip,frames=expected,ids=[c['id'] for c in group[6:]+group[3:6]+group[:3]]))
    for tail in ['.mp4','-87.png','-235.png']:shutil.copyfile(src/(clip+tail),media/(clip+tail))
for row in cards:
    n=row['id']
    for seq in ['CoreTray','ArmsCycle']:
        fn=n+'-'+seq+'.png'
        assert (src/fn).read_bytes()[:4]==b'\x89PNG'
        shutil.copyfile(src/fn,media/fn)
for p in src.glob('*.png'):
    if '-To' in p.name or '-GuestDock' in p.name or '-144.' in p.name:shutil.copyfile(p,media/p.name)
save(validation/'input.json',inputs)
save(validation/'unity.json',tests)
save(validation/'cuda.json',cuda)
save(validation/'movies.json',groups)
html=Path(__file__).with_name('review.html').read_text(encoding='utf-8')
(out/'index.html').write_text(html.replace('/*PACKETS*/[]',json.dumps(cards,ensure_ascii=False)).replace('/*FILMS*/[]',json.dumps(groups)),encoding='utf-8',newline='\n')
print(len(cards),total,groups)
