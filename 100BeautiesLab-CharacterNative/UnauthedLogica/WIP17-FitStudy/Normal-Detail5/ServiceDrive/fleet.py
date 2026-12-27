"""All cross-bone surface pairs, separate fixed poses from transport-only hits."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'EdgeDrive'
sys.path.insert(0,str(HERE.parent/'Mechanics'))
from measure import survey,read,dump,digest,path
def source(n):
    return (OLD/'Relief273' if n=='273' else OLD)/'Models'
def run(n,group='Before'):
    src=source(n) if group=='Before' else HERE/'Models'
    folder=HERE/group
    report=folder/(n+'.json')
    if not report.exists() or read(report)['sha']!=digest(path(n,src)):
        survey(n,src,folder,4,end=205)
    data=read(report)
    pairs={(i,j):s for i,j,s in data['hits']}
    motion={k:v for k,v in pairs.items() if not any(a<=f<=b for a,b in v for f in [1,88,118,205])}
    stats=dict(all=len(pairs),movingOnly=len(motion),hits=sum(round((b-a)*4)+1 for v in motion.values() for a,b in v))
    print(n,stats,flush=True)
    return stats
if __name__=='__main__':
    group=sys.argv[1]
    stats={n:run(n,group) for n in (sys.argv[2:] or ['27','273','11','30','280'])}
    dump(HERE/(group+'.json'),stats)
