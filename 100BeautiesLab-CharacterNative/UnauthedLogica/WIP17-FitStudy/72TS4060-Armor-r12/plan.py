"""板ごとの動きをぶつからないように探す。blender -b -P plan.py -- <フォルダ> seat|plan"""
import sys,pickle,json,random,time
from pathlib import Path
import numpy as np
from math import *
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index("--")+1:]; W=Path(A[0]); it,PL=pickle.load(open(W/"plan.pkl","rb")); T0=time.time()
def tree(v,f): return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
off=np.cumsum([0]+[len(x[1]) for x in it]); IF=np.vstack([x[2]+o for x,o in zip(it,off)]); own=np.repeat(np.arange(len(it)),[len(x[2]) for x in it])
def inner(f): return np.vstack([x[1]@x[3][f].T+x[4][f] for x in it])
def names(tr,v,f): return sorted({it[own[i]][0] for i,_ in tr.overlap(tree(v,f))})
seats=json.load(open(W/"seats.json")) if (W/"seats.json").exists() else {}
D={p["name"]:p for p in PL}
if A[1]=="seat":
    I=tree(inner(102),IF); done=[]; nm=[]
    for p in [p for k in("coil","hull","belly","keel","roof","skirt") for p in (PL if k not in("roof","skirt") else sorted(PL,key=lambda p:p["k"] in(0,3))) if p["kind"]==k]:
        c0=p["cv"]@p["R"].T+p["fin"]; n=p["ap"]; e=np.zeros(3)
        def hit(o,full=False):
            t=tree((p["v"]@p["R"].T+p["fin"] if full else c0)+o,p["f"] if full else p["cf"]); return len(I.overlap(t))+sum(len(q.overlap(t)) for q in done)
        if p["kind"] in("hull","belly"):
            sx=1 if p["fin"][0]>0 else -1; sg=1 if p["fin"][1]>0 else -1
            c=sorted([(abs(a)*1.5+abs(b)+abs(d)*.7,a,b,d) for a in range(-6,13,2) for b in range(0,17,2) for d in range(0,25,4)])
            tt=tree(c0,p["cf"]); print("   at rest:",sorted({it[own[i]][0] for i,_ in I.overlap(tt)}),[nm[j] for j,q in enumerate(done) if q.overlap(tt)])
            for _,a,b,d in c:
                e=np.array([sx*a,sg*d,b],float)
                if not hit(e): break
        elif p["kind"]!="coil":
            s=70.
            while s>-40 and not hit(n*s): s-=.8
            lo,hi=s,s+.8
            for _ in range(8): m=(lo+hi)/2; lo,hi=(m,hi) if hit(n*m) else (lo,m)
            e=n*(hi+.02)
        t=tree(p["v"]@p["R"].T+p["fin"]+e-n*1.,p["f"]); print(p["name"],e.round(2),"HIT" if hit(e,True) else "ok",sorted({it[own[i]][0] for i,_ in I.overlap(t)})[:4],[nm[j] for j,q in enumerate(done) if q.overlap(t)],flush=True)
        seats[p["name"]]=e.tolist(); done.append(tree(c0+e,p["cf"])); nm.append(p["name"])
    json.dump(seats,open(W/"seats.json","w"),indent=1); print("time",round(time.time()-T0)); sys.exit()

# ---- 動き ----
OUT=W/"paths.json"; ST=json.load(open(OUT)) if OUT.exists() else {}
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
def pose(p,s):
    """s: t[4], out, mid1[3], mid2[3], app, r0, r1"""
    fin=p["fin"]+np.array(seats[p["name"]]); st=p["c"]; d=(st-C)/np.linalg.norm(st-C); k=p["kind"]
    if k in("hull","belly"): d=np.array([np.sign(d[0]),d[1]*.35,.12]); d/=np.linalg.norm(d)
    if k=="keel" or (k=="coil" and d[2]<-.3): d=np.array([0,np.sign(d[1]) or 1,.10]); d/=np.linalg.norm(d)
    way=[st,st+d*s["out"],np.array(s["m1"]),np.array(s["m2"]),fin+rot(np.array([1.,0,0]),s.get("an",0))@p["ap"]*s["app"],fin,fin]
    T=[s.get("dl",0),s["t"][0],s["t"][1],s["t"][2],s["t"][3],s["t"][4],102]
    if s["t"][4]>=102: way.pop(); T.pop(); T[-1]=102
    pos=pchip(T,way,FR.astype(float)); u=np.clip((FR-s["r"][0])/(s["r"][1]-s["r"][0]),0,1); u=u*u*(3-2*u); ax,a=axang(p["R"]); return pos,[rot(ax,a*x) for x in u]
