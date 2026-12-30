"""板ごとの動きをぶつからないように探す。blender -b -P plan.py -- <フォルダ> seat|plan"""
import sys,pickle,json,random,time
from pathlib import Path
import numpy as np
from math import *
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index("--")+1:]; W=Path(A[0]); it,PL=pickle.load(open(W/"plan.pkl","rb")); T0=time.time()
def tree(v,f): return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
if A[-1]=="fine":                     # 支柱も障害物に入れ、板は細部つきの形で見る
    A.pop(); it=list(it)+[tuple(x) for x in np.load(W/"parts.npz",allow_pickle=True)["parts"] if x[0].startswith("Strut")]
    for p in PL:
        if p["kind"] in("coil","keel"): p["cv"],p["cf"]=p["v"],p["f"]
off=np.cumsum([0]+[len(x[1]) for x in it]); IF=np.vstack([x[2]+o for x,o in zip(it,off)]); own=np.repeat(np.arange(len(it)),[len(x[2]) for x in it])
def inner(f): return np.vstack([x[1]@x[3][f].T+x[4][f] for x in it])
def names(tr,v,f): return sorted({it[own[i]][0] for i,_ in tr.overlap(tree(v,f))})
seats=json.load(open(W/"seats.json")) if (W/"seats.json").exists() else {}
D={p["name"]:p for p in PL}
# ---- 動き ----
FR=np.arange(103); INN={}
def I(f):
    if f not in INN: INN[f]=tree(inner(f),IF)
    return INN[f]
def pchip(x,y,q):                      # 単調な補間（行き過ぎない）
    x=np.asarray(x,float); y=np.asarray(y,float); h=np.diff(x)[:,None]; d=np.diff(y,axis=0)/h; m=np.zeros_like(y)
    w1=2*h[1:]+h[:-1]; w2=h[1:]+2*h[:-1]; ok=d[1:]*d[:-1]>0
    with np.errstate(all="ignore"): m[1:-1]=np.where(ok,(w1+w2)/(w1/d[:-1]+w2/d[1:]),0)
    q=np.maximum(q,x[0]); i=np.clip(np.searchsorted(x,q,"right")-1,0,len(x)-2); H=h[i]; t=((q-x[i])[:,None])/H
    return y[i]*(1+2*t)*(1-t)**2+m[i]*H*t*(1-t)**2+y[i+1]*t*t*(3-2*t)+m[i+1]*H*t*t*(t-1)
def axang(R):
    a=acos(max(-1,min(1,(np.trace(R)-1)/2)))
    if a<1e-6: return np.array([1.,0,0]),0.
    return np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/(2*sin(a)),a
def rot(ax,a):
    K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+K*sin(a)+K@K*(1-cos(a))
C=np.array([0,0,174.7])

# ---- 数枚を1組にした動き ---- groups.py -- <フォルダ> <秒> <種> <札> 組,組,…
OUT=W/f"groups-{A[3]}.json" if len(A)>3 else W/"groups.json"
def rv(R): ax,a=axang(R); return ax*a
def vr(r):
    a=np.linalg.norm(r); return rot(r/a,a) if a>1e-9 else np.eye(3)
def mk(names,base):
    M=[D[n] for n in names]; c0=np.array([p["c"] for p in M]); fin=np.array([p["fin"]+np.array(seats[p["name"]]) for p in M]); g0=c0.mean(0); g1=fin.mean(0)
    r=np.mean([rv(p["R"]) for p in M],0); G1=vr(r); return dict(names=names,M=M,g0=g0,g1=g1,r1=r,a0=c0-g0,a1=(fin-g1)@G1,q1=[rv(G1.T@p["R"]) for p in M],ap=M[0]["ap"],kind=M[0]["kind"],sym="R" in names[0][4:],fl=sum(([p["cf"]] for p in M),[]))
