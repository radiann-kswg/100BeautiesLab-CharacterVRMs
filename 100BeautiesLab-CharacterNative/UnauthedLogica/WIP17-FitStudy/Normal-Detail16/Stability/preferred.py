"""Resolve the comparison set without mixing an old motion or hull into a new prototype."""
from summary import *
import hashlib
def checksum(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def build():
    standard,drive=load('Control')
    constrained,other=load('Locked/Drive')
    probes={}
    for source in ['Playback/play.json','Locked/Playback/DetailPlaySeat.json','Locked/Playback/DetailPlayLocked.json']:
        for q in read(source)['results']:probes[q['sha']]=q
    keep=[];total=[]
    for n in standard:
        locked=n in constrained
        rev='Locked' if locked else 'Models'
        data=other if locked else drive
        hull=(constrained if locked else standard)[n]
        p=here/rev/n
        info=read(p.relative_to(here)/'model.json')
        sha=info['sha256']
        q=probes[sha]
        assert q['ok'] and q['checks']==205 and q['rollChecks']==625 and q['restoredVertexMm']==q['holdDriftMm']==0
        assert q['minDuringMm']>=-.001 and q['radiusMm']<=175
        assert sha==hull['sha']==checksum(next(p.glob('*.vrm')))
        for k in ['motion','roll']:
            assert checksum(next(p.glob('*-'+k+'.json')))==info[k]==q[k]
        scan=read(('Locked/' if locked else '')+'Survey/'+n+'.json')
        base=json.loads((here.parent/'Mechanics/Survey'/(n+'.json')).read_bytes())
        assert sha==scan['sha'] and scan['checked']==base['checked']
        pairs=lambda t:{tuple(sorted([a,b])) for a,b,_ in t['contacts']}
        assert not pairs(scan)-pairs(base)
        t=[r for r in data if r['id']==n]
        total.extend(t)
        keep.append(dict(id=n,folder=rev+'/'+n,sha=sha,checks=scan['checked'],before=base['hits'],after=scan['hits'],
            transient0=base['transient'],transient1=scan['transient'],floor=q['minDuringMm'],clipLift=q['rollMaxMm'],
            normalContourPixelsChanged=next(r['contourDelta']for r in read('Locked/review.json')if r['id']==n) if locked else q['normalContourPixelsChanged'],
            file=next(f.name for f in p.glob('*.vrm')),radius=q['radiusMm']))
    assert len(keep)==16 and all(r['normalContourPixelsChanged']==0 for r in keep)
    result=dict(models=keep,counts={k:sum(r[k]for r in keep)for k in ['checks','before','after','transient0','transient1']},comparison=groups(total))
    (here/'preferred.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['counts'])
    print([(a['reach'],a['settled'],a['maxZ']['mean'],a['tailTravel']['mean']) for a in result['comparison']['all']])
if __name__=='__main__':build()