def cost(p,s,others,best=1e9,step=1,sym=None):
    c=0.; pos,R=pose(p,s); L=np.linalg.norm(np.diff(pos,axis=0),axis=1); c+=max(0,L.max()-34)*3+L.sum()*.004
    for f in FR[::-step]:
        for m in((1,-1) if sym else (1,)):
            v=p["cv"]@R[f].T+pos[f]; F=p["cf"]
            if m<0: v=v*[-1,1,1]; F=F[:,::-1]
            z=v[:,2].min()
            if z<-.02: c+=25-z
            t=tree(v,F); n=len(I(f).overlap(t)) if f else 0
            for o in others:
                b=o["box"][f]
                if (b[0]<v.max(0)).all() and (b[1]>v.min(0)).all(): n+=len(o["tr"][f].overlap(t))
            if n: c+=25+min(n,150)*.3
        if c>best: return c
    return c
def freeze(p,s):
    pos,R=pose(p,s); q=dict(name=p["name"],tr=[],box=[])
    for f in FR: v=p["cv"]@R[f].T+pos[f]; q["tr"].append(tree(v,p["cf"])); q["box"].append((v.min(0),v.max(0)))
    return q
def mirror(s): return dict(s,m1=[-s["m1"][0],*s["m1"][1:]],m2=[-s["m2"][0],*s["m2"][1:]])
def twin(n): return n[:-2]+"L"+n[-1]
def start(p,g):
    k=p["kind"]; fin=p["fin"]; d=(p["c"]-C)/174.; U=g.uniform
    if k=="coil":
        a=U(80,220); m1=[0,d[1]*(175+a),max(20,175+d[2]*(175+a)+U(0,250))]; b=U(60,200); m2=[0,87+d[1]*(175+b),max(40,425+d[2]*(175+b)+U(-60,60))]; t=[U(9,13),U(24,50),U(55,80),U(86,95),U(98,102)]
    elif k=="keel": m1=[0,d[1]*300-(200 if d[1]<=0 else -250),U(40,500)]; m2=[0,U(-300,450),U(240,600)]; t=[U(9,16),U(24,50),U(55,80),U(86,94),U(97,102)]
    else:
        x=U(300,420); m1=[x,p["c"][1]*U(1,2.6),U(20,320)]; m2=[U(170,380) if k!="belly" else U(120,330),fin[1]*U(.8,1.6),U(120,420)]; t=[U(9,13),U(24,50),U(55,80),U(86,95),U(98,102)]
    e=CAP.get(k,(98,102)); t[4]=U(max(e[0],e[1]-5),e[1]); t[3]=min(t[3],t[4]-U(4,10)); t[2]=min(t[2],t[3]-6)
    r=U(12,60); dl=g.choice([2,3,4,5]) if k=="keel" and p["k"] in(1,2) else 0; t[0]=max(t[0],dl+7); return dict(dl=dl,an=U(-1.4,1.4) if k=="coil" and p["k"]>10 else 0,t=t,out=U(45,130) if k!="keel" else U(90,220),m1=m1,m2=m2,app=U(25,120),r=[r,min(98,r+U(20,45))])
CAP=dict(hull=(80,93),belly=(80,93),keel=(97,102))
def nudge(s,g,w,flat,kind):
    lo,hi=CAP.get(kind,(90,102))
    q=json.loads(json.dumps(s)); G=g.gauss
    for i in range(5):
        if g.random()<.4: q["t"][i]+=G(0,8*w)
    if g.random()<.3: q["dl"]=min(8,max(0,q.get("dl",0)+g.choice([-2,-1,1,2])))
    q["t"][0]=min(20,max(q.get("dl",0)+6,q["t"][0])); q["t"][4]=min(hi,max(lo,q["t"][4]))
    q["t"][0]=max(7,q["t"][0])
    for i in range(1,5): q["t"][i]=max(q["t"][i],q["t"][i-1]+3)
    if q["t"][4]>hi: return None
    for k in("m1","m2"):
        if g.random()<.6:
            for i in range(3):
                if not(flat and i==0): q[k][i]+=G(0,90*w)
            q[k][2]=max(8,q[k][2])
    if g.random()<.4: q["out"]=max(20,q["out"]+G(0,40*w))
    if g.random()<.4: q["app"]=max(8,q["app"]+G(0,40*w))
    if kind=="coil" and g.random()<.4: q["an"]=q.get("an",0)+G(0,.6*w)
    if g.random()<.4: q["r"][0]=max(4,q["r"][0]+G(0,15*w)); q["r"][1]=min(99,max(q["r"][0]+12,q["r"][1]+G(0,15*w)))
    return q
