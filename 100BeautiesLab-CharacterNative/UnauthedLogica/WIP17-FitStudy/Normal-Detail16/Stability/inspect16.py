"""Reconcile the full scan with the subframe audits. All counts distinguish samples from pairs."""
import os, sys
from pathlib import Path
root=Path(__file__).resolve().parent
parent=Path(os.environ.get('NORMAL16',root.parent))/'Mechanics'
sys.path.insert(0,str(parent))
from rigid import IDS,Model,read,save,digest
def intervals(d,key,step):
    def sequence(r):
        t={i for l,h,c in r for i in range(round(l*step),round(h*step)+1)}
        assert len(t)==sum(c for l,h,c in r)
        return t
    return {tuple(sorted((x,y))):sequence(r) for x,y,r in d[key]}
def assess(a,b):
    assert all(k in a and len(v)<=len(a[k]) for k,v in b.items())
    return dict(before=len(a),after=len(b),samplesBefore=sum(map(len,a.values())),samplesAfter=sum(map(len,b.values())),
        addedTimes=sum(len(t-a[k])for k,t in b.items()),cleared=sorted(a.keys()-b.keys()))
def inspect(n):
    file=n+'.json'
    a=read(parent/'Survey'/file)
    b=read(root/'Survey'/file)
    c=read(root/'Models'/n/'audit.json')
    m=Model(n,root/'Models')
    assert c['sha']==b['sha']==digest(m.path)
    assert c['previous']==a['sha']==digest(next((parent/'Models'/n).glob('*.vrm')))
    assert c['step']==1/32 and not c['new'] and not c['longer'] and c['minY']>=0
    assert c['normalAndClosedExact'] and c['rollUnchanged']
    assert a['frames']==b['frames']==817 and a['checked']==b['checked']
    assert read(root/'Paths'/file)==c['paths']
    motion={m.nodes[m.j[m.geom[k][0]]]['name'] for k in c['keys']}
    guard=read(root/'rigidPairs.json').get(n,{}).get('parentChanges',[])
    assert not motion.intersection(k for pair in guard for k in pair)
    coarse=assess(intervals(a,'contacts',4),intervals(b,'contacts',4))
    fine=assess(intervals(c,'original',32),intervals(c,'residual',32))
    coarse.update(transientBefore=a['transient'],transientAfter=b['transient'],always=b['always'],tested=b['checked'])
    assert [fine['before'],fine['samplesBefore']]==c['before']
    assert [fine['after'],fine['samplesAfter']]==c['after']
    return dict(id=n,sha=c['sha'],joints=sorted(motion),windows=len(c['paths']),meshCount=len(c['keys']),floor=c['minY'],
        referenceLinks=len(guard),peak=c['maxOffset'],coarse=coarse,fine=fine)
if __name__=='__main__':
    rows=[inspect(n) for n in IDS]
    for label in ['coarse','fine']:
        print(label,{k:sum(r[label][k]for r in rows)for k in rows[0][label]if k!='cleared'})
    print('joints',sum(len(r['joints'])for r in rows))
    save(root/'clearance.json',rows)
