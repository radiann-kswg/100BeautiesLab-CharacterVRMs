"""Reproduce matched eight-second metrics from the distributed CSVs, with no Unity dependencies."""
from pathlib import Path
import csv,hashlib,json,statistics,math,re
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_bytes())
def csvrows(test):
    with (ROOT/test/'scan.csv').open(encoding='utf8') as f:
        return list(csv.DictReader(f))
def summarize():
    profiles=defaultdict(dict)
    stages={}
    for name in ['Sweep','Late','Paired','Pads']:
        tests=csvrows(name)
        info=read(name+'/audit.json')
        assert len(tests)==info['runs']
        count=sum(int(float(x['hz']))*8+1 for x in tests)
        assert count==info['samples']
        stages[name]=[len(tests),count]
        for t in tests:
            key=(t['id'],float(t['hz']),float(t['friction']))
            p=int(float(t['profile']))
            if name=='Pads':continue
            assert key not in profiles[p]
            profiles[p][key]=t
    selected={}
    for n,direction,base,code in read('selection.json'):
        a=profiles[base];b=profiles[code]
        assert len(a)==36 and a.keys()==b.keys()
        def vals(group,k):
            return [float(group[i][k])*1000 for i in sorted(a)]
        def measures(group):
            x=[v*direction for v in vals(group,'x')]
            side=vals(group,'maxZ8')
            end=[math.hypot(u-direction*1040,v) for u,v in zip(vals(group,'x8'),vals(group,'z8'))]
            return dict(short=min(x),reach=sum(v>=500 for v in x),worst=max(side),avg=statistics.mean(side),
                over=max(0,max(vals(group,'peakX'))-1040),error=statistics.mean(end),maxError=max(end),
                residual=max(vals(group,'from5')),quiet=sum(v<=30 for v in vals(group,'finalPeak')),
                floor=max(vals(group,'floor'))/1000)
        label=n+('F' if direction>0 else 'R')
        selected[label]=dict(old=measures(a),new=measures(b),worseSide=sum(y>x+.01 for x,y in zip(vals(a,'maxZ8'),vals(b,'maxZ8'))))
    return dict(stages=stages,selected=selected)
def check():
    records=read('Unity/play.json')
    assert records['playMode'] and len(records['results'])==5
    gallery=json.loads(re.search(r'^const list=(.*)$',(ROOT/'index.html').read_text(encoding='utf8'),re.M)[1].rstrip(';'))
    images={'7274IS'+n+'-F'+v+'.png' for n,lines in gallery.items() for v in lines}
    assert images=={x.name for x in (ROOT/'Unity').glob('*.png')}
    assert len(images)==records['screens']==108
    for row in records['results']:
        tag=row['model'];n=tag[6:]
        digest=hashlib.sha256((ROOT/'Models'/tag/(tag+'-WIP.vrm')).read_bytes()).hexdigest()
        assert row['ok'] and row['checks']==205 and row['rideChecks']==398
        assert digest==row['sha']==read('bake.json')[n]['trial']==read('protection.json')[n]['sha']
        assert read('protection.json')[n]['closure']==0
        if n=='27':continue
        m=read(n+'-edge.json')
        assert not m['after']['hits'] and m['normalDelta']<.001
        assert read(n+'-pairs.json')['sha']==m['after']['sha']==read('bake.json')[n]['source']
        assert not any(t[2] for t in read(n+'-compare.json').values())
    trial=ROOT/'Relief273'
    model='7274IS273'
    alt=read('Relief273/Unity/play.json')
    row=next(r for r in alt['results'] if r['model']==model)
    digest=hashlib.sha256((trial/'Models'/model/(model+'-WIP.vrm')).read_bytes()).hexdigest()
    assert alt['playMode'] and row['ok'] and row['checks']==205 and row['rideChecks']==398
    assert row['sha']==digest==read('Relief273/shape.json')['trial']
    assert read('Relief273/273-pairs.json')['sha']==digest
    assert read('Relief273/273-pairs.json')['pairs']=={}
    assert {x.name for x in (trial/'Unity').glob('*.png')}=={s for s in images if s.startswith(model+'-')}
    print(json.dumps(summarize(),indent=2))
if __name__=='__main__':check()
