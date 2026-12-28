"""Read back all inputs by SHA. Avoid mixing Claude's 1097-sample scope with whole-body counts."""
import json,hashlib,os
from pathlib import Path
D=Path(__file__).resolve().parent
fixed=Path(os.environ['FIXEDRELIEF'])
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inputs(d):
 j=read(d/'After/30.json')
 assert j['sha']==sha(d/'Models/7274IS30/7274IS30-WIP.vrm') and j['steps']==817 and j['sub']==4
 n=j['names'];assert len(set(n))==len(n)
 return j['sha'],{' / '.join(sorted((n[i],n[k]))):set(t for a,b in w for t in range(round(4*a),round(4*b)+1)) for i,k,w in j['hits']}
def diff(p,q):
 return {k:[len(p.get(k,set())),len(q.get(k,set())),len(q.get(k,set())-p.get(k,set()))] for k in sorted(p.keys()|q.keys()) if p.get(k)!=q.get(k)}
def study():
 summary={};base=inputs(D.parent/'Bridge30')[1]
 for name,d in [('SeatStrong',D.parent/'SeatStrong'),('Bridge30',D.parent/'Bridge30'),('Bearing',Path('.cache/relay30/bearing')),('Stop',Path('.cache/relay30/stop')),('Relay30',D),('Slot',Path('.cache/relay30/slot'))]:
    key,p=inputs(d);ch=diff(base,p)
    summary[name]=dict(sha=key,total=len(p),transit=sum(t.isdisjoint((4,352,472,820)) for t in p.values()),detections=sum(map(len,p.values())),changesVsBridge=ch)
    print(name,len(p),len(ch),[k for k,v in ch.items() if v[2]][:14])
 j=read(fixed/'Trials/30-contacts.json')
 stress=read(fixed/'30-stress.json')
 assert j['sha']==stress['trial'] and j['prior']==summary['SeatStrong']['sha']
 summary['FixedRelief']=dict(sha=j['sha'],prior=j['prior'],local=j['local'],whole=j['whole'],source='Trials/30-contacts.json',stressFileSha=sha(fixed/'30-stress.json'))
 return summary
if __name__=='__main__':
 out=study()
 (D/'comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
