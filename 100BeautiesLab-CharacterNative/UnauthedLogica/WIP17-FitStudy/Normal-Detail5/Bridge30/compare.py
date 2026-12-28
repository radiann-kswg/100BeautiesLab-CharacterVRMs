"""Compare identical time keys by named surface pair. Include contacts at rest."""
from pathlib import Path
import os,sys
import hashlib,json
D=Path(__file__).resolve().parent
SS=Path(os.environ.get('SEATSTRONG',D.parent/'SeatStrong'))
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def summary():
    pairs={};out={};stats={}
    for root in [SS,D.parent/'Cradle30',D]:
        name=root.name
        sha=digest(root/'Models/7274IS30/7274IS30-WIP.vrm')
        doc=read(root/'After/30.json')
        assert sha==doc['sha'] and doc['steps']==817 and doc['sub']==4
        m=doc['names']
        assert len(set(m))==len(m)
        data={' / '.join(sorted([m[a],m[b]])):{i for x,y in spans for i in range(round(x*4),round(y*4)+1)} for a,b,spans in doc['hits']}
        pairs[name]=data
        stats[name]=dict(sha=sha,allPairs=len(data),midOnly=sum(t.isdisjoint([4,352,472,820]) for t in data.values()),samples=sum(map(len,data.values())))
        print(name,stats[name])
    out['metrics']=stats
    for name in ['SeatStrong','Cradle30']:
        p=pairs[name];q=pairs['Bridge30']
        changes={k:dict(old=len(p.get(k,[])),new=len(q.get(k,[])),extra=len(q.get(k,set())-p.get(k,set()))) for k in sorted(set(p)|set(q)) if p.get(k)!=q.get(k)}
        out[name]=dict(removed=len(p.keys()-q.keys()),added=len(q.keys()-p.keys()),changes=changes)
        print(name,out[name]['removed'],out[name]['added'])
        print([(k,v['extra']) for k,v in changes.items() if v['extra']][:15])
    (D/'comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':summary()
