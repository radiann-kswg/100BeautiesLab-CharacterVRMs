from pathlib import Path
import csv,sys,json,math,statistics as st
from collections import defaultdict
HERE=Path(__file__).resolve().parent
RUN=HERE.parents[4]/'.cache/contact5'
def read(f):
    with f.open(encoding='utf-8-sig') as fp:
        return [{k:(v if k in ('id','mode','sha','part','contact') else float(v)) for k,v in r.items()} for r in csv.DictReader(fp) if r.get('miss') and all(v is not None for v in r.values())]
def rows(test):
    for p in [RUN/test/'scan.csv',HERE/test/'scan.csv',RUN/test/'trials.csv',HERE/test/'trials.csv']:
        if p.exists():return read(p)
    raise ValueError(test)
def metrics(group):
    def mm(k):return [1000*r.get(k,0) for r in group]
    def lat(k):return max(mm(k))
    def avg(k):return st.mean(mm(k))
    x=[1000*r['x']*r['direction'] for r in group]
    plane=[math.hypot(r['miss'],r['z'])*1000 for r in group]
    return {k:round(v,4) for k,v in dict(N=len(x),minX=min(x),reach=sum(i>=500 for i in x),maxZ=lat('maxZ'),avgZ=avg('maxZ'),peakOver=max(0,lat('peakX')-1040),over=sum(i>1040 for i in mm('peakX')),reverse=avg('reverse'),low=sum(i<=30 for i in mm('tailSpeed')),both=sum(i<=30 and xi>=500 for i,xi in zip(mm('tailSpeed'),x)),tail=avg('tailTravel'),tailMax=lat('tailTravel'),miss=st.mean(plane),worst=max(plane),mm5=avg('from5'),max5=lat('from5'),floor=max(r.get('floor',0) for r in group),avgFloor=st.mean(r.get('floor',0) for r in group),stop8=sum(i<=30 for i in mm('finalPeak'))).items()}
def aggregate(rs,split=False,paired=False):
    by=defaultdict(list)
    for r in rs:
        ident=r['id'].split('_')
        k=[ident[0],int(ident[2]) if len(ident)>2 else 0]
        if split:k.append(ident[1])
        if not paired:k+= [int(r['direction']),int(r['profile'])]
        by[tuple(k)].append(r)
    return {'/'.join(map(str,k)):metrics(by[k]) for k in sorted(by)}
def show(rs,split=False,paired=False):
    keys='N minX reach maxZ avgZ peakOver reverse low tail miss worst floor max5 stop8'.split()
    print(*keys)
    for k,d in aggregate(rs,split,paired).items():
        print(k,*[round(d[v]) if v not in ('tail','floor','max5') else round(d[v],2) for v in keys])
if __name__=='__main__':show(rows(sys.argv[1]),'split' in sys.argv,'paired' in sys.argv)
