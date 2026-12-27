"""Paired outcomes on identical support inputs. Keep held-out rates separate from tuning."""
import csv, json, math, statistics as st, os, hashlib
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parent
prev=Path(os.environ.get('NORMAL16',root.parent))/'Stability'
def read(p):return json.loads(p.read_bytes())
def csvdata(p):
    with p.open(encoding='utf-8-sig',newline='')as f:yield from csv.DictReader(f)
def assess(folder):
    hulls=read(folder/'hulls.json')['hulls']
    ref={};kind={}
    locked={h['id']:h for h in read(prev/'Locked/Drive/hulls.json')['hulls']}
    baseline=read(root/'verified.json')['models']
    for group in ['Control','Alt']:
        src=prev/group
        for h in read(src/'hulls.json')['hulls']:
            if h['id']not in ['06','189']:continue
            assert h in hulls
            kind[h['sha']]=group
            if group=='Control':
                r=locked[h['id']]
                assert r['sha']==next(v['prior']for v in baseline if v['id']==h['id'])
                for k in ['tri','mass','phi','cg']:assert r[k]==h[k],k
                assert max(abs(a-b) for a,b in zip(r['xyz'],h['xyz'],strict=True))<1e-6
        for a in csvdata(src/'trials.csv'):
            ref[a['sha'],a['hz'],a['direction'],a['mode']]=a
    assert len(hulls)==len(kind)==4
    runs={}; traces=defaultdict(list);matched=0
    def key(a):return a['sha'],int(a['hz']),int(a['direction']),a['mode'].split('_')[1]
    for a in csvdata(folder/'traces.csv'):
        traces[key(a)].append(a)
    for a in csvdata(folder/'trials.csv'):
        k=key(a);sha,hz,d,law=k
        assert k not in runs and law in ['ref','tuned']
        assert int(a['vertices'])==120 and float(a['ballast'])==6 and float(a['friction'])==.5
        assert len(traces[k])==300 and abs(float(traces[k][-1]['s'])-5)<1e-5
        for name in ['x','z']:assert float(a[name])==float(traces[k][-1][name])
        if law=='ref' and hz in (240,360,480) and (d or (sha,str(hz),'0','hold')in ref):
            r=ref[sha,str(hz),str(d),a['mode'].split('_')[0]]
            for field in ('x','z','maxZ','tailTravel','tailSpeed'):assert float(r[field])==float(a[field]),(k,field)
            matched+=1
        z={col:1000*float(a[col])for col in ('x','z','maxZ','reverse','drawdown','wander','tailTravel','tailSpeed','stroke','targetError','cookError')}
        assert math.isclose(z['targetError'],math.hypot(z['x']-1040*d,z['z']),abs_tol=.0002)
        z.update(id=a['id'],sha=sha,group=kind[sha],law=law,hz=hz,sign=d,advance=d*z['x'],force=float(a['force']))
        runs[k]=z
    assert len(runs)==len(traces)==100 and matched>=24
    results=[]
    for label,rates in [('main',[240,360,480]),('extra',[300,420]),('all',[240,300,360,420,480])]:
        for n,d in [('06',None),('06',1),('06',-1),('189',None),('189',1),('189',-1),('189',0)]:
            for law in ['ref','tuned']:
                v=[x for x in runs.values() if x['law']==law and x['id']==n and x['hz']in rates and (x['sign']==d if d is not None else x['sign']!=0)]
                a=dict(id=n,set=label,sign=d,law=law,count=len(v),slow=sum(x['tailSpeed']<=30 for x in v),
                    reached=sum(x['advance']>=500 for x in v),minAdvance=min(x['advance']for x in v))
                for k in ['maxZ','reverse','drawdown','wander','tailTravel','tailSpeed','stroke','targetError','force']:
                    y=[x[k] for x in v];a[k]=st.mean(y);a[k+'Worst']=max(y)
                results.append(a)
                if d in [None,0]or (n=='189' and d==-1):
                    print(label,n,d,law,a['slow'],*[round(a[k],1)for k in ('minAdvance','maxZ','maxZWorst','reverse','drawdown','wander','tailTravel','targetError')])
    (folder/'paired.json').write_text(json.dumps(dict(exactComparisons=matched,results=results,runs=list(runs.values())),indent=1)+'\n',encoding='utf8')
if __name__=='__main__':assess(root/'Drive')
