"""Recheck all pairs that can differ, carrying forward only bit-identical unaffected skeleton poses."""
from source import *
from inspect16 import intervals
from revise import ranges
from collections import defaultdict
def current(n):
    return folder/'Models' if (folder/'Paths'/(n+'.json')).exists() else source(n)
def recalc(n):
    baseline=scan(n)
    m=original(n)
    if current(n)==source(n):
        assert n[0].isalpha()
        return baseline
    r=Model(n,current(n))
    proof=read(current(n)/n/'audit.json')
    assert digest(r.path)==proof['sha'] and proof['previous']==digest(m.path)
    f=1+np.arange(817)/4
    mask=set(proof['keys'])
    assert r.nodes==m.nodes and r.doc['meshes']==m.doc['meshes'] and m.bin==r.bin[:len(m.bin)]
    moving={m.geom[k][0]for k in mask}
    assert mask=={k for k,(j,v,t) in r.geom.items() if j in moving}
    fixed=sorted(set(range(len(m.j)))-moving)
    active=defaultdict(set)
    for start in range(0,len(f),80):
        F=f[start:start+80]
        a,b=m.fk(F),r.fk(F)
        assert np.array_equal(a[:,fixed],b[:,fixed])
        assert np.array_equal(a[:,:,:3,:3],b[:,:,:3,:3])
        assert np.array_equal(a[(F==1)|(F==205)|((F>=88)&(F<=118))],b[(F==1)|(F==205)|((F>=88)&(F<=118))])
        for j in moving:
            active[j].update(int(t*4) for t in F[(a[:,j]!=b[:,j]).any((1,2))])
    old=intervals(baseline,'contacts',4)
    touched={p:v for p,v in old.items() if mask.intersection(p)}
    # Audit only actual changes, never classify unchanged near-tangent poses in a different mesh order.
    after=intervals(proof,'residual',32)
    initial=intervals(proof,'original',32)
    assert not (after.keys()-initial.keys())
    byPair={p:set(v) for p,v in touched.items()}
    disputed=[]
    for p in sorted(touched.keys()|initial.keys()):
        allowed=set().union(*(active[m.geom[k][0]] for k in p))
        was={x//8 for x in initial.get(p,set()) if x%8==0}
        now={x//8 for x in after.get(p,set()) if x%8==0}
        assert not ((was^now)-allowed),(n,p)
        byPair.setdefault(p,set()).difference_update(allowed)
        byPair[p].update(now&allowed)
        for i in sorted((was^touched.get(p,set()))&allowed):
            # At grazing contact an FCL triangle query can be order dependent.
            # Verify both mesh orders on both files, then keep the original full-scan order.
            values=[]
            for model in (m,r):
                q=Check(model,[i/4])
                x,y=sorted(p,key=q.idx.get)
                values.append([bool(q.query([a],only=[b])) for a,b in ((x,y),(y,x))])
            assert (i in touched.get(p,set())) in values[0]
            assert (i in byPair.get(p,set())) in values[1]
            assert any(a!=b for a,b in values)
            disputed.append([*p,i/4,values])
            if values[1][0]:byPair.setdefault(p,set()).add(i)
            else:byPair.get(p,set()).discard(i)
    changed={p:sorted(t/4 for t in ts) for p,ts in byPair.items() if ts}
    assert all(p in touched and len(v)<=len(touched[p]) for p,v in changed.items())
    contacts=[a for a in baseline['contacts'] if not mask.intersection(a[:2])]
    contacts.extend([[x,y,ranges(sorted(v),4)] for (x,y),v in sorted(changed.items())])
    d=dict(baseline,sha=proof['sha'],contacts=contacts,hits=len(contacts))
    d.update(always=sum(sum(k for _,_,k in v)==817 for _,_,v in contacts),
             transient=sum(not any(a<=t<=b for a,b,c in v for t in [1,88,118,205])for _,_,v in contacts),
             orderCheck=disputed,retested=sorted(mask),unchangedPoseSamples=len(f))
    dest=folder/'Survey';dest.mkdir(exist_ok=True)
    save(dest/(n+'.json'),d)
    return d
if __name__=='__main__':
    for n in sys.argv[1:]:
        d=recalc(n);print(n,d['hits'],d['transient'],flush=True)
