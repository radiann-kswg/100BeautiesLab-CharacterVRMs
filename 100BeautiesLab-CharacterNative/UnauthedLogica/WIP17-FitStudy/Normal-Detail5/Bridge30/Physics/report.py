"""Compare all profiles at paired hull, rate and friction on reprojected runs."""
from pathlib import Path
import csv,json,hashlib
D=Path(__file__).resolve().parent
sha=hashlib.sha256((D.parent/'Models/7274IS30/7274IS30-WIP.vrm').read_bytes()).hexdigest()
output={}
for name in ('Pilot','Main','Extra','Blind'):
    root=D/name
    stats=json.loads((root/'stats.json').read_bytes())
    assert stats['sha']==sha and 'NVIDIA' in stats['device']
    with (root/'paired.csv').open() as h:
        points={}
        for r in csv.DictReader(h):
            key=r['shape'],r['mu'],r['hz']
            points.setdefault(r['profile'],{})[key]={k:float(v) for k,v in r.items() if k not in ['profile','shape','mu','hz']}
    for p,rows in points.items():
        assert rows.keys()==points['1076350305'].keys()
        a=stats['metrics'][p]
        print(name,p,a['reach'],*[round(a[k],2) for k in ('short','side','mean','peakError','reverseMax','over','speed','drift','below')],a['slow'],a['sideWorse'])
    output[name]=stats
assert sum(g['trials'] for g in output.values())==1116
print('Total',sum(g['poses'] for g in output.values()))
