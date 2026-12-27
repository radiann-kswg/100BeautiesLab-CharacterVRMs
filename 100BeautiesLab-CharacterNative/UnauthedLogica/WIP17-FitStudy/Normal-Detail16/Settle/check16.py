"""Read both generations of VRMs. Count pair-time samples and distinguish removed pairs from shorter contacts."""
from scan16 import *
import os
def lookup(rows):
    return {tuple(sorted((x,y))):sum(s[-1] for s in spans) for x,y,spans in rows}
def verify(n):
    old=scan(n)
    new=read(folder/'Survey'/(n+'.json'))
    target=current(n)/n
    meta=read(target/'model.json')
    h=digest(next(target.glob('*.vrm')))
    assert new['sha']==meta['sha256']==h
    for kind in ['motion','roll']:
        assert digest(next(target.glob('*-'+kind+'.json')))==meta[kind]
    assert old['frames']==new['frames']==817 and old['checked']==new['checked']
    a,b=lookup(old['contacts']),lookup(new['contacts'])
    assert len(a)==old['hits'] and len(b)==new['hits']
    assert not (b.keys()-a.keys()),n
    removed=sorted(a.keys()-b.keys())
    longer=[(x,y,a[x,y],p) for (x,y),p in b.items() if a[x,y]<p]
    assert not longer,(n,longer)
    w=dict(id=n,sha=h,prior=old['sha'],folder=('../Stability/'+units[n]['folder'] if n[0].isalpha() else 'Models/'+n),vrm=next(target.glob('*.vrm')).name,
        checked=new['checked'],before=len(a),after=len(b),beforeSamples=sum(a.values()),afterSamples=sum(b.values()),
        transientBefore=old['transient'],transientAfter=new['transient'],removed=removed,shorter=sum(b[k]<a[k] for k in b),paths=0)
    if not n[0].isalpha():
        r=read(target/'audit.json')
        assert r['sha']==h and r['previous']==old['sha'] and r['normalAndClosedExact'] and r['rollUnchanged']
        assert not (r['new'] or r['longer']) and r['minY']>=0
        assert r['paths']==read(folder/'Paths'/(n+'.json'))
        w.update(paths=len(r['paths']),affectedBefore=r['before'][1],affectedAfter=r['after'][1])
        if n in ('181','381'):
            # A joint must still bridge axle and hub via shaft and pin, even when their outer surfaces clear.
            for x,y in [('V2_R axle','Rail R wheel shaft'),('Rail R wheel shaft','Pin R wheel hub'),('Pin R wheel hub','V2_R hub')]:
                assert lookup(r['residual'])[tuple(sorted((x,y)))]==2*(16*32+1)
            w['bridgeSamples']=1026
    else:assert a==b and h==old['sha']
    print(n,len(a),len(b),sum(a.values())-sum(b.values()),'samples',w['shorter'],'shorter',flush=True)
    return w
if __name__=='__main__':
    rows=[verify(n)for n in IDS]
    totals={k:sum(r.get(k,0)for r in rows)for k in ('checked','before','after','beforeSamples','afterSamples','transientBefore','transientAfter','paths','shorter','affectedBefore','affectedAfter')}
    print(totals)
    save(folder/'verified.json',dict(models=rows,totals=totals))
