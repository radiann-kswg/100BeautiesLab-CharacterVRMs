from pathlib import Path
import json,shutil,hashlib
home=Path(__file__).resolve().parent
out=home.parents[3]/'.cache/pr8-core35/LiteOutput'
report=json.loads((out/'comparison.json').read_text('utf8'))
assert report['play'] and report['gpu'].startswith('NVIDIA GeForce RTX')
rows={q['unit']:q for q in json.loads((home/'survey.json').read_text('utf8'))['trials']}
assert sorted(p['unit'] for p in report['pairs'])==['755IU-LD1','755IU-LR1']
files=['comparison.json']
for p in report['pairs']:
    u=p['unit'];r=rows[u]
    assert p['full']==r['sourceSha'] and p['lite']==r['candidateSha']
    assert p['fullTris']==r['total'] and p['fullTris']-p['liteTris']==r['deepRemoved']
    assert p['samples']==301 and p['shots']==217 and p['covered']>1000 and p['travel']>.01
    assert max(p['coreOffset'],p['maxTrackError'],p['lampError'])<.0001
    files.extend(u+'-'+shot+'-'+ver+'.png' for shot in ('service','angle') for ver in ('full','lite'))
dest=home/'Unity';dest.mkdir(exist_ok=True)
for name in files:
    shutil.copy2(out/name,dest/name)
    assert (dest/name).read_bytes()==(out/name).read_bytes()
print(report)
