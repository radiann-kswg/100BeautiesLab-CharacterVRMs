"""Compare equal-name mesh pairs and recompute pressure tables on each measured model."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def summary():
    cases=read(D/'stress.json')['results']
    assert len(cases)==216
    pairs={};out={};stats={}
    for name in ['ServiceLite','SeatBrake','Cradle30']:
        root=D.parent/name
        sha=digest(root/'Models/7274IS30/7274IS30-WIP.vrm')
        doc=read(root/'After/30.json')
        assert sha==doc['sha'] and doc['steps']==817 and doc['sub']==4
        m=doc['names']
        assert len(set(m))==len(m)
        data={' / '.join(sorted([m[a],m[b]])):{i for x,y in spans for i in range(round(x*4),round(y*4)+1)} for a,b,spans in doc['hits']}
        pairs[name]=data
        rows=[r for r in cases if r['edition']==name]
        assert len(rows)==72 and all(r['sha']==sha for r in rows)
        peaks={}
        for part in sorted({r['part'] for r in rows}):
            values=[max(r['peak_MPa'] for r in rows if r['part']==part and r['mesh']==level) for level in ['coarse','fine','refined']]
            peaks[part]=values
        stats[name]=dict(sha=sha,allPairs=len(data),midOnly=sum(t.isdisjoint([4,352,472,820]) for t in data.values()),samples=sum(map(len,data.values())),peakMPa=peaks,maxReactionN=max(abs(f) for r in rows for f in r['land_forces_N']),pressureMPa=max(r['patch_mean_max_MPa'] for r in rows))
        opposite=[q for q in read(D/'stress-far.json')['results'] if q['edition']==name]
        assert len(opposite)==72 and all(q['sha']==sha for q in opposite)
        engagement=read(D/'engagement.json')[name]
        assert engagement['sha']==sha
        stats[name]['engagement']=engagement
        for label,group in [('near',rows),('far',opposite)]:
            summaryRow=dict(peakMPa=[max(q['peak_MPa'] for q in group if q['mesh']==level) for level in ('coarse','fine','refined')],
                            maxReactionN=max(abs(f) for q in group for f in q['land_forces_N']),
                            pressureMPa=max(q['patch_mean_max_MPa'] for q in group),
                            maxDeflectionMm=max(q['deflection_mm'] for q in group))
            stats[name][label]=summaryRow
            print(name,label,summaryRow)
    out['metrics']=stats
    for name in ['ServiceLite','SeatBrake']:
        p=pairs[name];q=pairs['Cradle30']
        changes={k:dict(old=len(p.get(k,[])),new=len(q.get(k,[])),extra=len(q.get(k,set())-p.get(k,set()))) for k in sorted(set(p)|set(q)) if p.get(k)!=q.get(k)}
        out[name]=dict(removed=len(p.keys()-q.keys()),added=len(q.keys()-p.keys()),changes=changes)
        print(name,stats[name]['allPairs'],stats[name]['midOnly'],stats[name]['samples'],out[name]['removed'],out[name]['added'])
        print([(k,v['extra']) for k,v in changes.items() if v['extra']])
    print(stats['Cradle30']['samples'])
    (D/'comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':summary()
