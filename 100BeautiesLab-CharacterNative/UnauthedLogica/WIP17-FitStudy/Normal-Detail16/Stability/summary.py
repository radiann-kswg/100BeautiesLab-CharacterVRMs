"""Rebuild the local comparison from exact Unity outputs and triangle audit tables."""
import csv, json, math, statistics
from pathlib import Path
from collections import defaultdict
here=Path(__file__).resolve().parent
def read(path):return json.loads((here/path).read_text(encoding='utf-8-sig'))
def csvrows(path):
    with (here/path).open(newline='',encoding='utf-8-sig')as stream:
        for row in csv.DictReader(stream):
            yield {k:(v if k in ('id','mode','sha')else float(v))for k,v in row.items()}
def key(r):return (r['id'],r['mode'],r['direction'],r['hz'])
def load(folder):
    h={v['id']:v for v in read(folder+'/hulls.json')['hulls']}
    data=list(csvrows(folder+'/trials.csv'))
    traces=defaultdict(list)
    for row in csvrows(folder+'/traces.csv'):
        if row['s']>-.001:traces[key(row)].append(row)
    assert len(data)==len(traces)==15*len(h)
    for n in h:
        a=[r for r in data if r['id']==n]
        assert len(a)==15 and sum(not r['direction'] for r in a)==3
        assert {r['mode']for r in a if not r['direction']}>= {'hold','old'}
        assert sorted((r['mode']=='old',r['direction'],r['hz']) for r in a if r['direction'])==sorted((o,d,f)for o in (False,True)for d in (-1,1)for f in (240,360,480))
    for r in data:
        assert all(math.isfinite(v) for v in r.values() if isinstance(v,float))
        assert r['sha']==h[r['id']]['sha'] and r['vertices']==120 and r['ballast']==6 and r['distribution']==0 and r['friction']==.5
        assert r['force']<=550.001 and r['contacts']>0
        t=traces[key(r)]
        assert len(t)==101 and all(abs(v['s']-j/20)<1e-5 for j,v in enumerate(t))
        assert all(abs(t[-1][k]-r[k+'0']-r[k])<.00001 for k in ('x','z'))
        assert abs(math.hypot(t[-1]['vx'],t[-1]['vz'])-r['endSpeed'])<1e-5
        r['forward']=r['direction']*r['x']
        r['points']=[[round((i['x']-r['x0'])*1000,2),round((i['z']-r['z0'])*1000,2),
            round(1000*math.hypot(i['vx'],i['vz']),2)]for i in t]
        r['method']=('old' if r['mode']=='old' else 'active' if r['direction']else 'hold' if r['mode']=='hold' else 'neutral')
    return h,data
def aggregate(t):
    return dict(count=len(t),reach=sum(r['forward']>=.5 for r in t),smallest=min(r['forward']for r in t),settled=sum(r['tailSpeed']<=.03 for r in t),
        **{k:dict(mean=statistics.mean(r[k]for r in t),median=statistics.median(r[k]for r in t),maximum=max(r[k]for r in t))for k in
            'forward maxZ brakeV stopTravel s4 tailTravel tailSpeed endSpeed yawPeak stroke cookError peakX'.split()})
def groups(t):
    def pair(subset):
        return [aggregate([r for r in subset if r['method']==method])for method in ('old','active')]
    run=[r for r in t if r['direction']]
    ok={(r['id'],r['hz'],r['direction'])for r in run if r['method']=='old' and r['forward']>=.5}
    both=[r for r in run if (r['id'],r['hz'],r['direction'])in ok]
    return dict(all=pair(run),both=pair(both) if both else [],heldOut=pair([r for r in run if r['hz']==360]),
        idle={m:aggregate([r for r in t if not r['direction'] and r['method']==m])for m in ['old','neutral','hold']})
def run():
    hull,d=load('Control')
    alt,e=load('Alt')
    linked,held=load('Locked/Drive')
    lr={v['id']:v for v in read('Locked/review.json')}
    assert len(linked)==7 and all(lr[n]['sha']==r['sha'] for n,r in linked.items())
    assert len(hull)==16 and set(alt)=={'189','06'}
    scan={r['id']:r for r in read('clearance.json')}
    play={r['id']:r for r in read('Playback/play.json')['results']}
    table={};flat=[]
    for n,h in hull.items():
        c=scan[n];p=play[n]
        assert c['sha']==p['sha']==h['sha'] and p['ok'] and p['normalContourPixelsChanged']==0
        assert h['startError']<1e-6
        if n in alt:
            assert read('Models/'+n+'/audit.json')['previous']==alt[n]['sha']
            assert alt[n]['cg']==h['cg'] and h['phi']==alt[n]['phi']
        t=[r for r in d if r['id']==n]
        b,a=groups(t)['all']
        table[n]=dict(c=c,p=p,phi=h['phi'],mass=h['mass'],err=h['err'],fixed=lr.get(n),linked=[r for r in held if r['id']==n],trials=t,alt=[r for r in e if r['id']==n],
            models=[x.name for x in sorted((here/'Models'/n).glob('*')) if x.name.endswith(('.vrm','-motion.json','-roll.json'))])
        flat.append(dict(id=n,sha=h['sha'],phi=h['phi'],kg=h['mass'],joints=len(c['joints']),windows=c['windows'],
            localBefore=c['fine']['before'],localAfter=c['fine']['after'],transientBefore=c['coarse']['transientBefore'],transientAfter=c['coarse']['transientAfter'],
            floorMm=p['minDuringMm'],normalContourDiff=p['normalContourPixelsChanged'],clipLiftMm=p['rollMaxMm'],
            beforeReached=b['reach'],afterReached=a['reach'],minAdvanceMm=round(1000*a['smallest'],2),
            **{tag+k:round(1000*q[k][method],2)for tag,q in [('before',b),('after',a)]for k,method in [('maxZ','maximum'),('stopTravel','mean'),('tailTravel','mean'),('endSpeed','mean')]}))
    with (here/'summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=flat[0]);w.writeheader();w.writerows(flat)
    result=dict(main=groups(d),alternative=groups(e))
    (here/'metrics.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (here/'records.js').write_text('window.units='+json.dumps(table,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
    for g in ['all','both','heldOut']:
        for a in result['main'][g]:
            print(g,a['reach'],a['count'],a['settled'],*[round(a[k]['mean']*1000,1)for k in 'forward maxZ brakeV stopTravel s4 tailTravel endSpeed'.split()])
if __name__=='__main__':run()
