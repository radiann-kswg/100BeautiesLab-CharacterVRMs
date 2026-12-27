"""Compare eight-second trials on actual VRM inputs and the alternate input. Distances in millimetres."""
from drivecheck import *
def compare():
    folder=root/'Confirm'
    hulls=read(folder/'hulls.json')['hulls']
    units={u['id']:u['sha'] for u in read(root/'verified.json')['models']}
    lookup={}
    for h in hulls:
        assert units[h['id']]==h.get('model',h['sha'])
        lookup[h['sha']]='Alt' if 'model' in h else 'Current'
    assert len(lookup)==4
    def key(a):return a['sha'],int(a['hz']),int(a['direction']),a['mode'].split('_')[1]
    runs={}; paths=defaultdict(list)
    for a in csvdata(folder/'traces.csv'):
        paths[key(a)].append([round(float(a[k])*1000,4)for k in ['x','z']])
    for a in csvdata(folder/'trials.csv'):
        k=key(a);sha,hz,d,law=k
        assert k not in runs and len(paths[k])==160
        assert float(a['friction'])==.5 and float(a['ballast'])==6 and int(a['vertices'])==120
        r={x:float(a[x])*1000 for x in ['x','z','maxZ','reverse','drawdown','wander','tailTravel','tailSpeed','targetError','stroke']}
        assert abs(r['targetError']-math.hypot(r['x']-1040*d,r['z']))<.0002
        assert math.dist(paths[k][-1],[r['x'],r['z']])<.0002
        r.update(sha=sha,group=lookup[sha],hz=hz,sign=d,law=law,id=a['id'],advance=r['x']*d,
                 drift5=max(math.dist(paths[k][99],p)for p in paths[k][99:]),force=float(a['force']))
        runs[k]=r
    assert len(runs)==len(paths)==140
    records=[]
    for span,rates in [('all',[180,240,300,360,420,480,540]),('additional',[180,540]),('five',[240,300,360,420,480])]:
        for n,d in [('06',None),('189',None),('189',-1),('189',1),('189',0)]:
            for law in ['ref','tuned']:
                v=[x for x in runs.values()if x['law']==law and x['id']==n and x['hz']in rates and (x['sign']==d if d is not None else x['sign']!=0)]
                a=dict(id=n,span=span,sign=d,law=law,count=len(v),slow=sum(x['tailSpeed']<=30 for x in v),minAdvance=min(x['advance'] for x in v))
                for col in ['maxZ','reverse','drawdown','wander','tailTravel','tailSpeed','targetError','drift5','stroke','force']:
                    vals=[x[col]for x in v];a[col]=st.mean(vals);a[col+'Worst']=max(vals)
                records.append(a)
                if span!='five' and d!=1:
                    print(span,n,d,law,a['slow'],*[round(a[x],1)for x in ('minAdvance','maxZ','maxZWorst','reverse','drawdown','wander','tailTravel','targetError','drift5')])
    (folder/'paired.json').write_text(json.dumps(dict(results=records,runs=list(runs.values())),indent=1)+'\n',encoding='utf8')
    return list(runs.values()),list(paths[k] for k in runs)
if __name__=='__main__':compare()
