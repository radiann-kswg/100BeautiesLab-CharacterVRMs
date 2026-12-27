"""Matched trials. All distances in mm, speed in mm/s."""
from control import OUT
import csv, json, statistics, math, sys
from collections import defaultdict

def score(test):
    grouped=defaultdict(list)
    with (OUT/test/'scan.csv').open(encoding='utf8') as f:
        for t in csv.DictReader(f):
            key=t['id'].split('_')[0]+('+' if float(t['direction'])>0 else '-')
            grouped[key,int(float(t['profile']))].append(t)
    result=[]
    for (key,code),ts in sorted(grouped.items()):
        assert len(set((r['id'],r['hz'],r['friction']) for r in ts))==len(ts)
        def col(k):return [float(t[k])*1000 for t in ts]
        side=col('maxZ8')
        dist=[x*float(t['direction']) for x,t in zip(col('x'),ts)]
        overshoot=[max(0,x-1040) for x in col('peakX')]
        error=[math.hypot(x-float(t['direction'])*1040,z) for t,x,z in zip(ts,col('x8'),col('z8'))]
        metrics=dict(shortest5=min(dist),meanSide=statistics.mean(side),worstSide=max(side),worstOver5=max(overshoot),meanMiss=statistics.mean(error),worstMiss=max(error),drift=max(col('from5')),quiet=sum(x<=30 for x in col('finalPeak')),under=max(0,max(col('floor'))/1000))
        rec=dict(key=key,code=code,runs=len(ts),passed=sum(x>=500 for x in dist),**{k:round(x,2) for k,x in metrics.items()})
        result.append(rec)
        print(*list(rec.values())[:2],*(round(x) for x in metrics.values()))
    (OUT/test/'scores.json').write_text(json.dumps(result,indent=1)+'\n',encoding='utf8')
if __name__=='__main__':
    for test in sys.argv[1:]:score(test)
