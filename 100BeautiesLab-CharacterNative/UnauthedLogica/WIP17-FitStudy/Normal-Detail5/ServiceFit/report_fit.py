"""Check the recorded comparisons, including pair-by-pair time sets, and make the handoff tables."""
from pathlib import Path
import csv, json, hashlib
D=Path(__file__).resolve().parent
S=D.parent/'ServiceDrive'
def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(a,b):
    extra={k:sorted(b[k]-a.get(k,set())) for k in b if b[k]-a.get(k,set())}
    return dict(pairs=[len(a),len(b)],pairSamples=[sum(map(len,x.values())) for x in (a,b)],
                newPairs=len(b.keys()-a.keys()),increased=sum(len(v)>len(a.get(k,set())) for k,v in b.items()),
                extraSamples=sum(map(len,extra.values())),extra=extra)
def full(x):
    assert x['steps']==817 and x['sub']==4
    return {(i,j):{k/4 for f,g in t for k in range(round(f*4),round(g*4)+1)} for i,j,t in x['hits']}
def motion(x):return {k:v for k,v in x.items() if not v&{1,88,118,205}}
def ranges(x):
    t=sorted(x)
    return [len(t),t[0],t[-1]]
def inventory(n,rows):
    tag='7274IS'+n
    a,b=[sha(d/'Models'/tag/(tag+'-WIP.vrm')) for d in [S,D]]
    assert a==load(S/(n+'-support.json'))['sha']
    fit=load(D/(n+'-fit.json'))
    assert [a,b]==[fit['source'],fit['sha']]
    v,sections,views=[load(D/(n+'-'+t+'.json')) for t in ['verify','sections','views']]
    for x in [v,sections,views]:assert [a,b]==[x['prior'],x['sha']]
    assert set(v['changed'])==set(fit['changes'])
    assert not any(v['belowMinus001mm']) and v['maxFloorDeltaMm']<.001
    assert v['heightRange88'][0]==v['heightRange88'][1]
    assert max(max(v[t]['radius']) for t in ['1','205'])<=175
    assert set(v['sidecars'])=={p.name for p in (D/'Models'/tag).glob('*.json')}
    for k,h in v['sidecars'].items():assert sha(D/'Models'/tag/k)==h
    blender=load(D/'Blender'/(tag+'.json'))
    errors=load(D/'Blender'/(tag+'-bounds.json'))
    assert len(errors)==21 and max(errors.values())<.01
    assert blender['sha']==b and blender['blend']==sha(D/'Blender'/(tag+'-ServiceFit.blend'))
    assert set(blender['actions'])==set(v['clips']) and blender['objects']==v['rigid']
    x,y=[load(D/group/(n+'.json')) for group in ['Before','After']]
    assert x['names']==y['names'] and x['bones']==y['bones'] and x['pairs']==y['pairs']
    assert [x['sha'],y['sha']]==[a,b]
    old,new=map(full,(x,y))
    assert old==full(load(S/'After'/(n+'.json')))
    f=check(old,new)
    f['steps']=817
    f['movingOnly']=check(motion(old),motion(new))
    R=D/'Receivers'
    u,w=[load(R/(n+s+'-pairs.json')) for s in ['-prior','']]
    assert [u['sha'],w['sha']]==[a,b] and u['poses']==w['poses']==1097
    prior,after=[{k:set(v) for k,v in load(R/(n+s+'-times.json')).items()} for s in ['-prior','']]
    assert {k:len(t) for k,t in prior.items()}=={k:entry[1] for k,entry in load(S/'Receivers'/(n+'-summary.json')).items() if entry[1]}
    assert load(R/(n+'-summary.json'))=={k:[len(prior.get(k,[])),len(after.get(k,[])),len(after.get(k,set())-prior.get(k,set()))] for k in prior.keys()|after.keys()}
    local=check(prior,after); local['steps']=1097
    raw=load(R/(n+'-raw.json'))
    assert [raw['prior'],raw['sha']]==[a,b]
    for side,log in [('before',u),('after',w)]:
        assert {k:ranges(v) for k,v in raw[side].items()}==log['pairs']
    local['ungrouped']=check(*[{k:set(t) for k,t in raw[side].items()} for side in ['before','after']])
    intended={}
    for k,t in after.items():
        if 'Shoe hinge riser' in k:
            riser=next(i for i in k.split(' / ') if i.startswith('Shoe hinge riser'))
            arm=riser.replace('riser','arm')
            assert len(t)==1097 and y['bones'][y['names'].index(arm)]==y['bones'][y['names'].index(riser)]
            assert w['pairs'][arm+' / '+riser]==[1097,1,205]
            intended[k]=y['bones'][y['names'].index(arm)]
    local['fixed']=intended
    local['remaining']={k:ranges(t) for k,t in after.items() if k not in intended}
    for z in [local,local['ungrouped'],f,f['movingOnly']]:
        assert not z['extraSamples'] and not z['newPairs'] and not z['increased'],(n,z)
    parts=sections['parts']
    assert set(parts)==set(fit['changes'])|set(load(S/(n+'-route.json'))['channels'])
    for k,z in parts.items():
        p=z['before']; q=z['after']
        if k in fit['changes']:assert q['bodies']==1
        def fmt(d,field):return '/'.join(str(j[field]) for j in d['joints'])
        rows.append([n,k,fit['changes'].get(k,{}).get('reason','継続測定'),p['bodies'],q['bodies'],
                 p['minWall'],q['minWall'],q['rearBandMin'],z['mate'],'同骨' if z['sameBone'] else '別骨・摺動',
                 fmt(p,'width'),fmt(q,'width'),fmt(q,'area'),q.get('sliding88',{}).get('width',''),
                 p.get('originalBoreOverlapF1',''),q.get('originalBoreOverlapF1',''),q.get('axialOverlapF1','')])
    obs=[e for frame in views['views'].values() for e in frame.values()]
    assert len(obs)==12 and not any(e['filledOutline'] for e in obs)
    s={k:max(e[k] for e in obs) for k in ['filledOutline','silhouette','material','depthOver01mm']}
    def mins(part,key):
        return [min(z[state][key] for k,z in parts.items() if k.startswith(part)) for state in ['before','after']]
    return dict(source=a,sha=b,changed=len(fit['changes']),local=local,full=f,
            clips=v['clips'],rigid=v['rigid'],radiusMm=v['1']['radius'][1],floorMm=v['floorMinMm'],heightRange88=v['heightRange88'][1],
            maxSupportDeltaMm=max(v[t]['maxSupportDeltaMm'] for t in ['1','88','118','205']),perViewMax=s,
            inspectedParts=len(parts),massKg=sections['kg'],staticLoadN=sections['newtonsEach'],
            sleeveWallMm=mins('Shoe rod sleeve','minWall'),shellMinMm=mins('Armour side shell','minWall'),
            shellRearBandMm=mins('Armour side shell','rearBandMin'),blend=blender['blend'],blendMaxErrorMm=max(errors.values()),
            status='比較用・採用保留')
