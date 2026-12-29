"""Check the exported 284 helmet assembly against all separately moving 284 parts.
Run with external Python as: python -B crown_test.py <path to Blender executable>.
Unity and the glTF animation both use linear translation and quaternion slerp.
"""
import sys,json,tempfile,hashlib,subprocess
from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent

def prepare(blender):
    from sweep import R,P,pivot,faces,order,U,base,part_joints
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)/'motion.npz'
        np.savez(tmp,names=np.array(order)[U],rot=R[:,U],pos=P[:,U],piv=pivot[U],
                 sha=hashlib.sha256((home/(base+"WIP.vrm")).read_bytes()).hexdigest(),group=np.asarray(part_joints)[U],
                 **{str(i):faces[order[u]] for i,u in enumerate(U)})
        subprocess.run([blender,'-b','--factory-startup','--disable-autoexec','--offline-mode',
            '-t','2','--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(tmp)],check=True)

def inspect(tmp):
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix
    import re
    data=np.load(tmp)
    names=data['names'].tolist()
    head=np.array([bool(re.match(r'284 (Neck|Shell |True neck|Ear |Lid |Helm |Cheek|Sight |Lower mask|Chin|Crest|Nasal|Brow|Eye lens|Jaw|Gorget|Fin |Outer crown|Lower crown|Crown |Collar rim)',k)) for k in names])
    group=data['group']
    u,v=np.triu_indices(len(names),1)
    ok=(head[u]|head[v]) & (group[u]!=group[v])
    u,v=u[ok],v[ok]
    R=data['rot'];P=data['pos'];center=data['piv']
    pts=[data[str(i)].reshape(-1,3)-c for i,c in enumerate(center)]
    tri=[np.arange(len(x)).reshape(-1,3).tolist() for x in pts]
    lo=np.array([x.min(axis=0) for x in pts]);hi=np.array([x.max(axis=0) for x in pts])
    C=(lo+hi)*.5;H=(hi-lo)*.5
    toc={};cache={};checks=0;steps=8
    for k in range(301):
        rot=R[k].copy()
        m=min(300,k+1)
        ids=np.flatnonzero(abs(R[k]-R[m]).max(axis=(1,2))>1e-9)
        qs=[(j,Matrix(R[k,j]).to_quaternion(),Matrix(R[m,j]).to_quaternion()) for j in ids]
        for t in range(steps if k<m else 1):
            time=k+t/steps
            if t:
                for j,a,b in qs:rot[j]=np.array(a.slerp(b,t/steps).to_matrix())
            p=P[k]*(1-t/steps)+P[m]*(t/steps)
            c=np.einsum('nij,nj->ni',rot,C)+p
            h=np.einsum('nij,nj->ni',np.abs(rot),H)
            meet=np.flatnonzero((h[u]+h[v]-abs(c[u]-c[v])).min(axis=1)>=-0.001)
            bins={}
            for pair in meet:
                i,j=u[pair],v[pair]
                checks+=1
                key=(pair,(rot[i].T@rot[j]).round(7).tobytes(),(rot[i].T@(p[j]-p[i])).round(5).tobytes())
                if key not in cache:
                    for q in (i,j):
                        if q not in bins:
                            xyz=pts[q]@rot[q].T+p[q]
                            bins[q]=BVHTree.FromPolygons(xyz,tri[q],all_triangles=True)
                    cache[key]=bool(bins[i].overlap(bins[j]))
                if cache[key]:
                    name=names[i]+' / '+names[j]
                    toc.setdefault(name,[time,time,0])
                    toc[name][1]=time;toc[name][2]+=1
    report=dict(sha=str(data['sha']),selection=[k for k,yes in zip(names,head) if yes],
                pairs=len(u),samples=300*steps+1,substeps=steps,broadHits=checks,bvhChecks=len(cache),
                note='Zero-based sample spans and hit counts. Surface tests exclude shared rigid joints. No containment or stress test.',
                hits=toc)
    (home/'head.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['pairs'],report['samples'],report['bvhChecks'],len(toc),str(toc)[:400])

if __name__=='__main__':
    if '--' in sys.argv:inspect(sys.argv[-1])
    else:prepare(sys.argv[1])
