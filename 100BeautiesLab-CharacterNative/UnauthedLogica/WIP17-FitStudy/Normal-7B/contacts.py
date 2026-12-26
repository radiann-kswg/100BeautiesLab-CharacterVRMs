"""Use the actual VRM read.py output. Check dissimilar bindings, triangle pairs, no AABB-only reports."""
import numpy as np,sys,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
path,out,*ids=sys.argv[sys.argv.index('--')+1:]
Path(out).mkdir(parents=True,exist_ok=True)
for n in ids:
 d=dict(np.load(Path(path)/(n+'.npz')))
 names=[str(k) for k in d['names']]
 j=d['part'][d['F'][:,0]]
 F=[(d['F'][j==i]-d['start'][i]).tolist() for i in range(len(names))]
 V=[d['V'][l:h] for l,h in zip(d['start'],d['start'][1:])]
 bounds=np.array([np.array(np.meshgrid(*zip(x.min(0),x.max(0)))).reshape(3,-1).T for x in V])
 probes=np.array([i for i,k in enumerate(names) if (k.startswith(n+' ') and 'face ID' not in k) or k.startswith('Rail display rod')])
 cnt={};hits={}; intervals={}; ref={}
 for t in range(349):
    frame=t/4+1
    M=d['T'][t,d['bind']]
    P=bounds@M[:,:3,:3].transpose(0,2,1)+M[:,None,:3,3]
    lo=P.min(1);hi=P.max(1);bvh={}
    def tree(i):
        if i not in bvh:
            v=V[i]@M[i,:3,:3].T+M[i,:3,3]
            bvh[i]=BVHTree.FromPolygons(v.tolist(),F[i],all_triangles=True)
        return bvh[i]
    allpairs=frame in (1,43,88)
    select=np.arange(len(names)) if allpairs else probes
    visited=set(); total=0; count=0
    for i in select:
        mask=(d['bind']!=d['bind'][i])&(lo<=hi[i]).all(1)&(hi>=lo[i]).all(1)
        for h in np.flatnonzero(mask):
            pair=tuple(sorted([i,h]))
            if pair in visited:continue
            visited.add(pair)
            if not tree(i).overlap(tree(h)):continue
            total+=1
            if i not in probes and h not in probes:continue
            a,b=(i,h) if i in probes else (h,i)
            k=names[a]+' / '+names[b]
            count+=1
            spans=intervals.setdefault(k,[])
            if not spans or spans[-1][1]!=frame-.25:spans.append([frame,frame])
            else:spans[-1][1]=frame
    if allpairs:ref[int(frame)]=total
    cnt[frame]=count
 data=dict(sha256=str(d['sha']),all_bones=ref,F1=cnt[1],F88=cnt[88],frames=[1,88],step=.25,pairs=len(intervals),intervals=intervals)
 print(n,ref,cnt[1],cnt[88],len(intervals),flush=True)
 Path(out,n+'-contacts.json').write_text(json.dumps(data,indent=2)+'\n')
