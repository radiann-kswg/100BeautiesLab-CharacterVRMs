# group bodies into large units: anchor = largest body per humanoid region; members are fused (rigid) or synced (slide with anchor's timing)
import sys,numpy as np,trimesh,collections,pickle,json
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro,Slerp
u=sys.argv[1];TH=float(sys.argv[2]) if len(sys.argv)>2 else 120.0;SLACK=float(sys.argv[3]) if len(sys.argv)>3 else 30.0;VERB=len(sys.argv)>4;XLOCK=sys.argv[5].split(',') if len(sys.argv)>5 else []
R=Rig(f'bl/grp/rig{u}.pkl');FR=list(range(1,89));SF=[1]+list(range(4,88,3))+[88]
def merged(b):
    V=[];T=[];k=0
    for n,v,t in R.bm[b]: V.append(v);T.append(t+k);k+=len(v)
    return trimesh.Trimesh(np.vstack(V),np.vstack(T),process=False)
M={b:merged(b) for b in R.objs};X0={f:R.xf(f) for f in FR};X={f:dict(X0[f]) for f in FR}
P=R.pose(1);hipsX={f:None for f in FR}
def pts(b,T): return (T@np.c_[M[b].vertices,np.ones(len(M[b].vertices))].T).T[:,:3]
P1=np.vstack([pts(b,X0[1][b]) for b in R.objs]);C=(P1.min(0)+P1.max(0))/2;RM=np.linalg.norm(P1-C,axis=1).max()
diag={b:np.linalg.norm(np.ptp(pts(b,X0[88][b]),axis=0)) for b in R.objs};cen={b:M[b].centroid for b in R.objs}
nm=lambda b:R.bm[b][0][0]
def region(b):
    n=b
    while n is not None:
        l=n.lower()
        for k,v in (('head','head'),('neck','head'),('leftshoulder','armL'),('leftupperarm','armL'),('leftlowerarm','armL'),('lefthand','armL'),('rightshoulder','armR'),('rightupperarm','armR'),('rightlowerarm','armR'),('righthand','armR'),('leftupperleg','legL'),('leftlowerleg','legL'),('leftfoot','legL'),('lefttoes','legL'),('rightupperleg','legR'),('rightlowerleg','legR'),('rightfoot','legR'),('righttoes','legR'),('upperchest','chest'),('chest','chest'),('spine','chest'),('hips','hips')):
            if l==k: return v
        n=R.bones[n]['parent']
    return 'root'
reg={b:region(b) for b in R.objs}
def wpos(b,f,Xs): return (Xs[f][b]@np.r_[cen[b],1])[:3]
def rotang(b): return np.degrees(Ro.from_matrix(X0[88][b][:3,:3]@X0[1][b][:3,:3].T).magnitude())
# units
anchor={};subs=collections.defaultdict(list)
for b in sorted(R.objs,key=lambda b:-diag[b]):
    d=wpos(b,88,X0)-wpos(b,1,X0);done=False
    for a in subs[reg[b]]:
        da=wpos(a,88,X0)-wpos(a,1,X0);rr=np.degrees(Ro.from_matrix((X0[88][a][:3,:3]@X0[1][a][:3,:3].T).T@(X0[88][b][:3,:3]@X0[1][b][:3,:3].T)).magnitude())
        if np.linalg.norm(d-da)<=TH and rr<5: anchor[b]=a;done=True;break
    if not done: anchor[b]=b;subs[reg[b]].append(b)
# hips-relative progress of anchor
hip='hips' if 'hips' in R.bones else R.order[0]
def hipT(f): 
    P=R.pose(f);return R.S@R.A@P[hip]@R.resti[hip]@R.Ai@R.Si
