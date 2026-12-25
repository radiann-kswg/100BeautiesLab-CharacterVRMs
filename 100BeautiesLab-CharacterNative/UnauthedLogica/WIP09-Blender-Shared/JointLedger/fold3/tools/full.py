# Whole-body motion of the 181 fold v3: fold3.py's legs and turning joints + chest fold (chest_motion.py) with a new order of the first half.
import sys,os
os.environ.setdefault('FOLD_OUT','4');os.environ.setdefault('FOLD_TURNS','bl/jnt/turns181-tuned.json');os.environ.setdefault('FOLD_LEGS','bl/jnt/leg-t.3.pkl');os.environ.setdefault('PARTS','bl/jnt/chest-parts4.pkl')
_av=sys.argv;sys.argv=['fold3.py','bl/grp/out13/rig181.pkl','bl/jnt/plan181.pkl','/dev/null.pkl'];exec(open('bl/jnt/fold3.py').read().split("wj=out.replace")[0]);sys.argv=_av
R3,lab3=R,lab
_ns={};exec(open('bl/jnt/chest_motion.py').read(),_ns);cK,cCUT,cTP,crot,pc=_ns['K'],_ns['CUT'],_ns['TP'],_ns['rot'],_ns['pc'];PAIR=_ns['PAIR'];CH=_ns['CH'];LOWB=_ns['LOWB'];pr=_ns['pr']
REST=[b for b in R.objs if b not in CH];MX4=np.diag([-1.,1,1,1])
UP='Guide011';rel=np.array([0]+[Xv[f][UP][2,3]-Xv[f]['Guide022'][2,3] for f in F]);RP=rel[25]
def legs2(X,f,q):
    sg=1;phi1=np.pi;o={}
    for s in 'LR':
        h,a,w=LEG[s];Pv=pivot(s,phi1);ep=X[PAR][:3,3];g=OUTX if s=='L' else -OUTX;uh=1-pr(q['s0'],q['s1'],f);uw=1-pr(q['w0'],q['w1'],f);us=1-pr(q['g0'],q['g1'],f)
        sig=(X1[h][0,3]-X1[PAR][0,3]+g);dl=X1[w][0,3]-X1[h][0,3]-g;Xh=T(ep+[sig*uh,0,0])@rotx(Pv,phi1*us);c=cw[s];cc=(Xh@np.r_[c,1])[:3]
        if s=='R': Xh=T(NEST(sg)*uh)@Xh
        o[h]=Xh;o[a]=Xh;o[w]=T([ep[0]+(sig+dl)*uw,cc[1]-c[1],cc[2]-c[2]])
    return o
def erise(q,f): return q['H']*pr(q['r0'],q['r1'],f)*(1-pr(q['l1']-10,q['l1'],f))+q['E']*pr(q['r0'],q['r1'],f)*(1-pr(q['e0'],q['e1'],f))
def chest(q,f):
    S0=lambda k:Xv[f][PAIR[k][0]][:3,3]*[0,1,1];K=cK;X={};v=1-pr(q['v0'],q['v1'],f);w=1-pr(q['b0'],q['b1'],f);k=1-pr(q['k0'],q['k1'],f);step=q['A']*pr(q['c0'],q['c0']+6,f)*(1-pr(q['c1']-6,q['c1'],f))
    X['frame']=T(S0('frame'));X['breast']=T(S0('breast')+[0,K['by']*v-step,K['bz']*v])@crot(cTP,(1,0,0),K['bt']*v);X['breast strip']=X['breast']@crot([cCUT,K['bh'],0],(0,0,1),K['bd']*w)
    X['back']=T(S0('back')+[0,K['ky']*k,K['kz']*k]);X['back strip']=X['back']@crot([cCUT,K['kh'],0],(0,0,1),K['kd']*k);return X
yw88=(X1[LEG['L'][2]]@np.r_[cw['L'],1])[1];LV={b:VV[b][np.unique(trimesh.Trimesh(VV[b],process=False).convex_hull.vertices.round(6),axis=0,return_index=True)[1]*0] if False else trimesh.convex.convex_hull(VV[b]).vertices for b in LOWB}
def pose(q,f):
    X=dict(Xv[f]);X.update(legs2(X,f,q))
    for t in TURNS: X.update(turn(X,f,t))
    e=T([0,0,erise(q,f)]);P=chest(q,f)
    for b in REST:
        if b not in LOWB: X[b]=(e@T([0,-q['A']*pr(q['c0'],q['c0']+6,f)*(1-pr(q['d0'],q['d1'],f)),0]) if b in ARM else e)@X[b]
    P={k:e@x for k,x in P.items()};return X,P
def yz(q,f,X): return (X[LEG['L'][2]]@np.r_[cw['L'],1])[1],min((LV[b]@X[b][:3,:3].T+X[b][:3,3])[:,2].min() for b in LOWB)
_e={}
def ends(q):
    if 'e' not in _e: _e['e']=[yz(q,f,pose(q,f)[0]) for f in (1,88)]
    return _e['e']
def full(q,f):
    X,P=pose(q,f);(y1,z1),(y2,z2)=ends(q);y,z=yz(q,f,X);G=T([0,y1+(y2-y1)*prog((1,88),f)-y,z1+(z2-z1)*(f-1)/87-z]);return {b:G@X[b] for b in REST},{k:G@x for k,x in P.items()}
class Full:
    def __init__(s):
        s.cm=trimesh.collision.CollisionManager();[s.cm.add_object(b,trimesh.Trimesh(VV[b],np.vstack([np.asarray(t)+k for (_,v,t),k in zip(R.bm[b],np.cumsum([0]+[len(v) for _,v,_ in R.bm[b]][:-1]))]),process=False)) for b in REST]
        for k,m in pc.items(): s.cm.add_object(k,m);n=m.copy();n.apply_transform(MX4);s.cm.add_object(k+' R',n)
    def at(s,q,f,th=1.0):
        X,P=full(q,f);[s.cm.set_transform(b,x) for b,x in X.items()]
        for k,x in P.items(): s.cm.set_transform(k,x);s.cm.set_transform(k+' R',MX4@x@MX4)
        d=collections.defaultdict(float)
        for e in s.cm.in_collision_internal(return_data=True)[1]: k=tuple(sorted(e.names));d[k]=max(d[k],e.depth)
        return {k:float(v) for k,v in d.items() if v>=th}
    def total(s,q,fs,det=False):
        c=0;per=collections.defaultdict(lambda:[0,0,99,0,0.])
        for f in fs:
            for k,x in s.at(q,f).items(): c+=x+2;p=per[k];p[0]+=1;p[1]=max(p[1],round(x));p[2]=min(p[2],f);p[3]=max(p[3],f);p[4]+=x
        return (c,sorted([(v[1],v[0],(v[2],v[3]),*[n if n not in REST else lab3(n) for n in k]) for k,v in per.items()],reverse=True),(len(per),sum(v[0] for v in per.values()),round(sum(v[4] for v in per.values())))) if det else c
Q0=dict(w0=1,w1=7,s0=9,s1=16,g0=12,g1=28,r0=4,r1=12,E=80,e0=25,e1=36,H=20,l1=60,v0=66,v1=81,b0=52,b1=65,k0=44,k1=56,A=90,c0=38,c1=87,d0=68,d1=80)
