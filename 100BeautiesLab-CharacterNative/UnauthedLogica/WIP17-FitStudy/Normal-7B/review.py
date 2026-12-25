"""Regress exactly the interference pairs that were reported. All units: compare residuals separately."""
import json, hashlib
from pathlib import Path
folder=Path(__file__).resolve().parent
qa=folder/'Validation'
def read(p):return json.loads((qa/p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows={}
def targets(n,k):
    if n=='189':return k.startswith(('189 Bit gate ','189 Gate edge ','189 Bit track '))
    if n=='225':return any(s in k for s in ('rail top','helmet','FIFO feed'))
    if n=='124':return 'V2_door' in k or 'helmet' in k
    if n=='82':return 'Right carry tube' in k
    return False
for n in '82 89 93 124 189 225 280'.split():
    tag='7274IS'+n
    def snapshot(path,root):
        data=read(path+'/'+n+'-contacts.json')
        vrm=root/'Models'/tag/(tag+'-WIP.vrm')
        assert data['sha256']==sha(vrm)
        hit=data['intervals']
        return dict(sha256=data['sha256'],F1=data['F1'],F88=data['F88'],pairs=data['pairs'],
                    pair_samples=sum(round(4*(b-a))+1 for ranges in hit.values() for a,b in ranges),
                    focus_pairs=sum(targets(n,k)for k in hit) if n in ['82','124','189','225'] else None,
                    all_blend=read(path.lower()+'.json')[n]['all_bones'])
    before=snapshot('Before',folder.parent/'Normal-7')
    after=snapshot('After',folder)
    assert after['sha256']==read('sweep.json')['units'][n]['sha256'] and read('sweep.json')['units'][n]['passes']
    assert after['F88']==0 and after['F1']<before['F1'] and after['pairs']<before['pairs']
    assert after['pair_samples']<before['pair_samples'] and after['all_blend']['1']<before['all_blend']['1']
    assert after['all_blend']['88']==before['all_blend']['88']
    assert not read('after.json')[n]['inverted']
    if n in ['189','225','124']:assert before['focus_pairs']>0 and after['focus_pairs']==0
    if n=='82':assert after['focus_pairs']==0
    rows[n]=dict(before=before,after=after)
    print(n,*[(before[k],after[k])for k in ['F1','focus_pairs','pairs','pair_samples']])
for phase in ('before','after'):
    print(phase,[sum(r[phase][k]for r in rows.values()) for k in ('F1','pairs','pair_samples')])
(qa/'review.json').write_text(json.dumps(rows,indent=2)+'\n')
