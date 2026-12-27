"""py -3.12 -B compare.py  動きの直しの前後で、途中だけの接触・つながり・加速を比べる → compare.json
前 .cache/detail6/now<機番>.json(採用版)  後 new<機番>.json"""
import json,sys
from pathlib import Path
here=Path(__file__).resolve().parent; cache=here.parents[3]/'.cache/detail6'; out={}
def load(p): return {' | '.join(sorted(k.split(' | '))):v for k,v in json.loads(p.read_text('utf8'))['clips']['CoreDeploy']['pairs'].items()}
for n in sys.argv[1:] or ('00','07','14','20','112','225'):
    T=json.loads((here/f'timing-{n}.json').read_text('utf8'))
    a,b=load(cache/f'now{n}.json'),load(cache/f'new{n}.json')
    ex=lambda d:{k:max(v['count'][:88])-max(v['count'][0],v['count'][87]) for k,v in d.items() if max(v['count'][:88])>max(v['count'][0],v['count'][87])}
    tr=lambda d:{k for k,v in d.items() if not v['count'][0] and not v['count'][87]}
    ea,eb=ex(a),ex(b); lost=[k for k,v in a.items() if min(v['count'][:88])>0 and (k not in b or min(b[k]['count'][:88])==0)]
    out[n]=dict(transient_pairs=[len(tr(a)),len(tr(b))],excess=[sum(ea.values()),sum(eb.values())],lost=lost,accel=T['accel_max'],speed=T['speed_max'])
    print(n,out[n]); up=sorted(((eb.get(k,0)-ea.get(k,0),k,[i+1 for i,c in enumerate(b[k]['count'][:88]) if c>max(b[k]['count'][0],b[k]['count'][87])],b[k]['parts'][0]) for k in eb),reverse=True)
    print('  増えた',[(d,k,(f[0],f[-1]),p) for d,k,f,p in up[:9] if d>0]); print('  残り',[(v,k,b[k]['parts'][0]) for v,k in sorted(((v,k) for k,v in eb.items()),reverse=True)[:8]])
(here/'compare.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
