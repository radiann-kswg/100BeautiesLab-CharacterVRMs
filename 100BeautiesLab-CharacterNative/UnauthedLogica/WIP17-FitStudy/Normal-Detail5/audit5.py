"""Bind all results to the exact VRMs and the 69 original Play Mode captures."""
from pathlib import Path
import json,hashlib,sys
from PIL import Image
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    play=read(HERE/'play.json')
    assert play['playMode'] and play['graphics']!='Null' and play['fps']==24
    assert play['screens']==69 and play['updateIntervals']==276 and play['maxStepError']<1e-5
    assert [r['model'][6:] for r in play['results']]==['11','273','30','27','280']
    if play.get('combined'):
        for row in play['results']:
            source=play['sources'].get(row['model'],play['sources']['others'])
            original=read(HERE/source)
            assert row in original['results'] and original['playMode'] and original['device']==play['device']
    frames=[46,48,50,43,47]
    expected=set()
    proof={}
    for game,frame in zip(play['results'],frames):
        tag=game['model']
        n=tag[6:]
        p=HERE/'Models'/tag
        files={k:p/(tag+'-'+k+'.json') for k in ('motion','surface','rest','balance')}
        f={k:read(path) for k,path in files.items()}
        test=read(HERE/f'check-{n}.json')
        supp=read(HERE/f'support-{n}.json')
        sha=digest(p/(tag+'-WIP.vrm'))
        assert sha==game['sha']==test['vrm']==test['runners']['trial']==supp['trial']==f['balance']['trial']==f['surface']['trial']
        assert game['ok'] and game['checks']==205 and game['rockChecks']==49 and game['pairedMaps']==2
        assert game['restReturnMm']==game['liveReturnMm']==game['lastKeyMm']==0
        assert f['motion']['frames']==205 and len(f['motion']['tracks'])==game['channels']==test['tracks']
        assert f['balance']['sub']==16 and len(f['balance']['rotation'])==4*1153 and len(f['rest']['offsetMm'])==13
        assert test['balance']['minimum']>=-.001 and test['balance']['maximumOnFloor']<.01
        assert not test['pelvis']['extra'] and not test['runners']['pairs']
        assert test['deploy']['minimum']>=-.001 and len(test['perimeter'])==61
        assert not supp['shifted'][1]['outside']
        if '--staged' in sys.argv:
            root=next(r for r in HERE.parents if (r/'.git').exists())
            copies=root/'.cache/pr8-core35'/('ParentResults' if play.get('combined') and n=='280' else 'DetailResults')
            for key in ['motion','balance']:assert f[key]==read(copies/files[key].name)
            assert game in read(copies/'play.json')['results']
        if n=='280':
            assert read(HERE/'rigid-280.json')['detail']['sha']==sha
            hand=read(HERE/'handover-280.json')
            assert hand['trial']==sha and not any(hand[k]['added'] for k in ('cheeks','handover','hold'))
        if n=='11':
            outline=read(HERE/'outline-11.json')
            assert outline['detail']['sha']==sha and outline['surface']['pixels']==outline['detail']['pixels']
        shots=['012','037',f'{frame:03d}','063','088','088-Side','088-Bearing','205','205-Side','205-Shoe','217','229-Rock','253-Rock']
        if n=='30':shots.extend(['001-Slide','004-Slide','006-Slide','010-Slide'])
        expected.update(tag+'-F'+s+'.png' for s in shots)
        proof[tag]=dict(vrm=sha,**{key:digest(path) for key,path in files.items()})
        print(tag,sha[:12],len(shots),test['runners']['checks'],game['maxRockFloorErrorMm'])
    assert expected=={p.name for p in (HERE/'plates').glob('*.png')} and len(expected)==69
    photos={}
    for name in sorted(expected):
        path=HERE/'plates'/name
        with Image.open(path) as image:
            assert image.size==(960,960) and image.format=='PNG'
            assert sum(a!=b for a,b in image.getextrema())==3
        photos[name]=digest(path)
        if '--staged' in sys.argv:
            folder='ParentResults' if play.get('combined') and name.startswith('7274IS280-') else 'DetailResults'
            assert photos[name]==digest(root/'.cache/pr8-core35'/folder/name)
    manifest=HERE/'hashes.json'
    data=dict(models=proof,photos=photos)
    if '--record' in sys.argv and '--staged' in sys.argv:
        manifest.write_bytes((json.dumps(data,indent=2)+'\n').encode())
    assert read(manifest)==data
    print('Verified 5 trials and 69 captures')
if __name__=='__main__':verify()
