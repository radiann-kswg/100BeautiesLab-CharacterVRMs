"""Compare eight-second trials on actual VRM inputs and the alternate input. Distances in millimetres."""
from pathlib import Path
import math, json, statistics as st, csv
from collections import defaultdict
root=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_bytes())
def csvdata(path):
    with path.open(encoding='utf-8-sig',newline='') as fp:yield from csv.DictReader(fp)
def compare(folder_name='Final'):
    folder=root/folder_name
    extra=[260,280,340,380,460,520] if folder_name in ('Brake20','Paired') else []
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
        r={x:float(a[x])*1000 for x in ['x','z','maxZ','reverse','drawdown','wander','tailTravel','tailSpeed','targetError','stroke','single']}
        assert abs(r['targetError']-math.hypot(r['x']-1040*d,r['z']))<.0002
        assert math.dist(paths[k][-1],[r['x'],r['z']])<.0002
        r.update(sha=sha,group=lookup[sha],hz=hz,sign=d,law=law,id=a['id'],advance=r['x']*d,
                 drift5=max(math.dist(paths[k][99],p)for p in paths[k][99:]),force=float(a['force']))
        runs[k]=r
    assert len(runs)==len(paths)==168+len(extra)*12
    history={key(a):a for a in csvdata(root/'Verify/trials.csv') if a['mode'].endswith('prior')}
    checked=0
    for h in hulls:
        for d in ([-1,1] if h['id']=='06' else [-1]):
            for hz in sorted({x[1] for x in runs}):
                v=runs[h['sha'],hz,d,'prior']
                j=runs[h['sha'],hz,d,'revised']
                if h['id']=='06' and d==-1 and folder_name!='Paired':
                    assert all(v[field]==j[field] for field in ('x','z','reverse','single','maxZ','targetError'))
                if hz not in [220,320,440,600]+extra:
                    a=history[h.get('reference',h['sha']),hz,d,'prior']
                    for field in ('x','z','maxZ','tailTravel','single'):
                        assert float(a[field])*1000==v[field],(h['id'],d,hz,field)
                    checked+=1
    assert checked==60
    if folder_name=='Paired':
        selected={}
        for tag in ['Brake20','Recoil']:
            for a in csvdata(root/tag/'trials.csv'):
                mode='buzz_revised' if tag=='Brake20' else ('shove_lower' if int(a['direction'])>0 else 'shove_firm')
                if a['mode']==mode:
                    selected[a['sha'],int(a['hz']),int(a['direction'])]=a
        assert len(selected)==120
        for k,a in selected.items():
            for field in ('x','z','maxZ','tailTravel','single','drawdown','reverse'):
                assert float(a[field])*1000==runs[(*k,'revised')][field],(k,field)
        for a in csvdata(root/'Brake20/trials.csv'):
            if a['mode'].endswith('_prior'):
                for field in ('x','z','maxZ','tailTravel','single','drawdown','reverse'):
                    assert float(a[field])*1000==runs[key(a)][field],(key(a),field)
    records=[]
    for span,rates in [('all',[180,200,220,240,300,320,360,400,420,440,480,500,540,600]+extra),('additional',[220,320,440,600]),('ten',[180,200,240,300,360,400,420,480,500,540])]+([('new6',extra)] if extra else []):
        for n,d in [('06',None),('06',1),('06',-1),('189',-1)]:
            for law in ['prior','revised']:
                v=[x for x in runs.values()if x['law']==law and x['id']==n and x['hz']in rates and (x['sign']==d if d is not None else x['sign']!=0)]
                a=dict(id=n,span=span,sign=d,law=law,count=len(v),slow=sum(x['tailSpeed']<=30 for x in v),minAdvance=min(x['advance'] for x in v))
                for col in ['maxZ','single','reverse','drawdown','wander','tailTravel','tailSpeed','targetError','drift5','stroke','force']:
                    vals=[x[col]for x in v];a[col]=st.mean(vals);a[col+'Worst']=max(vals)
                records.append(a)
                if d!=1:
                    print(span,n,d,law,a['slow'],*[round(a[x],1)for x in ('minAdvance','maxZ','maxZWorst','reverse','drawdownWorst','singleWorst','tailTravel','targetError','targetErrorWorst','drift5')])
    (folder/'paired.json').write_text(json.dumps(dict(results=records,runs=list(runs.values())),indent=1)+'\n',encoding='utf8')
    return list(runs.values()),list(paths[k] for k in runs)
if __name__=='__main__':
    import sys
    compare(sys.argv[1] if len(sys.argv)>1 else 'Final')
