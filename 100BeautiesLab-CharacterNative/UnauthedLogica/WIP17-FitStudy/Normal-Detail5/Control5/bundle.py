from summarize import *
from collections import defaultdict
def bundle():
    m=load(D/'metrics.json')
    play=load(here/'Unity/play.json')
    assert play['playMode'] and len(play['results'])==5
    samples=defaultdict(dict)
    for t in parse('Retest'):
        if t['direction']==0 or t['mode'] in ('free','ice') or t['friction']!=.5:continue
        tag=t['id']; key=(tag.split('_')[0],int(t['direction']),int(t['profile']))
        samples[key].setdefault('rows',[]).append(t)
    output={}
    for uid in ids:
        dense=load(here/'Dense'/(uid+'.json'))
        qa=load(here/'Verified'/(uid+'.json'))
        chosen=load(here/'Changes'/(uid+'.json'))
        screen=load(here/'Masks'/(uid+'.json'))
        model=next(x for x in play['results'] if x['model']=='7274IS'+uid)
        file=here/'Models'/model['model']/(model['model']+'-WIP.vrm')
        sha=hashlib.sha256(file.read_bytes()).hexdigest()
        assert model['sha']==sha==qa['sha']==chosen['trial']==screen['sha'] and model['ok']
        assert model['checks']==205 and model['rockChecks']==49
        assert not dense['broken'] and not dense['increase']
        for key,ref in [('before',chosen['source']),('after',sha)]:
            raw=load(here/'Dense'/key/(uid+'.json'))
            assert raw['steps']==6529 and raw['sub']==32 and raw['sha']==ref and raw['cpuFallbackFrames']==0
        pics=sorted(p.name for p in (here/'Unity').glob(model['model']+'-*.png'))
        assert len(pics)>=10
        views=load(D/'Projection'/(uid+'.json'))
        floor=[];series={}
        for tag,s in views.items():
            for data in s['samples']:
                if data['case']!='Retest':continue
                sign=data['sign'];profile=data['profile']
                if profile==keep[uid][sign<0]:floor.append(data['floorMm'])
                if profile not in (0,keep[uid][sign<0]):continue
                key=tag[-1]+'_'+str(sign)
                series.setdefault(key,{})[profile]=data
        assert len(floor)==4
        result={k:dict(value) for k,value in m['mu']['0.5'][uid].items()}
        for sign in [1,-1]:
            for profile in set((0,keep[uid][sign<0])):
                r=samples[uid,sign,profile]['rows']
                assert len(r)==6
        raster={key:dict(total=sum(a+b for _,_,a,b in screen[key]),largest=max(a+b for _,_,a,b in screen[key])) for key in ['88','1']}
        output[uid]=dict(sha=sha[:12],motion=chosen['strokes'],profiles=keep[uid],stats=result,trajectory=series,shots=pics,
            collision=dense,drift=qa['maxDrift'][0],prevDrift=qa['originalMax'][0],play=model,raster=raster,gap=min(floor))
        print(uid,sha[:12],model['gpuMinMm'],min(floor),raster,round(qa['maxDrift'][0],5))
    assert len(list((here/'Unity').glob('*.png')))==play['screens']
    root=dict(units=output,friction=m['mu'],device=play['device'],unity=play['unity'])
    (here/'comparison.js').write_text('const samples='+json.dumps(root,separators=(',',':'))+';\n',encoding='utf8')
    print('total',sum(m['count'].values()),play['screens'])
    print('metrics',m['mu']['0.5']['all'])
if __name__=='__main__':bundle()