# Rebuild the left leg (hip drive + axle) as closed solids with pockets for every skin that enters it in the core pose; mirror for the right.
# usage: python pocket.py <rig_src.pkl> <design glb of the unit> <plan-motion.pkl> <out.pkl> [core frames, default 1]
import sys,numpy as np,pickle,trimesh,manifold3d as m3,collections
sys.path.insert(0,'bl');from fk import Rig
rig,glb,mo,out=sys.argv[1:5];FR=[int(x) for x in (sys.argv[5] if len(sys.argv)>5 else '1').split(',')];CL=1.2;CS=0.35
R=Rig(rig);Pm=pickle.load(open(mo,'rb'));Xn=Pm['Xn'];LEG={'L':('Guide020','Guide019','Guide018'),'R':('Guide017','Guide016','Guide015')};ALL=set(sum(LEG.values(),()))
lab=lambda b:R.bm[b][0][0].replace('V2_','').replace('LTI_','').replace('L bit lamp0','L wheel').replace('R bit lamp0','R wheel').replace('Carrier0-1 foot0','Carrier foot')
s=trimesh.load(glb)
def src(n):
    T,g=s.graph[n];m=s.geometry[g].copy();m.apply_transform(T);v=m.vertices[:,[0,2,1]]*[1000,-1000,1000];f=m.faces if m.volume>0 else m.faces[:,::-1]
    u,i=np.unique(np.round(v,4),axis=0,return_inverse=True);f=i.ravel()[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];return m3.Manifold(m3.Mesh(u.astype('f'),f.astype('uint32')))
def soup(b): return np.vstack([v[np.asarray(t)] for _,v,t in R.bm[b]])
hip,ax=src('L hip drive'),src('L axle');print('hip %.0f axle %.0f cm3'%(hip.volume()/1000,ax.volume()/1000),hip.status(),ax.status())
rs=soup('Guide019');ax=ax^m3.Manifold.cube([rs[:,:,0].max()-rs[:,:,0].min(),200,400]).translate([rs[:,:,0].min(),-100,0])          # the axle ends where the wheel hub begins
MID=float(sys.argv[6]) if len(sys.argv)>6 else -1e3
hip=hip^m3.Manifold.cube([400,400,600]).translate([MID,-200,-50]);ax=ax^m3.Manifold.cube([400,400,600]).translate([MID,-200,-50])      # the two legs share the middle of the core: each stops at the middle plane
leg=hip+ax;lo,hi=np.array(leg.bounding_box()[:3])-3,np.array(leg.bounding_box()[3:])+3;MX=np.diag([-1.,1,1])
def slabs(tri,c):
    # each skin triangle becomes a thin slab (offset c to both sides, grown by c in its plane)
    e=tri[:,1]-tri[:,0];n=np.cross(e,tri[:,2]-tri[:,0]);a=np.linalg.norm(n,axis=1);tri=tri[a>1e-3];n=n[a>1e-3]/a[a>1e-3][:,None];res=[]
    for t,k in zip(tri,n):
        g=t.mean(0);d=t-g;L=np.linalg.norm(d,axis=1)[:,None];q=g+d*(1+c/np.maximum(L,1e-6));res.append(m3.Manifold.hull_points(np.vstack([q+k*c,q-k*c])))
    return res
mir=lambda n:n.replace('A','#').replace('B','#').replace('-1','±').replace('1','±') if any(k in n for k in('frame','breast','plate')) else n
GR=collections.defaultdict(list)
S=[];by=collections.Counter()
for side in 'LR':
    A=LEG[side][0]
    for B in R.objs:
        own=B in LEG[side]
        if own: continue          # the axle stub slides into its own hub
        for f in FR+[88]:
            if own and f==88: continue
            if B in ALL and not own and True: continue
            M=np.linalg.inv(Xn[f][A])@Xn[f][B];t=soup(B);t=t@M[:3,:3].T+M[:3,3]
            if side=='R': t=t@MX
            k=np.all(t.max(1)>lo,1)&np.all(t.min(1)<hi,1);t=t[k]
            if not len(t): continue
            q=slabs(t,CS if f==88 else CL);S+=q;by[(lab(B),f)]+=len(q);GR[(mir(lab(B)),f)]+=q
