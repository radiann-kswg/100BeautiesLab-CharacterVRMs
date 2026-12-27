"""Audit the changed assemblies against the full model, including the return stroke."""
from measure import *
def counter(r):
    return {(i,j):sum(1+round((y-x)*r['sub']) for x,y in spans) for i,j,spans in r['hits']}
def audit(n,sub=4,end=88):
    output=WORK/('Dense' if sub>4 else 'Check')
    only=read(WORK/'Changes'/(n+'.json'))['strokes']
    for key,folder in [('before',MODELS),('after',WORK/'Models')]:
        loc=output/key
        f=loc/(n+'.json')
        if key=='before' and f.exists():
            raw=read(f)
            if raw.get('groups')==list(only) and raw['sha']==digest(path(n,folder)) and raw['sub']==sub and raw['steps']==(end-1)*sub+1:continue
        survey(n,folder,loc,sub,only,end)
        raw=read(f)
        raw['groups']=list(only)
        dump(f,raw)
    a,b=[read(output/k/(n+'.json')) for k in ('before','after')]
    before,after=map(counter,[a,b])
    summary=dict(id=n,old=len(before),new=len(after),resolved=len(before.keys()-after.keys()),introduced=len(after.keys()-before.keys()),
                 oldHits=sum(before.values()),newHits=sum(after.values()),worse=[])
    for (i,j),v in after.items():
        if v>before.get((i,j),0):
            summary['worse'].append([i,j,b['bones'][i],b['bones'][j],before.get((i,j),0),v])
    dump(output/(n+'.json'),summary)
    print(n,str(summary)[:450],flush=True)
if __name__=='__main__':
    dense='--dense' in sys.argv
    for n in [s for s in sys.argv[1:] if s.isdigit()] or IDS:audit(n,*((32,205) if dense else (4,88)))