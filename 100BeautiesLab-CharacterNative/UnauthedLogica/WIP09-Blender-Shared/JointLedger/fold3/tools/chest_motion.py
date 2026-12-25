# Chest fold (v3): the two core-frame halves no longer slide inwards; breast and back plate are split at x=CUT into a fixed inner panel and a side leaf
# that folds on a vertical hinge; the breast steps forward on its rails while its leaves fold; the upper body rides LIFT mm higher while the legs swing below.
import sys,os,json,numpy as np,pickle,trimesh,collections
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
R=Rig('bl/jnt/out/rig-fold3.pkl');mem=lambda n:n.split(' ')[0] in('Rail','Shoe','Pin','Link');F=list(range(1,89));XS={f:R.xf(f) for f in F};X1,X88=XS[1],XS[88]
def mesh(b):
    l=[(v,np.asarray(t)) for n,v,t in R.bm[b] if not mem(n)]
    return trimesh.Trimesh(np.vstack([v for v,_ in l]),np.vstack([t+k for (v,t),k in zip(l,np.cumsum([0]+[len(v) for v,_ in l][:-1]))]),process=False) if l else None
M={b:mesh(b) for b in R.objs};M={b:m for b,m in M.items() if m is not None};lab=lambda b:[n for n,_,_ in R.bm[b] if not mem(n)][0].replace('V2_','').replace('LTI_','').replace('L bit lamp0','L wheel').replace('R bit lamp0','R wheel')
PAIR={'frame':('Guide005','Guide004'),'breast':('Guide008','Guide006'),'back':('Guide009','Guide007')};CH=set(sum(PAIR.values(),()));REST=[b for b in M if b not in CH]
LOWB={'Guide%03d'%i for i in range(15,27)}|{'Guide028'}      # pelvis, legs, stay arm, dock under; everything else hangs on the waist
CUT=64.0;GAP=.6;MX=np.diag([-1.,1,1,1])
def T(v): D=np.eye(4);D[:3,3]=v;return D
def rot(p,ax,deg): D=np.eye(4);D[:3,:3]=Ro.from_rotvec(np.radians(deg)*np.array(ax,float)).as_matrix();D[:3,3]=np.array(p)-D[:3,:3]@np.array(p);return D
def ss(x): x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
pr=lambda a,b,f: float(ss((f-a)/(b-a)))
def at(m,X): n=m.copy();n.apply_transform(X);return n
st={k:at(M[L],X88[L]) for k,(L,_) in PAIR.items()}
def sec(k): m=st[k].slice_plane([CUT,0,0],[-1,0,0]);y=m.vertices[np.abs(m.vertices[:,0]-CUT)<.5][:,1];return float(y.min()),float(y.max())
yb=st['breast'].slice_plane([CUT,0,0],[-1,0,0]).bounds;TP=[0,yb[:,1].mean(),yb[1,2]]
K=dict(by=-20,bz=28,bt=-5,bh=sec('breast')[1]+1,bd=160,ky=-16,kz=0,kh=sec('back')[1]+1,kd=175)
def lift(q,f): return q['H']*pr(q['l0'],q['l0']+8,f)*(1-pr(q['l1']-8,q['l1'],f))
def bgX(q,b,f): return XS[f][b] if b in LOWB else T([0,0,lift(q,f)])@XS[f][b]
def motion(q,f):
    S0=lambda k:XS[f][PAIR[k][0]][:3,3]*[0,1,1];X={};v=1-pr(q['v0'],q['v1'],f);w=1-pr(q['b0'],q['b1'],f);k=1-pr(q['k0'],q['k1'],f);step=q['A']*pr(q['c0'],q['c0']+6,f)*(1-pr(q['c1']-6,q['c1'],f))
    X['frame']=T(S0('frame'));X['breast']=T(S0('breast')+[0,K['by']*v-step,K['bz']*v])@rot(TP,(1,0,0),K['bt']*v);X['breast strip']=X['breast']@rot([CUT,K['bh'],0],(0,0,1),K['bd']*w)
    X['back']=T(S0('back')+[0,K['ky']*k,K['kz']*k]);X['back strip']=X['back']@rot([CUT,K['kh'],0],(0,0,1),K['kd']*k);LZ=T([0,0,lift(q,f)]);return {a:LZ@x for a,x in X.items()}
if os.environ.get('PARTS'): pc={k:trimesh.Trimesh(v,f,process=False) for k,(v,f) in pickle.load(open(os.environ['PARTS'],'rb'))['parts'].items()}
else:
    pc={'frame':st['frame']}
    for k in ('breast','back'): pc[k]=st[k].slice_plane([CUT,0,0],[-1,0,0]);pc[k+' strip']=st[k].slice_plane([CUT+GAP,0,0],[1,0,0])
class Clash:
    def __init__(s):
        s.cm,s.up,s.lo=[trimesh.collision.CollisionManager() for _ in range(3)];[s.cm.add_object(k,m) for k,m in pc.items()];[(s.lo if b in LOWB else s.up).add_object(b,M[b]) for b in REST]
    def at(s,q,f,th=1.0):
        X=motion(q,f);d=collections.defaultdict(float);[s.cm.set_transform(k,X[k]) for k in pc];[(s.lo if b in LOWB else s.up).set_transform(b,bgX(q,b,f)) for b in REST]
        for r in (s.cm.in_collision_other(s.up,return_data=True)[1],s.cm.in_collision_other(s.lo,return_data=True)[1],s.cm.in_collision_internal(return_data=True)[1],s.up.in_collision_other(s.lo,return_data=True)[1]):
            for e in r: k=tuple(sorted(e.names));d[k]=max(d[k],e.depth)
        return {k:float(v) for k,v in d.items() if v>=th}
    def total(s,q,fs,det=False):
        c=0;per=collections.defaultdict(lambda:[0,0,99,0])
        for f in fs:
            for k,x in s.at(q,f).items(): c+=x+2;p=per[k];p[0]+=1;p[1]=max(p[1],round(x));p[2]=min(p[2],f);p[3]=max(p[3],f)
        return (c,sorted([(v[1],v[0],(v[2],v[3]),*[n if n in pc else lab(n) for n in k]) for k,v in per.items()],reverse=True)) if det else c