def main():
    rows=[]
    units={n:inventory(n,rows) for n in ['11','27','30','280']}
    for n,t in units.items():
        print(n,t['local']['pairs'],len(t['local']['fixed']),t['full']['pairs'],t['full']['movingOnly']['pairs'],t['sleeveWallMm'],t['perViewMax'])
    def total(k,field):return [sum(t[k][field][i] for t in units.values()) for i in [0,1]]
    result=dict(units=units,local=total('local','pairs'),full=total('full','pairs'),movingOnly=[sum(t['full']['movingOnly']['pairs'][i] for t in units.values()) for i in [0,1]],
        fixed=sum(len(t['local']['fixed']) for t in units.values()),remaining=sum(len(t['local']['remaining']) for t in units.values()),
        measured=len(rows),edited=sum(t['changed'] for t in units.values()))
    print({k:v for k,v in result.items() if k!='units'})
    (D/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    with (D/'sections.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow('機番,部品,加工,連結数前,連結数後,標本最小肉厚前mm,標本最小肉厚後mm,後側帯標本最小mm,相手,関係,F1断面幅前mm,F1断面幅後mm,F1断面積後mm2,F88摺動幅後mm,元の受け範囲内F1軸重なり前mm,元の受け範囲内F1軸重なり後mm,延長含むF1軸重なり後mm'.split(','))
        writer.writerows(rows)
if __name__=='__main__':main()
