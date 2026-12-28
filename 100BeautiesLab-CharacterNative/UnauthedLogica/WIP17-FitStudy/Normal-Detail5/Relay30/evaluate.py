"""Validate the final file against the exact subassemblies used for both endpoint solves."""
from relay import *
from compare import sha
out={}
old=V.Rig(V.path('30',B/'Models'))
r=V.Rig(V.path('30',D/'Models'))
test=V.Rig(V.path('30',Path('.cache/relay30/bearing/Models')))
key=r.sha
assert len(r.parts)==len(old.parts)==len(test.parts)
for i,p in enumerate(r.parts):
    for o in [old.parts[i],test.parts[i]]:
        assert o['name']==p['name'] and p['mat']==o['mat']
        assert all(np.array_equal(p[h],o[h]) for h in ('v','n','f'))
# The two landing plates differ from the specimen; no loaded component differs.
for k in [119,121,175,177,214,216]:
    n=r.parts[k]['bone']
    assert n==test.parts[k]['bone']
    while n is not None and n>=0:
        assert r.nodes[n]==test.nodes[n]
        for h in ('rotation','translation','scale'):
            if (n,h) in r.raw:assert np.array_equal(test.raw[n,h],r.raw[n,h])
        n=r.parent.get(n) if isinstance(r.parent,dict) else r.parent[n]
for suffix in ('','-far'):
    def collect(folder,digest):
        rows=read(folder/('stress'+suffix+'.json'))['results']
        assert len(rows)==72 and all(q['sha']==digest for q in rows)
        return dict(peak={name:[max(q['peak_MPa'] for q in rows if q['part']==name and q['mesh']==level)
                                for level in ('coarse','fine','refined')] for name in sorted({q['part'] for q in rows})},
                    load=max(abs(x) for q in rows for x in q['land_forces_N']), pressure=max(q['patch_mean_max_MPa'] for q in rows))
    digest=read(D/('stress'+suffix+'.json'))['results'][0]['sha']
    assert digest in (test.sha,r.sha)
    prior=collect(B,old.sha);now=collect(D,digest)
    change={k:maxs[2]/prior['peak'][k][2]-1 for k,maxs in now['peak'].items()}
    convergence={k:abs(maxs[2]/maxs[1]-1) for k,maxs in now['peak'].items()}
    out['far' if suffix else 'near']=dict(prior=prior,now=now,change=change,convergence=convergence)
    print(suffix,prior['load'],now['load'],prior['pressure'],now['pressure'],max(change.values()),max(convergence.values()))
for name in ['angles','support-gpu','After/30','Blender/7274IS30','gaps']:
    assert read(D/(name+'.json'))['sha']==key,name
assert sha(D/'Blender/7274IS30-Relay30.blend')==read(D/'Blender/7274IS30.json')['blend']
assert read(D/'engagement.json')['Relay30']['sha']==key
assert read(D/'comparison.json')['Relay30']['sha']==key
out.update(sha=key,specimen=test.sha,base=old.sha,matchedGeometry=len(r.parts),matchedLoadTracks=[119,121,175,177,214,216])
save(D/'evaluation.json',out)
