"""Verify all nine captured models against the isolated project. Make a local playback pack."""
from pathlib import Path
import hashlib, json, zipfile
here=Path(__file__).resolve().parent
repo=here.parents[3]
temp=repo/'.cache/wip17/Unity'
assets=Path('Assets/100BeautiesLab-CharacterVRM/7274Automata')
driver=repo/assets/'AutomatonDeployment.cs'
preview=here/'Unity'
checks=here/'Validation'
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    play=read(preview/'play.json')
    assert play['playMode'] and play['fps']==24 and play['updateIntervals']==204 and play['maxStepError']<1e-5
    assert play['videoFrames']==204 and play['screens']==27 and len(play['results'])==9
    assert sha(driver)==sha(temp/'Assets'/driver.name)
    assert sha(here/'Wip17Group.cs')==sha(temp/'Assets/Wip17Group.cs')
    data=read(checks/'measurements.json')['units']
    pairs={'AutomatonDeployment.cs':driver}
    sources={}
    for num,row in zip('82 89 93 124 189 225 280 381 382'.split(),play['results']):
        tag='7274IS'+num
        folder=(here/'Models' if num in data else here.parent/('Pilot-'+num))/tag
        assert row['model']==tag and row['checks']==205 and row['ok']
        assert row['validAvatar'] and row['radiusMm']<=175
        for f in (1,42,88):
            pic=preview/(tag+'-F%03d.png'%f)
            assert pic.stat().st_size>2048
        if num in data:
            check=data[num]
            collisions=read(checks/'Contacts'/(num+'-contacts.json'))
            assert check['passes'] and check['sha256']==collisions['sha256']==sha(folder/(tag+'-WIP.vrm'))
            assert collisions['F88']==0
            assert abs(check['stand_span_mm']-row['heightMm'])<.01
            assert abs(max(check['radius_mm'])-row['radiusMm'])<.01
            assert check['vertices']==row['vertices']
            sources[tag]=dict(blend=sha(folder/(tag+'-jointed.blend')))
        for suffix in ('-WIP.vrm','-motion.json'):
            p=folder/(tag+suffix)
            assert sha(p)==sha(temp/'Assets/Units'/p.name)
            pairs['Units/'+p.name]=p
        motion=read(p)
        assert motion['model']==tag and motion['fps']==24 and motion['frames']==205
        assert len(motion['tracks'])==row['channels']
    manifest=dict(playback={name:sha(p) for name,p in pairs.items()},models=sources,
                  previews={p.name:sha(p) for p in preview.iterdir() if p.is_file()},harness=sha(here/'Wip17Group.cs'))
    (checks/'sources.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    paths={**pairs,'PLAY.md':here/'PLAY.md'}
    for d in (checks,preview):
        for p in d.rglob('*'):
            if p.suffix in ('.json','.mp4','.png'):paths[p.relative_to(here).as_posix()]=p
    dst=here/'7274-WIP17-normal-9.zip'
    with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for name,p in paths.items():z.write(p,name)
    with zipfile.ZipFile(dst) as z:
        assert set(z.namelist())==set(paths)
        for name,p in paths.items():
            assert hashlib.sha256(z.read(name)).hexdigest()==sha(p)
    print(len(paths),dst.stat().st_size,sha(dst))
if __name__=='__main__':main()
