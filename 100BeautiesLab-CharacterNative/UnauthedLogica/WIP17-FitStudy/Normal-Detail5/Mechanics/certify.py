"""Check byte-identical mesh/skin data, deploy endpoints, sidecars and sample counts."""
from measure import *
from audit import counter
def validate(n):
    src=path(n,MODELS); dst=path(n,WORK/'Models')
    change=read(WORK/'Changes'/(n+'.json'))
    before=File(src);after=File(dst)
    assert before.bin==after.bin[:len(before.bin)]
    for key in ['meshes','materials','skins','nodes','extensions']:
        assert before.doc[key]==after.doc[key]
    for clip,other in zip(before.doc['animations'],after.doc['animations']):
        if clip['name']!='CoreDeploy':assert clip==other
    p=read(dst.with_name(f'7274IS{n}-motion.json'))
    m=Rig(dst);a=Rig(src)
    assert set(m.raw)==set(a.raw)
    assert len(p['tracks'])==len(m.raw)
    edits=[]
    for t in p['tracks']:
        rot=t['rotation'];j=m.ids[t['bone']];k=j,'rotation' if rot else 'translation'
        raw=m.raw[k];expect=raw*([1,-1,-1,1] if rot else [-1,1,1])
        x=np.reshape(t['data'],expect.shape)
        assert np.max(np.abs(x-expect))<1e-6 or (rot and np.max(np.minimum(np.linalg.norm(x-expect,axis=1),np.linalg.norm(x+expect,axis=1)))<1e-6)
        if not np.array_equal(a.raw[k],raw):
            assert not rot
            edits.append(t['bone'])
            assert np.array_equal(raw[np.r_[0,87:118,204]],a.raw[k][np.r_[0,87:118,204]])
    assert sorted(edits)==sorted(change['strokes'])
    baseline=read(WORK/'Baseline'/(n+'.json'))
    assert change['source']==baseline['sha']==a.sha and change['trial']==m.sha
    output={}
    for test,sub,end in [('Check',4,88),('Dense',32,205)]:
        data=[read(WORK/test/k/(n+'.json')) for k in ['before','after']]
        for t,sha in zip(data,(a.sha,m.sha)):
            assert t['sub']==sub and t['sha']==sha and t['steps']==(end-1)*sub+1 and set(t['groups'])==set(edits)
        l,r=map(counter,data)
        assert all(size<=l.get(key,0) for key,size in r.items())
        resolved=sorted(l.keys()-r.keys())
        output[test]=dict(before=len(l),after=len(r),beforeSamples=sum(l.values()),afterSamples=sum(r.values()),steps=data[0]['steps'],
                eliminated=[[int(i),int(j),data[0]['names'][i],data[0]['names'][j]] for i,j in resolved],
                cpuFallback=sum(d.get('cpuFallbackFrames',0) for d in data))
        if test=='Check':
            whole={(i,j):v for i,j,v in baseline['hits']}
            for i,j,v in data[0]['hits']:
                assert whole.pop((i,j))==v
            for i,j,v in data[1]['hits']:whole[i,j]=v
            transient=[(sum(round((y-x)*4)+1 for x,y in v),i,j,v) for (i,j),v in whole.items() if v[0][0]>1 and v[-1][1]<88]
            output['whole']=dict(initial=baseline['transient'],remaining=len(transient),initialSamples=baseline['detections'],remainingSamples=sum(row[0] for row in transient))
            dump(WORK/'Remaining'/(n+'.json'),dict(sha=m.sha,names=baseline['names'],bones=baseline['bones'],sub=4,steps=349,transient=sorted(transient,reverse=True)))
    res=dict(unit=n,sha=m.sha,strokes=edits,**output)
    print(n,res['whole'],res['Dense']['cpuFallback'],flush=True)
    return res
if __name__=='__main__':dump(WORK/'checked.json',[validate(n) for n in IDS])