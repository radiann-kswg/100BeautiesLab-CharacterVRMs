"""Use the solver results, never the presentation offset, for all paired comparisons."""
from supports import *
from stats5 import read as csv_rows, metrics
from ride import PICK
from collections import defaultdict
from statistics import mean
def classify(group):
    d=metrics(group)
    d['lat8']=max(r['maxZ8']*1000 for r in group)
    d['reverse8']=mean(r['reverse8']*1000 for r in group)
    d['end8']=mean(np.hypot(r['miss8'],r['z8'])*1000 for r in group)
    d['hold8']=mean(r['finalTail']*1000 for r in group)
    d['min8']=min(r['direction']*r['x8']*1000 for r in group)
    d['stroke']=max(r['stroke']*1000 for r in group)
    d['stopPos']=sum(r['finalPeak']<=.03 and abs(r['miss8'])<=.03 and abs(r['z8'])<=.03 for r in group)
    d['stopAndReach']=sum(r['finalPeak']<=.03 and r['direction']*r['x']>=.5 for r in group)
    return {k:round(float(v),3) for k,v in d.items()}
def key(r):
    stem=r['id'].split('_')
    return (stem[0],stem[1],int(r['direction']),int(r['hz']),round(r['friction'],2))
def variant(r):return int((r['id'].split('_')+['0'])[2])
def match(rows):
    index={}
    for r in rows:
        k=(*key(r),variant(r))
        assert k not in index
        index[k]=r
    out={}
    for n,v in PICK.items():
        out[n]={}
        for direction in [0,1,-1]:
            pairs=[(index[(*key(b),0)],b) for b in rows if key(b)[0]==n and variant(b)==v and (not direction or key(b)[2]==direction)]
            assert len(pairs)==(24 if direction else 48)
            before,after=zip(*pairs)
            out[n][str(direction)]=dict(base=classify(before),new=classify(after),
                worse={k:sum(b[k]>a[k]+1.e-6 for a,b in pairs) for k in ['maxZ','reverse','finalTail','floor','from5','tailSpeed']},
                version=v,trial=sorted({int(b['profile']) for b in after}))
    return out
def collect(cases):
    result=[];traces={}
    for case in cases:
        rows=csv_rows(HERE/case/'scan.csv')
        result+=rows
        with (HERE/case/'curves.csv').open(encoding='utf-8-sig') as f:
            for line in csv.DictReader(f):
                r=rows[int(line['run'])];k=key(r)
                if variant(r) not in (0,PICK[k[0]]):continue
                strkey='_'.join(map(str,(*k,variant(r))))
                traces.setdefault(strkey,[]).append([round(float(line[c]),2) for c in ['Xmm','Zmm','speedMmS','floorMm']])
    assert len(traces)==480 and all(len(x)==193 for x in traces.values())
    return result,traces
if __name__=='__main__':
    results,tracks=collect(['Final','Damp','Trim'])
    d=match(results)
    save(HERE/'compare.json',d)
    for n in PICK:
        p=d[n]['0']
        print(n,'/ profile',p['trial'],'/ worse',p['worse'])
        for k in ['base','new']:
            print(k,*[round(p[k][field],2) for field in ['minX','reach','maxZ','avgZ','peakOver','reverse','low','tail','miss','floor','max5','stop8','hold8','end8','stopPos']])
    payload=dict(summary=d,curves=tracks,models=read(HERE/'bake.json'),unity=read(HERE/'Unity/play.json'))
    # File-based viewer must work with no web server or remote fonts.
    (HERE/'index.html').write_text((HERE/'viewer.html.in').read_text(encoding='utf8').replace('__RECORDS__',json.dumps(payload,ensure_ascii=False,separators=(',',':'))),encoding='utf8')
