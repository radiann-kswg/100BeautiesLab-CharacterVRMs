"""Isolate post-brake changes. Resolve the two sets of hulls by full model hash."""
from summary import *
def run():
    ref={};prior={}
    for source in ('Control','Alt'):
        for a in csvrows(source+'/trials.csv'):
            if a['id'] in ('06','189') and a['direction'] and a['mode']!='old':
                ref[a['sha']]=(source,a['id'])
                prior[a['sha'],key(a)]=a
    data=list(csvrows('Split/trials.csv'))
    trace=list(csvrows('Split/traces.csv'))
    assert len(data)==60 and len(trace)==6300
    buckets=defaultdict(list)
    for i,t in enumerate(data):
        source,n=ref[t['sha']]
        points=trace[105*i:105*(i+1)]
        assert all(key(p)==key(t) for p in points)
        mode,_,law=t['mode'].partition('_')
        baseline=prior[t['sha'],(n,mode,t['direction'],t['hz'])]
        if not law:assert t==baseline
        assert t['brakeX']==baseline['brakeX'] and t['brakeZ']==baseline['brakeZ']
        t['forward']=t['direction']*t['x']
        stop=[(v['x']-t['x0'],v['z']-t['z0']) for v in points if v['s']>2.24999]
        t['reverse20']=sum(max(0,(x-u)*t['direction'])for (x,y),(u,v)in zip(stop,stop[1:]))
        t['targetError']=math.hypot(t['forward']-1.04,t['z'])
        t['from4']=math.hypot(t['tailX'],t['tailZ'])
        for group in (source,'Both'):buckets[n,group,law or 'reference'].append(t)
    output=[]
    for (n,group,law),records in sorted(buckets.items()):
        assert len(records)==(12 if group=='Both'else 6)
        metrics=aggregate(records)
        metrics.update(id=n,source=group,variant=law)
        for k in ('reverse20','targetError','from4'):
            metrics[k]=statistics.mean(v[k] for v in records)
        output.append(metrics)
        print(n,group,law,metrics['reach'],metrics['settled'],*[round(1000*metrics[k]['mean'],1) for k in ('maxZ','stopTravel','tailTravel','endSpeed')],*[round(1000*metrics[k],1)for k in ('reverse20','targetError','from4')])
    (here/'Split/metrics.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':run()
