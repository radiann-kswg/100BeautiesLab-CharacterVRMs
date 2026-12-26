"""Validate the isolated Unity imports, play logs and movie, then collect review evidence."""
from pathlib import Path
import hashlib, json, struct, shutil
out=Path(__file__).resolve().parent
root=out.parent
project=root.parents[5]/'.cache/wip17/Unity'
results=project/'PlaySelectedResults'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
for src in [root/'StanceMotion.cs',out/'PlaySelected.cs']:
    assert sha(src)==sha(project/'Assets'/src.name)
rows={}
for n in '82 225 06 89 189 LE2 LR1 ID1'.split():
    folder=root/(('7274IS' if n.isdigit() else '755IU-')+n)
    model,=folder.glob('*.vrm')
    batch=[model,*folder.glob('*-Armored-*.json')]
    assert len(batch)==(5 if n in ['ID1','LE2','LR1'] else 4)
    for src in batch:assert sha(src)==sha(project/'Assets/Selected7'/src.name)
    checks=read(folder/'pairs.json')
    assert sha(model)==checks['sha256']
    clips=checks['clips']
    assert all(not x['hit_pairs'] for x in clips.values())
    log=read(results/(n+'.json'))
    assert log['id']==n and log['ok'] and log['humanoid'] and log['play'] and not log['litMismatch']
    assert log['tray']==205 and log['cycle']==(480 if n=='ID1' else 96)
    assert log['returnError']<.05 and log['drift']<.02 and log['lampError']<.0001
    if n=='ID1':
        assert log['drive']==289 and log['displayStates']==10 and log['driveReturn']<.02
        assert read(folder/'drive-proof.json')['vrm']==sha(model)
    if n=='225':assert log['pallets']==31 and log['pitchError']<.01
    frames=sum(log[key] for key in ['tray','cycle','dock','drive'])
    assert frames==sum(clip['frames'] for clip in clips.values())+log['drive']
    rows[n]=dict(input={p.name:sha(p) for p in batch},frames=frames,unity=log)
    for shot in results.glob(n+'-*.png'):
        shutil.copyfile(shot,out/shot.name)
movie=results/'ID1-drive.mp4'
b=movie.read_bytes()
assert b'avc1' in b and struct.unpack_from('>I',b,b.index(b'stsz')+12)[0]==288
timescale,duration=struct.unpack_from('>II',b,b.index(b'mdhd')+16)
assert abs(duration/timescale-12)<.001
shutil.copyfile(movie,out/movie.name)
report=dict(frames=sum(a['frames'] for a in rows.values()),controller=sha(root/'StanceMotion.cs'),
            driver=sha(out/'PlaySelected.cs'),clip=dict(frames=288,fps=24,sha256=sha(movie)),models=rows)
assert report['frames']==3371
(out/'Unity.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print(report['frames'],'frames. Maximum position / basis error x1000:',max(q['unity']['trackError'] for q in rows.values()))
