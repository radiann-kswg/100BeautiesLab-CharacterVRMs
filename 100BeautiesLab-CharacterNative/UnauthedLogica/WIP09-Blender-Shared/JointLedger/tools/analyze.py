# joint analysis: for each part (mesh bone), classify motion relative to each touching neighbour: fixed / hinge / slide / free
import sys,numpy as np,collections,pickle,json,trimesh
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
rig=sys.argv[1];out=sys.argv[2];R=Rig(rig);F=list(range(1,89))
X={f:R.xf(f) for f in F}
def lab(b): return R.bm[b][0][0].replace('V2_','')+('+%d'%(len(R.bm[b])-1) if len(R.bm[b])>1 else '')
M={b:trimesh.Trimesh(np.vstack([v for _,v,_ in R.bm[b]]),np.vstack([t+k for (_,v,t),k in zip(R.bm[b],np.cumsum([0]+[len(v) for _,v,_ in R.bm[b]][:-1]))]),process=False) for b in R.objs}
def classify(a,b):
    rel={f:np.linalg.inv(X[f][a])@X[f][b] for f in F}
    D={f:rel[f]@np.linalg.inv(rel[1]) for f in F}   # displacement of b in a's frame (a-frame coords = world at rest scale mm)
    ang={f:np.degrees(Ro.from_matrix(D[f][:3,:3]).magnitude()) for f in F}
    tr={f:D[f][:3,3] for f in F}
    amax=max(ang.values());tmax=max(np.linalg.norm(t) for t in tr.values())
    if amax<0.3 and tmax<0.3: return dict(kind='fixed')
    if amax<0.5:
        T=np.array([tr[f] for f in F]);u,s,vt=np.linalg.svd(T,full_matrices=False);d=vt[0];res=np.linalg.norm(T-np.outer(T@d,d),axis=1).max()
        return dict(kind='slide' if res<1.0 else 'free-trans',axis=d,travel=float(np.ptp(T@d)),res=float(res),path=float(np.linalg.norm(np.diff(T,axis=0),axis=1).sum()))
    # hinge test: common axis through fixed point
    fm=max(F,key=lambda f:ang[f]);n=Ro.from_matrix(D[fm][:3,:3]).as_rotvec();n/=np.linalg.norm(n)
    Rm=D[fm][:3,:3];t=tr[fm];pitch=float(t@n)
    c=np.linalg.lstsq(np.eye(3)-Rm+np.outer(n,n),t-n*pitch,rcond=None)[0]
    res=0;par=0
    for f in F:
        res=max(res,np.linalg.norm(D[f][:3,:3]@c+tr[f]-c))
        if ang[f]>1:
            m=Ro.from_matrix(D[f][:3,:3]).as_rotvec();par=max(par,np.degrees(np.arccos(min(1,abs(m@n)/np.linalg.norm(m)))))
    kind='hinge' if (res<1.0 and par<1.0 and abs(pitch)<1.0) else 'free'
    return dict(kind=kind,axis=n,point=c,angle=float(amax),pitch=pitch,res=float(res),par=float(par),tmax=float(tmax))
def dist(a,b,f):
    ma=M[a].copy();ma.apply_transform(X[f][a]);mb=M[b].copy();mb.apply_transform(X[f][b])
    ca=trimesh.collision.CollisionManager();ca.add_object('a',ma);cb=trimesh.collision.CollisionManager();cb.add_object('b',mb)
    return 0.0 if ca.in_collision_other(cb) else ca.min_distance_other(cb)
objs=list(R.objs);res={}
near=collections.defaultdict(list)
for i,a in enumerate(objs):
    for b in objs[i+1:]:
        d88=dist(a,b,88);d1=dist(a,b,1)
        if d88<5 or d1<5:
            near[a].append((b,d88,d1));near[b].append((a,d88,d1))
for b in objs:
    # world motion
    P1=M[b].copy();P1.apply_transform(X[1][b]);P88=M[b].copy();P88.apply_transform(X[88][b])
    mv=[f for f in F[1:] if np.abs(X[f][b]-X[f-1][b]).max()>1e-3]
    rows=[]
    for a,d88,d1 in near[b]:
        c=classify(a,b);gap=max(dist(a,b,f) for f in range(1,89,3)) if c['kind']!='fixed' else 0.0
        if c['kind'] in('hinge','free') and 'point' in c:
            # distance from axis line to each part (in a's frame at frame 1 = transform a-mesh by identity relative)
            pa=M[a].vertices;pb=(np.c_[M[b].vertices,np.ones(len(M[b].vertices))]@(np.linalg.inv(X[1][a])@X[1][b]).T)[:,:3]
            n=c['axis'];p=c['point'];da=np.linalg.norm(np.cross(pa-p,n),axis=1).min();db=np.linalg.norm(np.cross(pb-p,n),axis=1).min();c['axis_to_a']=float(da);c['axis_to_b']=float(db)
        rows.append(dict(mate=a,mate_name=lab(a),d88=float(d88),d1=float(d1),maxgap=float(gap),**{k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in c.items()}))
    res[b]=dict(name=lab(b),size=float(np.linalg.norm(P88.extents)),win=(mv[0]-1,mv[-1]) if mv else None,move=(P88.centroid-P1.centroid).round(1).tolist(),rot=float(np.degrees(Ro.from_matrix(X[88][b][:3,:3]@np.linalg.inv(X[1][b][:3,:3])).magnitude())),mates=rows)
json.dump(res,open(out,'w'),ensure_ascii=False,indent=1)
rank={'fixed':0,'hinge':1,'slide':2,'free-trans':3,'free':4}
cnt=collections.Counter()
for b,r in sorted(res.items(),key=lambda kv:-kv[1]['size']):
    ms=sorted(r['mates'],key=lambda m:(rank[m['kind']],m['maxgap']))
    best=ms[0]['kind'] if ms else 'none';cnt[best]+=1
    print(f"{r['name'][:26]:26s} {r['size']:5.0f}mm win={str(r['win']):9s} move={np.linalg.norm(r['move']):5.0f} rot={r['rot']:4.0f} | "+' ; '.join(f"{m['mate_name'][:16]}:{m['kind']}"+(f"(gap{m['maxgap']:.0f}" + (f",ax{m.get('axis_to_a',0):.0f}/{m.get('axis_to_b',0):.0f}" if 'axis_to_a' in m else '')+(f",trav{m['travel']:.0f}" if 'travel' in m else '')+')' if m['kind']!='fixed' else '') for m in ms[:4]))
print(dict(cnt))