def search(p,others,limit,g,sym,seed=None):
    t0=time.time(); best=None; bc=1e9
    if seed: best=seed; bc=cost(p,seed,others,sym=sym)
    while time.time()-t0<limit and bc>=20:
        if best is None or (g.random()<.12 and time.time()-t0<limit*.5): q=start(p,g)
        else: q=nudge(best,g,g.choice([1,.5,.25,.1]),p["kind"] in("coil","keel"),p["kind"])
        if q is None: continue
        c=cost(p,q,others,bc,3,sym)
        if c<bc: c=cost(p,q,others,bc,1,sym)
        if c<bc: best,bc=q,c
    return best,bc
if A[1]=="plan":
    g=random.Random(int(A[3])); BUD=float(A[2]); only=A[4].split(",") if len(A)>4 else None
    seq=[p for k in("hull","keel","belly","skirt","roof","coil") for p in (PL if k!="coil" else PL[::-1]) if p["kind"]==k and not ("L" in p["name"][4:])]
    seq.sort(key=lambda p:0 if p["kind"]=="hull" else 1 if p["name"]=="Coil13" else 2)
    others=[]
    def add(p,s):
        others.append(freeze(p,s))
        if p["kind"] not in("coil","keel"): others.append(freeze(D[twin(p["name"])],mirror(s)))
    todo=[p for p in seq if only is None or any(p["name"].startswith(o) for o in only) or p["name"] not in ST]
    for p in seq:
        if p not in todo: add(p,ST[p["name"]]["s"])
    for p in todo:
        if time.time()-T0>BUD: print("time up before",p["name"]); break
        s,c=search(p,others,min(40,BUD-(time.time()-T0)+5),g,p["kind"] not in("coil","keel"),ST.get(p["name"],{}).get("s"))
        ST[p["name"]]=dict(s=s,c=c); print(p["name"],round(c,1),round(time.time()-T0),flush=True)
        if c<24.9: add(p,s)
        json.dump(ST,open(OUT,"w"),indent=1)
if A[1]=="why":
    oth=[]
    for p in PL:
        nm=p["name"]; q=nm if nm in ST else (nm[:-2]+"R"+nm[-1])
        if q in ST and (ST[q]["c"]<24.9 or nm in A[2].split(",")):
            s=ST[q]["s"]; oth.append((freeze(p,s if q==nm else mirror(s)),p))
    for n in A[2].split(","):
        me=[o for o,p in oth if p["name"]==n][0]; h={}
        for f in FR[1:]:
            for i,_ in I(f).overlap(me["tr"][f]): h.setdefault(it[own[i]][0],set()).add(int(f))
            for o,_ in oth:
                if o is not me and o["tr"][f].overlap(me["tr"][f]): h.setdefault(o["name"],set()).add(int(f))
        print(n,{k:(min(v),max(v),len(v)) for k,v in list(h.items())[:12]},flush=True)
if A[1]=="dump":
    o={}
    for p in PL:
        n=p["name"]; q=n if n in ST else n[:-2]+"R"+n[-1]; s=ST[q]["s"]; assert ST[q]["c"]<24.9,n
        pos,R=pose(D[q],s); R=np.array(R)
        if q!=n: M=np.diag([-1.,1,1]); pos=pos*[-1,1,1]; R=M@R@M
        o[n+"_p"]=pos; o[n+"_R"]=R
    np.savez(W/"poses.npz",**o); print("dumped",len(PL))
