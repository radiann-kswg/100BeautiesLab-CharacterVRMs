"""Compare eight-second trials on actual VRM inputs and the alternate input. Distances in millimetres."""
from pathlib import Path
import math, json, statistics as st, csv
from collections import defaultdict
root=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_bytes())
def csvdata(path):
    with path.open(encoding='utf-8-sig',newline='') as fp:yield from csv.DictReader(fp)
def compare(folder_name='Trials'):
    folder=root/folder_name
    hulls=read(folder/'hulls.json')['hulls']
    units={u['id']:u['sha'] for u in read(root/'verified.json')['models']}
    lookup={}
    refs={}
    for h in hulls:
        assert units[h['id']]==h.get('model',h['sha'])
        lookup[h['sha']]='Alt' if 'model' in h else 'Current'
        refs[h['sha']]=h.get('reference',h['sha'])
    assert len(lookup)==4
    def key(a):return a['sha'],int(a['hz']),int(a['direction']),a['mode'].split('_')[1]
    history={key(a):a for a in csvdata(root.parent/'Brake/Paired/trials.csv') if a['mode'].endswith('revised')}
    runs={}; paths=defaultdict(list)
    for a in csvdata(folder/'traces.csv'):
        paths[key(a)].append([round(float(a[k])*1000,4)for k in ['x','z']])
    matched=0
    for a in csvdata(folder/'trials.csv'):
        k=key(a);sha,hz,d,law=k
        mu=round(float(a['friction']),2)
        assert (mu,k) not in runs
        assert mu in (.45,.5,.55) and float(a['ballast'])==6 and int(a['vertices'])==120
        r={x:float(a[x])*1000 for x in ['x','z','maxZ','reverse','drawdown','wander','tailTravel','tailSpeed','targetError','stroke','single','drift','distanceMax']}
        assert abs(r['targetError']-math.hypot(r['x']-1040*d,r['z']))<.0002
        if mu==.5:
            assert len(paths[k])==160 and math.dist(paths[k][-1],[r['x'],r['z']])<.0002
            if law=='prior':
                old=history[refs[sha],hz,d,'revised']
                for field in ('x','z','maxZ','tailTravel','single','drawdown','reverse'):
                    assert float(old[field])*1000==r[field],(k,field)
                matched+=1
        r.update(sha=sha,group=lookup[sha],hz=hz,sign=d,law=law,id=a['id'],advance=r['x']*d,
                 friction=mu,drift5=r['drift'],force=float(a['force']),
                 **{t:float(a[t]) for t in ('first700','stop','restart','atPeak')})
        runs[mu,k]=r
    assert matched==120 and len(runs)==304 and len(paths)==240
    for mu,(sha,hz,d,law) in runs:
        assert (mu,(sha,hz,d,'prior' if law=='revised' else 'revised')) in runs
    records=[]
    for mu,n,d in [(.5,'06',None),(.5,'06',1),(.5,'06',-1),(.5,'189',-1),(.45,'189',-1),(.55,'189',-1)]:
        for law in ['prior','revised']:
            v=[x for x in runs.values() if x['law']==law and x['id']==n and x['friction']==mu and (d==None or d==x['sign'])]
            a=dict(id=n,friction=mu,sign=d,law=law,count=len(v),slow=sum(x['tailSpeed']<=30 for x in v),
                   stop=sum(x['stop']>=0 for x in v),restart=sum(x['restart']>=0 for x in v),
                   missed700=sum(x['first700']<0 for x in v),finalShort=sum(x['advance']<700 for x in v),
                   minAdvance=min(x['advance'] for x in v))
            for col in ['maxZ','single','reverse','drawdown','wander','tailTravel','tailSpeed','targetError','drift5','stroke','force']:
                vals=[x[col]for x in v];a[col]=st.mean(vals);a[col+'Worst']=max(vals)
            records.append(a)
            print(n,d,mu,law,*[round(a[x],2)for x in ('minAdvance','missed700','finalShort','maxZ','maxZWorst','single','singleWorst','reverse','tailTravel','drift5','targetError','targetErrorWorst','stop','restart','slow')])
    (folder/'paired.json').write_text(json.dumps(dict(checkedPrior=matched,results=records,runs=list(runs.values())),indent=1,allow_nan=False)+'\n',encoding='utf8')
    return [runs[.5,k]for k in paths],list(paths.values())
if __name__=='__main__': compare()