print('slabs',len(S))
tool=m3.Manifold.batch_boolean(S,m3.OpType.Add)
HULL=float(sys.argv[8]) if len(sys.argv)>8 else 0      # >0: a pocket becomes one flat-faced (convex) recess when that costs less than HULL cm3 of extra metal
if HULL:
    T=[tool]
    for k,q in GR.items():
        if k[1]==88: continue
        u=m3.Manifold.batch_boolean(q,m3.OpType.Add)^leg
        for p in u.decompose():
            if p.volume()<50: continue
            h=p.hull();ex=((h^leg)-tool).volume()/1000
            if ex<HULL: T.append(h)
            print('  recess',k,'slab %.1f hull extra %.1f cm3'%(p.volume()/1000,ex),'flat' if ex<HULL else 'follows the part')
    tool=m3.Manifold.batch_boolean(T,m3.OpType.Add)
res=leg-tool;pc=res.decompose();pc.sort(key=lambda p:-p.volume());print('pieces',[round(p.volume()/1000,1) for p in pc[:10]],'of %.0f'%(leg.volume()/1000))
keep=pc[0].simplify(float(sys.argv[7]) if len(sys.argv)>7 else .15);H=keep^hip
# the wheel slides in along the axle while folding: the hip block gives way to it (the axle itself runs inside the hub)
W=[]
for f in FR:
    M=np.linalg.inv(Xn[f]['Guide020'])@Xn[f]['Guide018'];t=soup('Guide018')@M[:3,:3].T+M[:3,3];k=np.all(t.max(1)>lo,1)&np.all(t.min(1)<hi,1);W+=slabs(t[k],.6)
b=H.volume();H=sorted((H-m3.Manifold.batch_boolean(W,m3.OpType.Add)).decompose(),key=lambda p:-p.volume())[0];print('wheel recess %.1f cm3'%((b-H.volume())/1000))
A_=m3.Manifold.batch_boolean([p for p in (keep-hip).decompose() if p.volume()>500],m3.OpType.Add)
def tm(m): g=m.to_mesh();return np.array(g.vert_properties[:,:3],float),np.array(g.tri_verts,int)
D={}
for n,m,bL,bR in (('hip drive',H,'Guide020','Guide017'),('axle',A_,'Guide019','Guide016')):
    v,f=tm(m);D[bL]=(f'V2_L {n}',v,f);D[bR]=(f'V2_R {n}',v@MX,f[:,::-1]);print(n,'verts',len(v),'tris',len(f),'volume %.0f cm3'%(m.volume()/1000),'genus',m.genus(),'bounds',v.min(0).round(1),v.max(0).round(1))
pickle.dump(dict(parts=D,frames=FR,clear=CL,kept=keep.volume()/leg.volume()),open(out,'wb'))
# contact check in the core pose and the standing pose with the new solids
def cm_(X,new):
    cm=trimesh.collision.CollisionManager()
    for b in R.objs:
        if new and b in D: v,f=D[b][1:]
        else:
            t=soup(b);v,f=t.reshape(-1,3),np.arange(len(t)*3).reshape(-1,3)
        cm.add_object(b,trimesh.Trimesh(v,f,process=False),X[b])
    hit,data=cm.in_collision_internal(return_data=True);d=collections.defaultdict(float)
    for c in data:
        k=tuple(sorted(c.names))
        if k[0] in D or k[1] in D: d[k]=max(d[k],c.depth)
    return d
for f in (1,88):
    for new in (0,1):
        d=cm_(Xn[f],new);v=[x for x in d.values() if x>=.3];print('F%d %s: pairs >=0.3 mm %d, sum %.0f, max %.1f'%(f,'new' if new else 'old',len(v),sum(v),max(v,default=0)),sorted([(round(float(x),1),lab(k[0]),lab(k[1])) for k,x in d.items() if x>=.3],reverse=True)[:6] if new else '')
