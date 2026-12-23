"""Blender BVH on exported VRM triangles, frame-by-frame. Deduplicate by two distinct bones."""
from pathlib import Path
import sys,json,collections
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture,np,BVHTree
def inspect(folder,rig=None):
    rig=rig or Capture(folder)
    names=list(rig.bind)
    edge=lambda s:s.startswith(('Rguard','Calf','Carrier','Fastener10','Rshoe'))
    p1,p2=np.triu_indices(len(names),1)
    valid=np.array([(edge(names[i]) or edge(names[j])) and rig.bind[names[i]]!=rig.bind[names[j]] for i,j in zip(p1,p2)])
    p1,p2=p1[valid],p2[valid]
    worst=1e5
    hits=collections.defaultdict(list);overview=collections.defaultdict(set)
    for frame in range(1,89):
        mat=rig.mats(frame-1)
        g=[(rig.V[k]@mat[rig.bind[k]][:3,:3].T+mat[rig.bind[k]][:3,3])*1000 for k in names]
        lo=np.array([p.min(0) for p in g]);hi=np.array([p.max(0) for p in g])
        worst=min(worst,lo[:,1].min())
        sel=(np.minimum(hi[p1],hi[p2])-np.maximum(lo[p1],lo[p2])).min(1)>.01
        bv={}
        def get(i):
            if i not in bv:bv[i]=BVHTree.FromPolygons(g[i].tolist(),rig.F[names[i]],all_triangles=True)
            return bv[i]
        for i,j in zip(p1[sel],p2[sel]):
            a,b=names[i],names[j]
            if not get(i).overlap(get(j)):continue
            pair=' / '.join(sorted((a,b)))
            hits[pair].append(frame)
            group='rail' if any(n.startswith('Carrier') for n in [a,b]) else 'leaves' if edge(a) and edge(b) else 'leg'
            overview[group].add((frame,*sorted([rig.bind[a],rig.bind[b]])))
    report=dict(model=folder.name,source=rig.source,min_height_mm=float(worst),counts={k:len(overview[k]) for k in ('leaves','leg','rail')},contacts=hits)
    print(folder.name,report['counts'],round(worst,3),[k for k in hits if hits[k][-1]==88][:8],flush=True)
    return report
if __name__=='__main__':
    dest,root,*ids=sys.argv[sys.argv.index('--')+1:]
    Path(dest).mkdir(exist_ok=True)
    for n in ids:
        data=inspect(Path(root)/('7274IS'+n))
        (Path(dest)/(n+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')

