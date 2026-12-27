"""Aggregate at matched support samples, direction and solver rate. No best-of-rate selection."""
from pathlib import Path
import sys,csv,json,gzip,hashlib,shutil,statistics as st
here=Path(__file__).resolve().parent;D=here/'Physics'
tmp=Path('.cache/control5')
ids=['11','273','30','27','280']
keep={'11':[13,0],'273':[5,1],'30':[4,4],'27':[8,6],'280':[6,3]}
def load(p):return json.loads(p.read_bytes())
def save(p,obj):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def files(test):
    src=tmp/test
    return src if src.exists() and (src/'trials.csv').exists() else D/test
def parse(test):
    p=files(test)
    rows=[]
    with (p/'trials.csv').open() as f:
        for r in csv.DictReader(f):
            if r.get('miss') is None:continue
            rows.append({k: v if k in ('id','sha','mode') else float(v) for k,v in r.items()})
    return rows
def group(rows):
    def vals(k):return [r[k]*1000 for r in rows]
    def avg(k):return round(st.mean(vals(k)),2)
    def peak(k):return round(max(vals(k)),2)
    x=[r['x']*1000*r['direction'] for r in rows]
    return dict(runs=len(rows),min=round(min(x),2),forward=round(min(a for a,r in zip(x,rows) if r['direction']==1),2),
                back=round(min(a for a,r in zip(x,rows) if r['direction']==-1),2),distance=sum(t>=500 for t in x),
                steady=sum(x<=30 for x in vals('tailSpeed')),together=sum(t>=500 and v<=30 for t,v in zip(x,vals('tailSpeed'))),
                lateral=avg('maxZ'),lateralMax=peak('maxZ'),tail=avg('tailTravel'),tailMax=peak('tailTravel'),tailSpeedMax=peak('tailSpeed'),
                end=avg('endSpeed'),miss=avg('miss'),missMax=peak('miss'),reverse=avg('reverse'),reverseMax=peak('reverse'),
                strokeMax=peak('stroke'),forceMax=round(max(r['force'] for r in rows),3),drag=avg('terminalBack'))
def report():
    tests={k:parse(k) for k in ('Pilot','Main','Retest','Release','Early') if (files(k)/'trials.csv').exists()}
    count={k:len(v) for k,v in tests.items()}
    print(count)
    if len(tests)<3:return
    rr=[r for r in tests['Retest'] if r['direction'] and r['mode'] not in ('ice','free')]
    result={'count':count,'profiles':keep,'mu':{}}
    for mu in (.5,.45,.55):
        demo=result['mu'][str(mu)]={}
        for n in ids+['all']:
            values={}
            for key in ('old','chosen'):
                use=[r for r in rr if round(r['friction'],2)==mu and (n=='all' or r['id'].split('_')[0]==n) and r['profile']==(0 if key=='old' else keep[r['id'].split('_')[0]][r['direction']<0])]
                if len(use)!=(60 if n=='all' else 12):continue
                assert len(set((x['id'],x['direction'],x['hz']) for x in use))==len(use)
                values[key]=group(use)
            if len(values)==2:
                demo[n]=values
                if mu==.5 or n=='all':print(mu,n,[(a['distance'],a['steady'],a['lateralMax'],a['tailMax'],a['miss'],a['reverse']) for a in values.values()])
    if 'all' not in result['mu']['0.55']:return
    for name in ('ice','free'):
        c=[r for r in tests['Retest'] if r['mode']==name]
        assert len(c)==30
        result[name]=max(1000*max(r['maxZ'],r['peakX']) for r in c)
    for case in tests:
        src=files(case)
        if src==D/case:continue
        assert 'StageDrive complete' in (src/'test.log').read_text(encoding='utf8',errors='ignore')
        dest=D/case; dest.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/'trials.csv',dest/'trials.csv')
        packed=gzip.compress((src/'traces.csv').read_bytes(),compresslevel=5,mtime=0)
        (dest/'traces.csv.gz').write_bytes(packed)
        assert (src/'hulls.json').read_bytes()==(tmp/'Pilot/hulls.json').read_bytes()
    if (tmp/'Pilot/hulls.json').exists():shutil.copyfile(tmp/'Pilot/hulls.json',D/'hulls.json')
    save(D/'metrics.json',result)
if __name__=='__main__':report()