if A[1]=="check":                     # 書き出したGLBを読み直した三角形で全数を見る（GLB→parts.npz は make.py）
    z=np.load(W/"parts.npz",allow_pickle=True); P=z["parts"]; lo,hi=int(A[2]),int(A[3]); from collections import Counter; bad=Counter(); ex={}
    AR=json.load(open(W/"arms.json")); MOV=("Armor__","Strut","Arm__","Link__"); lr=lambda n:n[:-2]+"L"+n[-1] if n[-2:-1]=="R" else n
    def ig(a,b):                          # 取り付け相手どうしだけは触れてよい
        for a,b in((a,b),(b,a)):
            p=a.split("__")
            if p[0] in("Arm","Link") and b.split("__")[:2]==p[:2]: return True
            if p[0]=="Arm":
                g=p[1]; m=g not in AR; d=AR[g[:-1] if m else g]
                if p[2]=="base" and (b==d["own"] or m): return True
                if p[2]=="pad" and b=="Armor__"+(lr(d["plate"]) if m else d["plate"]): return True
            if p[0]=="Link" and p[2][-1] in"ab" and b[7:] in p[1].split("-"): return True
        return False
    for f in range(lo,hi):
        t=[];bx=[]
        for nm,v,F,R,T in P:
            w=v@R[f].T+T[f]; t.append((w,F)); bx.append((w.min(0),w.max(0)))
        body=[i for i,x in enumerate(P) if not x[0].startswith(MOV)]; oo=np.cumsum([0]+[len(t[i][0]) for i in body]); fo=np.repeat(body,[len(t[i][1]) for i in body])
        BT=tree(np.vstack([t[i][0] for i in body]),np.vstack([t[i][1]+o for i,o in zip(body,oo)])); mv=[i for i,x in enumerate(P) if x[0].startswith(MOV)]; tr={}
        for i in mv:
            tr[i]=tree(*t[i]); hit={h for h in {P[fo[a]][0] for a,_ in BT.overlap(tr[i])} if not ig(P[i][0],h)}
            for h in hit: bad[P[i][0],h]+=1; ex.setdefault((P[i][0],h),[]).append(f)
            if bx[i][0][2]<-.02: bad[P[i][0],"FLOOR"]+=1; ex.setdefault((P[i][0],"FLOOR"),[]).append((f,round(float(bx[i][0][2]),2)))
        for a in range(len(mv)):
            for b in range(a):
                i,j=mv[a],mv[b]
                if P[i][0].startswith("Strut") and P[j][0].startswith("Strut") or ig(P[i][0],P[j][0]): continue
                if (bx[i][0]<bx[j][1]).all() and (bx[i][1]>bx[j][0]).all() and tr[i].overlap(tr[j]): k=(P[i][0],P[j][0]); bad[k]+=1; ex.setdefault(k,[]).append(f)
    for k,n in bad.most_common(40): print(k,n,ex[k][:6],flush=True)
    print("frames",lo,hi,"pairs",len(bad),round(time.time()-T0))
if A[1]=="coil":                      # 新しい腕・張り出しと、元の中身
    P=np.load(W/"parts.npz",allow_pickle=True)["parts"]; new=lambda n:any(s in n for s in("__spoke","__tap","__seat")); bad={}
    for f in [0,*range(38,79),102]:
        t=[(x[1]@x[3][f].T+x[4][f],x[2]) for x in P]; a=[i for i,x in enumerate(P) if not new(x[0]) and not x[0].startswith(("Armor","Strut"))]; oo=np.cumsum([0]+[len(t[i][0]) for i in a]); fo=np.repeat(a,[len(t[i][1]) for i in a]); B=tree(np.vstack([t[i][0] for i in a]),np.vstack([t[i][1]+o for i,o in zip(a,oo)])); N=[i for i,x in enumerate(P) if new(x[0])]; T={i:tree(*t[i]) for i in N}
        for i in N:
            for j,_ in B.overlap(T[i]): bad.setdefault((P[i][0].split("__")[2].rstrip("0123456789"),P[fo[j]][0]),set()).add(f)
        bx={i:(t[i][0].min(0),t[i][0].max(0)) for i in N}
        for x,i in enumerate(N):
            for j in N[:x]:
                if (bx[i][0]<bx[j][1]).all() and (bx[i][1]>bx[j][0]).all() and T[i].overlap(T[j]): bad.setdefault((P[i][0].split("__")[2],P[j][0].split("__")[2],"same" if P[i][0].split("__")[1]==P[j][0].split("__")[1] else "other"),set()).add(f)
    for k,v in list(bad.items())[:30]: print(k,min(v),max(v),len(v))
    print("coil pairs",len(bad),round(time.time()-T0))