GR={}
def G(n,l): GR[n]=mk(l.split(),n)
G("hullF","HullR0 HullR1 BellyR1"); G("hullB","HullR2 HullR3 BellyR2"); G("wing","RoofR0 RoofR1 RoofR2 RoofR3 SkirtR0 SkirtR1 SkirtR2 SkirtR3"); G("wingF","RoofR0 RoofR1 SkirtR0 SkirtR1"); G("wingB","RoofR2 RoofR3 SkirtR2 SkirtR3")
G("coilF","Coil10 Coil11 Coil12 Coil13"); G("coilT","Coil05 Coil06 Coil07 Coil08 Coil09"); G("coilB","Coil00 Coil01 Coil02 Coil03 Coil04"); G("deckF","Deck0 Deck1"); G("deckB","Deck2 Deck3")
for i_ in range(4): G(f"deck{i_}",f"Deck{i_}")
CAP=dict(hull=(78,93),keel=(96,102),coil=(80,102),roof=(80,102)); X=np.array([1.,0,0])
def smooth(a,b): u=np.clip((FR-a)/(b-a),0,1); return u*u*(3-2*u)
def frames(g,s):
    """各コマの組の位置・回転と、中の並びの進み"""
    w=[g["g0"],np.array(s["m0"]),np.array(s["m1"]),np.array(s["m2"]),g["g1"]+np.array(s["app"])]; r=[np.zeros(3),np.array(s["r0"]),np.array(s["ra"]),np.array(s["rb"]),g["r1"]]; T=[0,*s["t"][:4]]
    if s["t"][4]>s["t"][3]: w.append(g["g1"]); r.append(g["r1"]); T.append(s["t"][4])
    if T[-1]<102: w.append(g["g1"]); r.append(g["r1"]); T.append(102)
    return pchip(T,w,FR.astype(float)),pchip(T,r,FR.astype(float)),smooth(*s["u"])
def poses(g,s):
    P,Q,u=frames(g,s); o=[]
    for i in range(len(g["M"])):
        pos=[];rr=[]
        for f in FR: H=vr(Q[f]); pos.append(P[f]+H@(g["a0"][i]*(1-u[f]+s.get("sp",0)*4*u[f]*(1-u[f]))+g["a1"][i]*u[f])); rr.append(H@vr(g["q1"][i]*u[f]))
        o.append((np.array(pos),rr))
    return o
def cost(g,s,others,best=1e9,step=1):
    c=0.; ps=poses(g,s); L=np.array([np.linalg.norm(np.diff(p,axis=0),axis=1) for p,_ in ps]); c+=max(0,L.max()-36)*3+L.mean(0).sum()*.003
    for f in FR[::-step]:
        if f==0: continue
        vs=[p["cv"]@R[f].T+pos[f] for p,(pos,R) in zip(g["M"],ps)]; ts=[tree(v,p["cf"]) for v,p in zip(vs,g["M"])]; n=0; z=min(v[:,2].min() for v in vs); x=min(v[:,0].min() for v in vs)
        if z<-.02: c+=20-z*.5
        if g["sym"] and x<.4: c+=20-x*.3
        for i,t in enumerate(ts):
            n+=len(I(f).overlap(t)); lo,hi=vs[i].min(0),vs[i].max(0)
            if s["u"][0]<f<s["u"][1]+1:
                for k in range(i): n+=len(ts[k].overlap(t))
            for o in others:
                b=o["box"][f]
                if (b[0]<hi).all() and (b[1]>lo).all(): n+=len(o["tr"][f].overlap(t))
        if n: c+=25+min(n,400)*.15
        if c>best: return c
    return c
def freeze(g,s,mir=False):
    q=[]
    for p,(pos,R) in zip(g["M"],poses(g,s)):
        e=dict(name=p["name"],tr=[],box=[])
        for f in FR:
            v=p["cv"]@R[f].T+pos[f]; F=p["cf"]
            if mir: v=v*[-1,1,1]; F=F[:,::-1]
            e["tr"].append(tree(v,F)); e["box"].append((v.min(0),v.max(0)))
        q.append(e)
    return q