HT={f:hipT(f) for f in FR}
def progress(a):
    p=np.array([(np.linalg.inv(HT[f])@X0[f][a]@np.r_[cen[a],1])[:3] for f in FR]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if s[-1]<0.5:
        p=np.array([wpos(a,f,X0) for f in FR]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return s/s[-1] if s[-1]>0.5 else np.linspace(0,1,len(FR))
cm={}
for f in SF:
    cm[f]=trimesh.collision.CollisionManager()
    for b in R.objs: cm[f].add_object(b,M[b],transform=X[f][b])
def cost(s,Tf,ign,frames=None):
    c=0;c1=0
    for f in (frames or SF):
        hit,data=cm[f].in_collision_single(M[s],transform=Tf[f],return_data=True);d=collections.defaultdict(float)
        for k in data:
            o=[n for n in k.names if n in M];o=o[0] if o else None
            if o is None or o==s or o in ign: continue
            d[o]=max(d[o],k.depth)
        for o,v in d.items():
            if v>=1: c+=v;c1+=(f==1)
    return c,c1
HUM={'hips','spine','chest','upperchest','neck','head'};LOCK={b for b in R.objs if b.lower() in HUM or b.startswith('Carrier') or 'shoulder' in b.lower() or 'arm' in b.lower() and not b.startswith('Arm181') or 'leg' in b.lower() or 'foot' in b.lower() or 'hand' in b.lower()}
LOCK|={b for b in R.objs if any(x in nm(b) for x in XLOCK)}
ADJ=5.0;bb={b:(pts(b,X0[88][b]).min(0),pts(b,X0[88][b]).max(0)) for b in R.objs};adjs=collections.defaultdict(set);objs=list(R.objs)
for i,a in enumerate(objs):
    ma=trimesh.collision.CollisionManager();ma.add_object('a',M[a],transform=X0[88][a])
    for b in objs[i+1:]:
        if (np.maximum(bb[a][0],bb[b][0])-np.minimum(bb[a][1],bb[b][1])).max()>ADJ: continue
        if ma.min_distance_single(M[b],transform=X0[88][b])<=ADJ: adjs[a].add(b);adjs[b].add(a)
def touches(s,a):   # s touches the anchor or a part already in the anchor's group
    return a in adjs[s] or any(mode.get(x) in('fuse','sync','ride') and anchor[x]==a for x in adjs[s])
mode={}
def fuseT(s,a): return {f:X0[f][a]@np.linalg.inv(X0[88][a])@X0[88][s] for f in FR}
def syncT(s,a):
    pr=progress(a);A1=np.linalg.inv(X0[1][a])@X0[1][s];A88=np.linalg.inv(X0[88][a])@X0[88][s]
    sl=Slerp([0,1],Ro.from_matrix([A1[:3,:3],A88[:3,:3]]));Tf={}
    for i,f in enumerate(FR):
        Rl=np.eye(4);Rl[:3,:3]=sl(pr[i]).as_matrix();Rl[:3,3]=A1[:3,3]*(1-pr[i])+A88[:3,3]*pr[i];Tf[f]=X0[f][a]@Rl
    return Tf
def rideT(s,a,w):
    pr=np.clip((np.array(FR)-w[0])/(w[1]-w[0]),0,1);pr=pr*pr*(3-2*pr)*0+pr
    A1=np.linalg.inv(X0[1][a])@X0[1][s];A88=np.linalg.inv(X0[88][a])@X0[88][s];sl=Slerp([0,1],Ro.from_matrix([A1[:3,:3],A88[:3,:3]]));Tf={}
    for i,f in enumerate(FR):
        Rl=np.eye(4);Rl[:3,:3]=sl(pr[i]).as_matrix();Rl[:3,3]=A1[:3,3]*(1-pr[i])+A88[:3,3]*pr[i];Tf[f]=X0[f][a]@Rl
    return Tf
def twin(s):
    c=wpos(s,88,X0)*np.array([-1,1,1])
    for b in R.objs:
        if b!=s and abs(diag[b]-diag[s])<1 and np.linalg.norm(wpos(b,88,X0)-c)<3 and abs(c[0])>3: return b
    return None
win={};WINS=[(t0,t0+L) for L in (8,16) for t0 in range(2,88-L,8)];tried={}
def zok(s,Tf): return min(pts(s,Tf[f])[:,2].min() for f in FR)>=-0.5
def decide(s,slack,force=None):
    base=cost(s,{f:X[f][s] for f in SF},set());r0=np.linalg.norm(pts(s,X0[1][s])-C,axis=1).max();lim=max(base[0]*1.1,base[0]+slack)
    cands=[a for a in [anchor[s]]+[a for a in subs[reg[s]] if a!=anchor[s] and diag[a]>diag[s]] if touches(s,a)]
    if not force:
        if tried.get(s)==tuple(cands): return None,base
        tried[s]=tuple(cands)
    if force:
        m,a,w=force;ta=twin(a);a=ta if (ta is not None and mode.get(ta)=='anchor') else a
        if mode.get(a)!='anchor' or not touches(s,a): return None,base
        if m=='keep' or a==s or a not in M: return None,base
        Tf=fuseT(s,a) if m=='fuse' else syncT(s,a) if m=='sync' else rideT(s,a,w)
        mates={x for x in R.objs if anchor[x]==a or x==a} if m=='fuse' else set()
        c,c1=cost(s,Tf,mates)
        if zok(s,Tf) and c<=lim and (m!='fuse' or c1==0): return (m,a,Tf,c,w),base
        return None,base
    for a in cands:
        Tf=fuseT(s,a);r=np.linalg.norm(pts(s,Tf[1])-C,axis=1).max();mates={x for x in R.objs if anchor[x]==a or x==a}
        c,c1=cost(s,Tf,mates)
        if r<=max(RM,r0)+0.1 and zok(s,Tf) and c1==0 and c<=base[0]+2: return ('fuse',a,Tf,c,None),base
    best=None
    for a in cands:
        Tf=syncT(s,a);c,c1=cost(s,Tf,set())
        if zok(s,Tf) and (best is None or c<best[3]): best=('sync',a,Tf,c,None)
    if best is not None and best[3]<=lim: return best,base
    for a in cands[:1]:
        sc=[]
        for w in WINS:
            Tf=rideT(s,a,w)
            if not zok(s,Tf): continue
            sc.append((cost(s,Tf,set(),SF[::3])[0],w))
        for c0,w in sorted(sc)[:2]:
            Tf=rideT(s,a,w);c,c1=cost(s,Tf,set())
            if c<=lim: return ('ride',a,Tf,c,w),base
    return None,base
for s in R.objs:
    if anchor[s]==s: mode[s]='anchor'
todo=[s for s in sorted(R.objs,key=lambda b:-diag[b]) if anchor[s]!=s]
for rnd in range(3):
    left=[]
    for s in todo:
        if s in LOCK: mode[s]='keep';continue
        t=twin(s);pick=None
        if t is not None and mode.get(t) in('fuse','sync','ride'): pick,base=decide(s,SLACK*2,(mode[t],anchor[t],win.get(t)))
        if pick is None: pick,base=decide(s,SLACK)
        if pick is None: mode[s]='keep';left.append(s)
        else:
            mode[s],anchor[s],Tf,c,w=pick
            if w: win[s]=w
            for f in FR: X[f][s]=Tf[f]
            for f in SF: cm[f].set_transform(s,Tf[f])
        if VERB: print(f"   r{rnd} {nm(s)[:20]:20s} {diag[s]:4.0f}mm base {base[0]:4.0f} -> {mode[s]} {nm(anchor[s])[:18] if mode[s]!='keep' else ''} {round(pick[3]) if pick else ''} {win.get(s,'')}")
    if len(left)==len(todo): break
    todo=left
def clash(Xs):
    out=collections.defaultdict(dict)
    for f in SF:
        m=trimesh.collision.CollisionManager()
        for b in R.objs: m.add_object(b,M[b],transform=Xs[f][b])
        hit,data=m.in_collision_internal(return_data=True)
        for k in data:
            p=tuple(sorted(k.names))
            if k.depth>=1: out[p][f]=max(out[p].get(f,0),k.depth)
    return len(out),sum(len(v) for v in out.values()),sum(sum(v.values()) for v in out.values()),sum(1 in v for v in out.values()),sum(88 in v for v in out.values())
def relpath(Xs):
    t=0
    for s in R.objs:
        a=anchor[s]
        if a==s: continue
        p=np.array([(np.linalg.inv(Xs[f][a])@Xs[f][s]@np.r_[cen[s],1])[:3] for f in FR]);t+=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
    return t
def classes(Xs):
    reps=[]
    for b in R.objs:
        for r in reps:
            if all(np.abs(np.linalg.inv(Xs[f][r])@Xs[f][b]-np.linalg.inv(Xs[1][r])@Xs[1][b]).max()<0.02 for f in (12,24,30,36,44,52,58,62,70,76,82,88)): break
        else: reps.append(b)
    return len(reps)
zmin=min(pts(b,X[f][b])[:,2].min() for f in FR for b in R.objs)
cnt=collections.Counter(mode.values());small=[b for b in R.objs if diag[b]<60]
res=dict(unit=u,bodies=len(R.objs),small=len(small),units=cnt['anchor'],fuse=cnt['fuse'],sync=cnt['sync'],ride=cnt['ride'],keep=cnt['keep'],classes_before=classes(X0),classes_after=classes(X),relpath_before=round(relpath(X0)),relpath_after=round(relpath(X)),clash_before=clash(X0),clash_after=clash(X),zmin=round(float(zmin),2),
  small_alone_before=sum(1 for b in small if True),small_keep=sum(1 for b in small if mode[b] in('keep','anchor')))
print(json.dumps(res))
if VERB:
    for a in sorted([b for b in R.objs if mode[b]=='anchor'],key=lambda b:(reg[b],-diag[b])):
        l=[x for x in R.objs if anchor[x]==a and x!=a]
        print(f" [{reg[a]:5s}] {nm(a)[:22]:22s} {diag[a]:4.0f}mm | "+', '.join(f"{nm(x)[:14]}:{mode[x]}" for x in l)[:200])
pickle.dump(dict(anchor=anchor,mode=mode,reg=reg,X=X,diag=diag,res=res,win=win),open(f'bl/grp/group{u}.pkl','wb'))
json.dump({s:dict(name=nm(s),size_mm=round(diag[s]),region=reg[s],mode=mode[s],anchor=(None if mode[s] in('anchor','keep') else anchor[s]),anchor_name=(None if mode[s] in('anchor','keep') else nm(anchor[s])),window=win.get(s)) for s in R.objs},open(f'bl/grp/plan{u}.json','w'),ensure_ascii=False,indent=1)
