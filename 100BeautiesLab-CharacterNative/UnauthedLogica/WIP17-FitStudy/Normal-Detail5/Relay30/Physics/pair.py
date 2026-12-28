"""Keep the repeat in its original order and flag runs which diverge between batches."""
from pathlib import Path
import csv,json,hashlib
P=Path(__file__).parent
m=hashlib.sha256((P.parent/'Models/7274IS30/7274IS30-WIP.vrm').read_bytes()).hexdigest()
def rows(d,k):
    return {(x['shape'],x['mu'],x['hz']):x for x in csv.DictReader((d/'paired.csv').open()) if x['profile']==str(k)}
def compare(a,b):
    assert len(a)==72 and a.keys()==b.keys()
    def diff(f):return [float(b[k][f])-float(a[k][f]) for k in a]
    def failures(v):return [[*k,float(row['reach'])] for k,row in v.items() if float(row['reach'])<500]
    return dict(reached=[72-len(failures(t)) for t in [a,b]],missed=failures(b),
        worse={f:sum(x>.001 for x in diff(f)) for f in ['side','over','error','drift','speed']},
        deltaReachAbovePoint1mm=sum(abs(x)>.1 for x in diff('reach')),
        maxAbsDeltaMm=max(abs(x) for x in diff('reach')))
data={}
for name in ['Main','Extra','Blind','Launch','Replay']:
    j=json.loads((P/name/'stats.json').read_bytes())
    assert j['sha']==m and 'NVIDIA' in j['device']
    if name=='Launch':continue
    data[name]=compare(rows(P/name,1100000002),rows(P/name,1110000009))
    if name=='Replay':
        for c in [336350305,1076350305,1100000002]:
            data['fromBridge'+str(c)]=compare(rows(P.parent.parent/'Bridge30/Physics/Blind',c),rows(P/name,c))
for c in [1100000002,1110000009]:
    data['order'+str(c)]=compare(rows(P/'Blind',c),rows(P/'Replay',c))
(P/'paired.json').write_text(json.dumps(data,indent=2)+'\n')
print([(k,v['reached'],v['deltaReachAbovePoint1mm']) for k,v in data.items()])