def start(g,rn):
    U=rn.uniform; d=(g["g0"]-C); d=d/np.linalg.norm(d); k=g["kind"]; g0,g1=g["g0"],g["g1"]; S=g["sym"]
    if g["names"][0].startswith("Hull"): d=np.array([.9,np.sign(g0[1])*U(.2,1.5),.15]); d/=np.linalg.norm(d)
    if k=="keel": d=np.array([0,np.sign(g0[1]) or 1,.12])
    m0=g0+d*U(35,150); m1=g0+d*U(150,380)+[0,U(-120,120),U(-20,220)]; m2=g1*[1,1,1]+[U(0,200)*S,U(-1,1)*200,U(20,260)]
    for m in(m1,m2):
        if not S: m[0]=0
        m[2]=max(m[2],30)
    ax=(lambda a:[U(-a,a) if S else 0.,U(-a,a) if S else 0,U(-a,a)*.4 if S else 0]) ; R0=lambda a:np.array([U(-a,a),U(-a,a)*S,U(-a,a)*.5*S])
    e=CAP[k]; t4=U(*e); t3=t4-U(4,14); t=[U(8,16),U(24,50),U(52,78),t3,t4]; t[2]=min(t[2],t3-6); u0=U(8,60)
    return dict(m0=list(m0),m1=list(m1),m2=list(m2),app=[U(-10,30)*S,U(-20,20),U(5,90)],r0=list(R0(.15)),ra=list(R0(.9)+g["r1"]*U(0,.7)),rb=list(R0(.6)+g["r1"]*U(.4,1)),t=t,u=[u0,min(100,u0+U(15,45))],sp=U(0,.5))
def nudge(g,s,rn,w):
    q=json.loads(json.dumps(s)); N=rn.gauss; S=g["sym"]; lo,hi=CAP[g["kind"]]
    for k,a in(("m0",40),("m1",90),("m2",90),("app",30)):
        if rn.random()<.45:
            for i in range(3):
                if S or i: q[k][i]+=N(0,a*w)
            if k!="app": q[k][2]=max(q[k][2],8)
    for k,a in(("r0",.15),("ra",.6),("rb",.6)):
        if rn.random()<.4:
            for i in range(3):
                if S or i==0: q[k][i]+=N(0,a*w)
    for i in range(5):
        if rn.random()<.3: q["t"][i]+=N(0,8*w)
    q["t"][4]=min(hi,max(lo,q["t"][4])); q["t"][0]=max(7,q["t"][0])
    for i in range(1,5): q["t"][i]=max(q["t"][i],q["t"][i-1]+3)
    if q["t"][4]>hi: return None
    if rn.random()<.4: q["sp"]=min(1.2,max(0,q.get("sp",0)+N(0,.4*w)))
    if rn.random()<.35: q["u"][0]=max(5,q["u"][0]+N(0,15*w)); q["u"][1]=q["u"][1]+N(0,15*w)
    q["u"][1]=min(102,max(q["u"][1],q["u"][0]+10)); q["u"][0]=min(q["u"][0],90); return q
def search(g,others,limit,rn,seed=None):
    t0=time.time(); best=seed; bc=cost(g,seed,others) if seed else 1e9; n=0
    if seed and bc>=20:
        for x in(.1,.2,.35,.6):
            c=cost(g,dict(seed,sp=x),others,bc)
            if c<bc: best,bc=dict(seed,sp=x),c
    pool=[]
    while time.time()-t0<limit and bc>=20:
        n+=1; e=(time.time()-t0)/limit
        if best is None or (e<.35 and rn.random()<.5): q=start(g,rn)
        else: q=nudge(g,best,rn,rn.choice([1,.5,.25,.1,.05]))
        if q is None: continue
        c=cost(g,q,others,bc,4)
        if c<bc: c=cost(g,q,others,bc,1)
        if c<bc: best,bc=q,c
    return best,bc,n
if __name__=="__main__":
    ST=json.load(open(OUT)) if OUT.exists() else {}; rn=random.Random(int(A[2])); BUD=float(A[1]); todo=A[4].split(","); fix=[x for x in (A[5].split(",") if len(A)>5 else [])]; others=[]
    BASE=json.load(open(W/"groups.json")) if (W/"groups.json").exists() else {}
    def add(n,s): others.extend(freeze(GR[n],s)); (GR[n]["sym"] and others.extend(freeze(GR[n],s,True)))
    for n in fix: add(n,BASE[n]["s"])
    for i,n in enumerate(todo):
        s,c,k=search(GR[n],others,(BUD-(time.time()-T0))/(len(todo)-i),rn,(ST.get(n) or BASE.get(n) or {}).get("s"))
        ST[n]=dict(s=s,c=c); print(n,round(c,1),"evals",k,round(time.time()-T0),flush=True); json.dump(ST,open(OUT,"w"))
        if c<24.9: add(n,s)
