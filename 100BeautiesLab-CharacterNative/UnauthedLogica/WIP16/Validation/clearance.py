"""Sample the exported CoreBay, checking rigid geometry in mm. Run after readback.py."""
from pathlib import Path
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import fcl
W=Path(__file__).resolve().parents[1]
def compare(a,b):
    if a.shape==b.shape:
        d=float(np.linalg.norm(a-b,axis=1).max())
        if d<.001:return d
    return float(max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max()))
def check(args):
    folder,n=args
    d=np.load(folder/(n+'.npz'));report=json.loads((folder/(n+'.json')).read_text())
    names=d['names'].tolist();bones=d['labels'].tolist();bb=d['bind'];T=d['motion'].astype(float)
    tag='7274IS'+n+'-Armored'
    meta=json.loads((W/'series16/Armored'/tag/'core.json').read_text(encoding='utf8'))
    V=[d['v'+str(i)] for i in range(len(bb))];F=[d['f'+str(i)] for i in range(len(bb))]
    def pose(i,f):
        m=T[f,bb[i]]
        return V[i]@m[:3,:3].T+m[:3,3]
    e=0;groups={}
    for i,k in enumerate(names):
        kind='core' if k.startswith('Core_') else 'kit' if k in meta['gear'] else 'shell'
        if kind=='core':e=max(e,compare(pose(i,0),d['ref'+str(i)]))
        groups.setdefault((bones[bb[i]],kind),[]).append(i)
    report['core_delta_mm']=e
    assert e<.01 and report['blend_error']<.00001 and report['min_det']>.99995 and report['orthogonality']<.00002
    assert report['return_mm']<.01 and report['return_rotation']<.00002 and abs(report['stroke_mm']-490)<.01
    assert max(abs(y-198) for y in report['doors_mm'])<.01
    # One BVH per common rigid transform and functional group.
    objs={};A={};L={};H={};points={}
    for g,ix in groups.items():
        pts=np.vstack([V[i] for i in ix]);points[g]=pts
        faces=np.vstack([F[i]+off for i,off in zip(ix,np.cumsum([0]+[len(V[i]) for i in ix[:-1]]))])
        mesh=fcl.BVHModel();mesh.beginModel(len(faces),len(pts));mesh.addSubModel(np.ascontiguousarray(pts,dtype='d'),np.ascontiguousarray(faces,dtype='i'));mesh.endModel()
        objs[g]=fcl.CollisionObject(mesh)
        m=T[:,bb[ix[0]]];rot=Rotation.from_matrix(m[:,:3,:3]).as_matrix()
        A[g]=[fcl.Transform(r,t) for r,t in zip(rot,m[:,:3,3].copy())]
        half=np.ptp(pts,axis=0)/2
        mid=rot@(pts.min(0)+half)+m[:,:3,3]
        L[g]=mid-abs(rot)@half;H[g]=mid+abs(rot)@half
    def role(g):
        bone,kind=g
        if kind=='core':return 'core'
        if bone.startswith('Bay'):return 'door'
        if bone=='CoreTray' or bone.startswith('Guide'):return 'tray'
        if any(p in bone for p in ('Hand','Arm','Shoulder')):return 'armL' if bone.startswith('left') else 'armR'
        if any(p in bone for p in ('Foot','Leg','Fore','Third')):return 'leg'
        return 'body'
    def scope(a,b):
        ra,rb=role(a),role(b);rr={ra,rb}
        if 'core' in rr:return 'core_tray' if 'tray' in rr else 'core_exterior'
        if ra==rb and ra not in ('door','tray'):return None
        if 'door' in rr:return 'doors'
        if 'tray' in rr:return 'slides'
        if a[1]=='kit' or b[1]=='kit':
            if 'leg' in rr and 'body' in rr:return None
            if 'body' in rr:return 'arm_mount'
            return 'gear'
    hits=[];count=0;total=0
    for j,a in enumerate(groups):
        for b in list(groups)[:j]:
            kind=scope(a,b)
            if not kind:continue
            total+=1
            candidates=np.flatnonzero(((L[a]<=H[b]+.0001)&(L[b]<=H[a]+.0001)).all(axis=1))
            if not len(candidates):continue
            # Duplicated holds and reverse keys share the same matrix pair.
            memo=set()
            for i in candidates:
                k=(T[i,bb[groups[a][0]]].tobytes(),T[i,bb[groups[b][0]]].tobytes())
                if k in memo:continue
                memo.add(k)
                objs[a].setTransform(A[a][i]);objs[b].setTransform(A[b][i]);count+=1
                if fcl.collide(objs[a],objs[b],fcl.CollisionRequest(),fcl.CollisionResult()):
                    hits.append(dict(group=kind,first_frame=1+int(i)/4,a=a,b=b))
                    break
    report.update(samples=817,group_pairs=total,bvh_tests=count,intersections=hits)
    # Track min and max Y. Constant rotations need only one vertex pass.
    floors=[];peaks=[]
    for g,ix in groups.items():
        m=T[:,bb[ix[0]]];axes=m[:,2,:3]
        unique,reverse=np.unique(axes,axis=0,return_inverse=True)
        vals=np.array([[p.min(),p.max()] for y in unique for p in [points[g]@y]])
        floors.append(vals[reverse.ravel(),0]+m[:,2,3]);peaks.append(vals[reverse.ravel(),1]+m[:,2,3])
    lo=np.min(floors,axis=0);hi=np.max(peaks,axis=0)
    report.update(floor_min=float(lo.min()),floor_max=float(lo.max()),top_min=float(hi.min()),top_max=float(hi.max()),
                  limiting_group=list(groups)[int(np.argmin(np.asarray(floors)[:,348]))])
    (folder/('clearance-'+n+'.json')).write_text(json.dumps(report,indent=2))
    print(n,round(e,6),round(lo.min(),4),round(hi.max(),4),count,len(hits),[x['group'] for x in hits[:5]],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(check,[(Path(sys.argv[1]),n) for n in sys.argv[2:]]))
