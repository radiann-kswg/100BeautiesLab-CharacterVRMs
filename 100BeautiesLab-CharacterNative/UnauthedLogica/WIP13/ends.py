"""Check the closed VRM directly at frames 1 and 205, without path filters."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from proof10 import *
def crosscheck(folder):
    nodes,bind,V,F,M=read_rig(folder)
    d,f=decode(folder/(folder.name+"-WIP.vrm"))
    assert all("scale" not in n for n in d["nodes"])
    assert all(ch["target"]["path"] in ("rotation","translation") for ch in d["animations"][0]["channels"])
    result={}
    for frame in (0,204):
        mats=M(frame)
        pts={k:(v@mat[:3,:3].T+mat[:3,3])*1000 for k,v in V.items() for mat in (mats[bind[k]].astype('float64'),)}
        trees={}
        def get(n):
            if n not in trees:trees[n]=BVHTree.FromPolygons(pts[n].tolist(),F[n],all_triangles=True)
            return trees[n]
        ids=list(V);a,b=np.triu_indices(len(ids),1)
        p=np.array([g.min(0) for g in pts.values()]);q=np.array([g.max(0) for g in pts.values()])
        m=np.all((p[a]+.01<q[b])&(p[b]+.01<q[a]),axis=1)
        bad=[]
        for x,y in zip(a[m],b[m]):
            k,n=ids[x],ids[y]
            if bind[k]!=bind[n] and get(k).overlap(get(n)):bad.append([k,n])
        result[str(frame+1)]=bad
    print(folder.name,len(result['1']),len(result['205']),result['1'][:3],flush=True)
    (folder/'closed-check.json').write_text(json.dumps(result,indent=2)+'\n')
for folder in map(Path,sys.argv[sys.argv.index('--')+1:]):crosscheck(folder)
#for folder in sorted(Path(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else "series10").glob("7274IS*")):crosscheck(folder)
