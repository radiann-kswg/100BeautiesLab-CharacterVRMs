"""Offline check of the Unity reports and mesh readback, including the deployment order."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Clearance'))
from verify import check,read
check(here)
trial=here/'755IU-LD1'
old=here.parent/'Clearance'/'755IU-LD1'
for clip,r in read(trial/'pairs.json')['clips'].items():
    assert all('Fold' in pair and 'Bridge' not in pair and 'Clevis' not in pair for pair in r['pairs'])
    before=read(old/'pairs.json')['clips'][clip]['hit_pairs']
    assert r['hit_pairs']<before if before else not r['hit_pairs']
e=read(trial/'extent.json')
for a,b in [('before','after'),('withoutBeltBefore','withoutBeltAfter')]:
    for mode,poses in e[a].items():
        for key,v in poses.items():
            result=e[b][mode][key]
            assert v['armour']==result['armour']
            assert max(result['protrusion'])<max(v['protrusion'])
            print(b,mode,key,result['protrusion'])
