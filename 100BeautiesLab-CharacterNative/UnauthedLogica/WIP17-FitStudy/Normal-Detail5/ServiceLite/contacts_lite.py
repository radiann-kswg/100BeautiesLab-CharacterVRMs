"""FCL contact comparisons. Reuse the SHA-bound baseline for invariant pairs."""
from lite import *
from fitlib import Parts
import raw_pairs,measure,fitlib
import fcl
from collections import defaultdict
def group(raw):
    def family(k):
        if k.startswith('Edge'):return k.split()[0][-4:]
        if k.startswith(('Rail door rod ','Shoe hinge arm ')) and (not k.startswith('Shoe hinge arm ') or k[-3:] in ['383','473']):
            return k.split()[-2]+k[-3:]
        return k
    groups=defaultdict(set)
    for key,frames in raw.items():
        i,j=map(family,key.split(' / '))
        if i!=j:groups[' / '.join(sorted([i,j]))].update(frames)
    return groups

def full(data,m):
    assert data['sha']==m.sha and data['steps']==817 and data['sub']==4
    assert data['names']==[p['name'] for p in m.parts]
    return {(i,j):{idx/4 for l,h in spans for idx in range(round(l*4),round(h*4)+1)}
            for i,j,spans in data['hits']}

def delta(a,b,names=None):
    def key(k):
        return k if names is None else ' / '.join(names[i] for i in k)
    changes={}
    for k in sorted(a.keys()|b.keys()):
        v=set(a.get(k,[]));w=set(b.get(k,[]))
        if v!=w:changes[key(k)]=dict(before=len(v),after=len(w),extra=sorted(w-v),removed=len(v-w))
    return dict(before=len(a),after=len(b),new_pairs=len(b.keys()-a.keys()),
                increased=sum(v['after']>v['before'] for v in changes.values()),
                extra_samples=sum(len(v['extra']) for v in changes.values()),changes=changes)

def partial(m,changed,base):
    # Every cross-bone pair touching an edited mesh is retested at all 817 times.
    parts=Parts(m)
    mask=np.array([k in changed for k in parts.names])
    pairs=np.stack(np.nonzero(np.triu((parts.bones[:,None]!=parts.bones[None,:])&
                                 (mask[:,None]|mask[None,:]),1)),1)
    hits=defaultdict(set,{k:v for k,v in base.items() if not mask[k[0]] and not mask[k[1]]})
    for batch in np.array_split(np.arange(1,205.01,.25),12):
        mats,ix,lo,hi=parts.pose(batch)
        i,j=pairs.T
        ok=((lo[:,i]<=hi[:,j]+.002)&(lo[:,j]<=hi[:,i]+.002)).all(2)
        for t,frame in enumerate(batch):
            objs={}
            for l,r in pairs[ok[t]]:
                for h in (l,r):
                    if h not in objs:objs[h]=parts.at(h,mats[t,ix[h]])
                if fcl.collide(objs[l],objs[r],parts.req,fcl.CollisionResult()):hits[int(l),int(r)].add(float(frame))
    return hits

def compare(n,root,complete):
    config=read(root/f'{n}-fit.json')
    a=Rig(drive(n));b=Rig(target(n,root))
    assert (a.sha,b.sha)==(config['source'],config['sha'])
    changed=set(config['changes'])
    assert a.d['nodes']==b.d['nodes'] and a.d['animations']==b.d['animations']
    assert a.b==b.b[:len(a.b)]
    assert {x['name'] for x,y in zip(a.parts,b.parts) if any(not np.array_equal(x[k],y[k]) for k in ('v','n','f'))}==changed
    raw=read(FIT/'Receivers'/f'{n}-raw.json')
    assert a.sha==raw['prior']
    prev=read(FIT/'Before'/f'{n}.json')
    old=full(prev,a)
    after=raw_pairs.capture(n,root/'Models')
    g=group(raw['before'])
    assert g=={k:set(v) for k,v in read(FIT/'Receivers'/f'{n}-prior-times.json').items()}
    result=dict(unit=n,source=a.sha,sha=b.sha,local_samples=len(T),whole_samples=817,
                local=delta(g,group(after)),raw=delta(raw['before'],after))
    if complete:
        measure.survey(n,root/'Models',root/'After',4,end=205)
        new=full(read(root/'After'/f'{n}.json'),b)
        log(root/'Receivers'/f'{n}-raw.json',dict(sha=b.sha,times=after))
    else:new=partial(b,changed,old)
    result['whole']=delta(old,new,prev['names'])
    result['pass']=all(result[t]['extra_samples']==0 for t in ['local','raw','whole']) and all(
                 result[t]['after']<result[t]['before'] for t in ['local','whole'])
    log(root/f'{n}-contacts.json',result)
    for t in ('local','raw','whole'):
        z=result[t]
        print(n,t,z['before'],z['after'],'extra',z['extra_samples'],
              [(k,len(v['extra'])) for k,v in z['changes'].items() if v['extra']][:5],flush=True)
    return result
def preliminary(n):
    names=read(WORK/f'screen-{n}.json')['candidates'] if n!='30' else list(origins(n))
    if not names:return
    root=WORK/'first'
    write(n,names,root)
    r=compare(n,root,False)
    log(OUT/'Trials'/f'{n}-first.json',dict(tried=names,**r))
if __name__=='__main__':
    for n in sys.argv[1:] or UNITS:preliminary(n)
