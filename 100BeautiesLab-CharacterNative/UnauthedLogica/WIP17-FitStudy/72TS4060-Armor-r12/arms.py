"""板ごとの肘つき伸縮腕を、全コマで中身・板・ほかの腕と当たらないように決める。arms.json へ"""
import sys,numpy as np,json,time,pickle
from pathlib import Path
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index("--")+1:]; W=Path(A[0]); T0=time.time(); BUD=float(A[1]); TAG=A[2]; ONLY=A[3:]
P=np.load(W/"parts.npz",allow_pickle=True)["parts"]; PL=pickle.load(open(W/"plan.pkl","rb"))[1]; Z=np.load(W/"poses.npz"); NF=103; LIM=float(A[1])*.95/max(1,len(A)-3); SEED=int(time.time()); CL=2.9
body=[x for x in P if not x[0].startswith(("Armor__","Arm__","Link__"))]; OUT=W/f"arms-{TAG}.json"; DONE=json.load(open(OUT)) if OUT.exists() else {}
trees=[]
for f in range(NF):
    vs=[];fs=[];o=0
    for nm,v,F,R,T in body: vs.append(v@R[f].T+T[f]); fs.append(F+o); o+=len(v)
    for p in PL: v=p["cv"]@Z[p["name"]+"_R"][f].T+Z[p["name"]+"_p"][f]; vs.append(v); fs.append(p["cf"]+o); o+=len(v)
    trees.append(BVHTree.FromPolygons(np.vstack(vs).tolist(),np.vstack(fs).tolist(),all_triangles=True))
print("trees",round(time.time()-T0),flush=True)
def anchors():
    rng=np.random.default_rng(SEED); L=[];N=[];I=[]
    for i,(nm,v,F,R,T) in enumerate(body):
        if nm.startswith("Strut") or any(s in nm for s in("__spoke","__tap","__seat","Head__","Track")): continue
        coil=nm.startswith("Coil__")
        t=v[F]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1)/2; k=12 if coil else min(8,max(1,int(a.sum()/300))); s=rng.choice(len(F),k,p=a/a.sum()); b=rng.dirichlet((1,1,1),k)
        L.append((t[s]*b[:,:,None]).sum(1)); N.append(n[s]/(2*a[s,None])); I+=[i]*k
    L,N=np.vstack(L),np.vstack(N); R=np.stack([body[i][3] for i in I],1); T=np.stack([body[i][4] for i in I],1)
    return np.einsum("fnij,nj->fni",R,L)+T,np.einsum("fnij,nj->fni",R,N),[body[i][0] for i in I]
AN=anchors(); print("anchors",len(AN[2]))
def segd(p,q,a,b):                         # 線分の群 p-q と線分 a-b の最短距離（標本で下から見積もる）
    d1=q-p; d2=b-a; r=p-a; A_=(d1*d1).sum(-1); E_=max(d2@d2,1e-9); F_=r@d2; c=(d1*r).sum(-1); B_=d1@d2; D=A_*E_-B_*B_
    s=np.clip(np.where(D>1e-9,(B_*F_-c*E_)/np.maximum(D,1e-9),0),0,1); t=np.clip((B_*s+F_)/E_,0,1); s=np.clip((B_*t-c)/np.maximum(A_,1e-9),0,1)
    return np.linalg.norm(p+d1*s[:,None]-a-d2*t[:,None],axis=1)
def free(f,p,q,skip0,skip1,thin=False):               # 太さ CL の棒が通るか
    d=q-p; l=np.linalg.norm(d); d/=l; a=p+d*skip0; m=l-skip0-skip1
    if m<=0: return False
    T=trees[f].ray_cast
    if T(a,d,m)[0] is not None: return False
    if thin: return True
    u=np.cross(d,[1.,0,0] if abs(d[0])<.7 else [0,1.,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
    for k in range(16):
        c,s=np.cos(k*np.pi/8)*CL,np.sin(k*np.pi/8)*CL
        if T(a+u*c+w*s,d,m)[0] is not None: return False
    return True
rng=np.random.default_rng(SEED); OFF=[np.zeros(3)]
for r,n in((18,12),(36,24),(58,36),(85,50),(115,64),(150,70),(190,70)):
    i=np.arange(n)+.5; ph=np.arccos(1-2*i/n); th=np.pi*(1+5**.5)*i; OFF+=list(np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]*r)
OFF=np.array(OFF); TT=np.repeat([.3,.5,.7],len(OFF)); CO=np.tile(OFF,(3,1)); o_=np.argsort(np.linalg.norm(CO,axis=1),kind="stable"); TT=TT[o_]; CO=CO[o_]; PRE=[0,102,51,25,76,8,38,63,90,96,16,32,45,57,70,83,4,99]; ORD=[0,102,51,25,76]+[f for f in range(NF) if f not in(0,102,51,25,76)]
others=[]                                   # [(a,e,b) 各 (NF,3)]
def add(d):
    a,e,b=(np.array(d[k]) for k in"aeb"); others.append((a,e,b))
def plan(p,best,limit):
    nm=p["name"]; side=nm in SY; coil=nm.startswith("coil"); AW,NW,own=AN; pen=np.array([260.*(coil and not o.startswith("Coil__")) for o in own]); B=[];BN=[];at=[]
    for q in p["mem"]:
        pos,R=Z[q["name"]+"_p"],Z[q["name"]+"_R"]; cv=q["cv"]; t=np.where(np.linalg.norm(cv+q["c"]-[0,0,174.7],axis=1)<174.2)[0]; t=t[np.linalg.norm(cv[t]+q["c"]-[0,0,174.7],axis=1)>173.5]; u=np.unique(cv[t].round(1),axis=0); u=u[np.argsort(np.linalg.norm(u-cv[t].mean(0),axis=1))]; u=u[np.linspace(0,len(u)*.6,8).astype(int)]
        nn=-(u+q["c"]-[0,0,174.7]); nn/=np.linalg.norm(nn,axis=1)[:,None]; B.append(np.einsum("fij,kj->fki",R,u)+pos[:,None]); BN.append(np.einsum("fij,kj->fki",R,nn)); at+=[(q["name"],x) for x in u]
    B=np.concatenate(B,1); BN=np.concatenate(BN,1); c=[]
    for k in range(len(at)):
        d=B[:,k,None]-AW; ln=np.linalg.norm(d,axis=2); ok=ln[0]>30
        if side: ok&=(AW[:,:,0].min(0)>4)&(B[:,k,0].min()>4)
        ok&=((d*NW).sum(2)/ln)[0]>-.2
        for j in np.where(ok)[0]: c.append((ln[:,j].max()+1.5*ln[-1,j]+rng.random()*90+pen[j],k,j))
    c.sort(); t1=time.time(); keep=[]; prev=PREV.get(nm)
    if prev:
        a_,b_,na_,nb_=(np.array(prev[x])[:,None] for x in("a","b","na","nb")); AW=np.concatenate([AW,a_],1); NW=np.concatenate([NW,na_],1); own=own+[prev["own"]]; B=np.concatenate([B,b_],1); BN=np.concatenate([BN,nb_],1); at=at+[(prev["plate"],np.array(prev["at"]))]; c.insert(0,(0.,len(at)-1,len(own)-1))
    def setup(k,j):
        a,b,na,nb=AW[:,j],B[:,k],NW[:,j],BN[:,k]; E=a[:,None]+(b-a)[:,None]*TT[None,:,None]+CO[None]; l1=np.linalg.norm(E-a[:,None],axis=2); l2=np.linalg.norm(b[:,None]-E,axis=2)
        r1=((E-a[:,None])*na[:,None]).sum(2)/l1>.12; r2=((E-b[:,None])*nb[:,None]).sum(2)/l2>.12; pre=r1&r2&(E[:,:,2]>4)&(l1>24)&(l2>24)&(l1<310)&(l2<310)
        if side: pre&=E[:,:,0]>4
        return a,b,na,nb,E,l1,l2,pre
    def ok(f,a,b,E,i):
        return free(f,a[f],E[f,i],5.,2.,True) and free(f,E[f,i],b[f],2.,6.,True) and free(f,a[f],E[f,i],5.,2.) and free(f,E[f,i],b[f],2.,6.)
    low=5
    for tr,(q,k,j) in enumerate(c):         # 粗い選別：通れる肘が1つでもあるか
        if time.time()-t1>limit*.5: break
        a,b,na,nb,E,l1,l2,pre=setup(k,j); miss=0
        for f in PRE:
            miss+=not any(ok(f,a,b,E,i) for i in np.where(pre[f])[0])
            if miss>low: break
        else: keep.append((miss,q,k,j)); low=min(low,miss+1)
    keep.sort(); print("   ",nm,"screened",tr,"of",len(c),"kept",len(keep),keep[0][0] if keep else None,flush=True)
    for (ms,q,k,j) in keep:
        if time.time()-t1>limit or best["bad"]==0: break
        a,b,na,nb,E,l1,l2,pre=setup(k,j); V=np.zeros((NF,len(TT)),bool); miss=0
        for f in ORD:
            m=pre[f].copy()
            for oa,oe,ob in others:
                for u,v in((oa[f],oe[f]),(oe[f],ob[f])):
                    i=np.where(m)[0]
                    if len(i): m[i]&=(segd(np.tile(a[f],(len(i),1)),E[f,i],u,v)>6.8); i=np.where(m)[0]
                    if len(i): m[i]&=(segd(E[f,i],np.tile(b[f],(len(i),1)),u,v)>6.8)
            for i in np.where(m)[0]: V[f,i]=ok(f,a,b,E,i)
            miss+=not V[f].any()
            if miss>=max(1,best["bad"]): break
        if miss>=max(1,best["bad"]): continue
        # 伸び縮みの幅ごとに動的計画
        for s1 in(28,40,54):
            for s2 in(28,40,54):
                g=V&(l1>=s1)&(l1<=6*s1-12)&(l2>=s2)&(l2<=6*s2-12); C=np.where(g[0],0,5e3); bk=[]
                for f in range(1,NF):
                    d=np.linalg.norm(E[f][:,None]-E[f-1][None],axis=2); base=max(np.linalg.norm(a[f]-a[f-1]),np.linalg.norm(b[f]-b[f-1])); h=(d*.25)**2+np.where(d>60+base,5e3,0)+C[None]; i=h.argmin(1); bk.append(i); C=h[np.arange(len(i)),i]+np.where(g[f],0,5e3)
                bad=int(C.min()//5e3)
                if bad<best["bad"] or (bad==best["bad"] and C.min()<best["c"]):
                    i=int(C.argmin()); path=[i]
                    for x in bk[::-1]: i=int(x[i]); path.append(i)
                    path=path[::-1]; e=E[np.arange(NF),path]; best=dict(bad=bad,c=float(C.min()),s=[s1,s2],own=own[j],a=a.tolist(),b=b.tolist(),e=e.tolist(),plate=at[k][0],at=at[k][1].tolist(),na=na.tolist(),nb=nb.tolist())
    return best,tr
by={p["name"]:p for p in PL}; GS=dict(hullF="HullR0 HullR1 BellyR1",hullB="HullR2 HullR3 BellyR2",wing="RoofR0 RoofR1 RoofR2 RoofR3 SkirtR0 SkirtR1 SkirtR2 SkirtR3",coilF="Coil10 Coil11 Coil12 Coil13",coilT="Coil05 Coil06 Coil07 Coil08 Coil09",coilB="Coil00 Coil01 Coil02 Coil03 Coil04",deck0="Deck0",deck1="Deck1",deck2="Deck2",deck3="Deck3",bellyF="BellyR1",bellyB="BellyR2")
order=[dict(name=n,mem=[by[x] for x in l.split()]) for n,l in GS.items()]; SY=("hullF","hullB","wing","bellyF","bellyB")
EXT=json.load(open(W/"arms.json")); PREV={k:v for k,v in json.load(open(W/"arms-all.json")).items() if v["bad"]}
for n,d in {}.items():
    if d["bad"]==0:
        add(d)
        if n in SY: others.append(tuple(np.array(d[k])*[-1,1,1] for k in"aeb"))

d=json.load(open(W/"arms-all.json"))["coilF"]; a,e,b,na,nb=(np.array(d[k]) for k in("a","e","b","na","nb")); base_=CL


A_=json.load(open(W/"arms.json")); J=np.linalg.norm; C0=np.array([0,0,174.7]); MX=np.array([-1.,1,1]); TS="xx"
def shell(p):
    v=p["cv"]+p["c"]-C0; r=J(v,axis=1); return np.unique(v[(r>173.5)&(r<174.2)].round(1),axis=0)
S={p["name"]:shell(p) for p in PL}
for n,d in A_.items():
    q=by[d["plate"]]; x=np.array(d["at"])+q["c"]-C0; x0=x.copy(); O=np.vstack([S[m] for m in S if m!=q["name"]])
    for _ in range(60):
        v=x-O; l=J(v,axis=1); k=l.argmin()
        if l[k]>4.2: break
        x=x+v[k]/l[k]*.3; x*=J(x0)/J(x)
    if J(x-x0)>1e-6:
        at=x+C0-q["c"]; R=Z[q["name"]+"_R"]; nn=-x/J(x); d["at"]=at.tolist(); d["b"]=(R@at+Z[q["name"]+"_p"]).tolist(); d["nb"]=(R@nn).tolist(); print(n,"pad moved",J(x-x0).round(2),"gap",J(x-O,axis=1).min().round(2))
arr={n:{k:np.array(d[k]) for k in("a","e","b","na","nb")} for n,d in A_.items()}
def seg(n,f):
    d=arr[n]; o=[(d["a"][f]+d["na"][f]*4.2,d["e"][f]),(d["e"][f],d["b"][f]+d["nb"][f]*3.4)]
    return o+([(p*MX,q*MX) for p,q in o] if n in SY else [])
LK=[]                                       # 板どうしのつなぎも避ける
for pr,ls in json.load(open(W/"links.json")).items():
    for l in ls:
        w=[Z[q+"_p"]+np.einsum("fij,j->fi",Z[q+"_R"],np.array(c)+np.array(u)*l["h"]) for (c,u),q in zip(l["foot"],pr.split())]; LK.append(w)
        if "Coil" not in pr: LK.append([x*MX for x in w])
def good(n,f,x):
    d=arr[n]; s1,s2=A_[n]["s"]; a=d["a"][f]+d["na"][f]*4.2; b=d["b"][f]+d["nb"][f]*3.4; l,m=J(x-a),J(x-b)
    if not(s1-1.9<=l<=6*s1-15 and s2-1.9<=m<=6*s2-15 and (x-a)@d["na"][f]/l>.05 and (x-b)@d["nb"][f]/m>.05 and x[2]>3.5): return False
    T=[(a,x),(x,b)]+([(a*MX,x*MX),(x*MX,b*MX)] if n in SY else [])
    if n in SY and x[0]<3.5: return False
    if not all(free(f,p,q,.3,.3) for p,q in T): return False
    if any(segd(p[None],q[None],u[f],v[f])[0]<4.6 for p,q in T for u,v in LK): return False
    return all(min(segd(p[None],q[None],u,v)[0] for p,q in T)>6. for o in arr if o!=n for u,v in seg(o,f))
left=0
for n,d in arr.items():
    e=d["e"]; B=[f for f in range(NF) if not good(n,f,e[f])]; no=[]
    for f in B:
        CL=2.9
        t=(e[max(f-1,0)]+e[min(f+1,NF-1)])/2; ok_=[]
        for r in(2,5,10,20,40,80,140):
            ok_=[x for x in e[f]+rng.normal(size=(500,3))*r/1.7 if good(n,f,x)]
            if ok_: break
        if ok_: e[f]=min(ok_,key=lambda x:J(x-t))
        else: no.append(f)
    CL=2.9; left+=len(no); print(n,"bad",len(B),B[:8],"unfixed",no,"jump",J(np.diff(e,axis=0),axis=1).max().round(1),flush=True); A_[n]["e"]=e.tolist()
CL=2.9
def smooth(n,lo,hi,N=260):                 # 区間の肘を、空いた点の群れの中の一番なめらかな道へ引き直す
    e=arr[n]["e"]; Q=[e[lo][None]]
    for f in range(lo+1,hi):
        w=(f-lo)/(hi-lo); m=e[lo]*(1-w)+e[hi]*w; c=np.vstack([m+rng.normal(size=(N,3))*np.array([r])/1.7 for r in(30,70,120)]+[e[f][None]]); Q.append(np.array([x for x in c if good(n,f,x)] or [e[f]]))
    Q.append(e[hi][None]); C=np.zeros(1); bk=[]
    for p,q in zip(Q[:-1],Q[1:]):
        d=J(q[:,None]-p[None],axis=2); h=np.maximum(d-20,0)**3+d**2+C[None]; i=h.argmin(1); bk.append(i); C=h[np.arange(len(q)),i]
    i=0
    for k in range(len(Q)-1,0,-1): e[lo+k]=Q[k][i]; i=int(bk[k-1][i])
    A_[n]["e"]=e.tolist()
for n,d in arr.items():
    for _ in range(5):
        j=J(np.diff(d["e"],axis=0),axis=1); f=int(j.argmax())
        if j[f]<(36 if n=="deck3" else 65): break
        json.dump(A_,open(W/"arms.json","w")); smooth(n,max(0,f-9),min(NF-1,f+10)); k=J(np.diff(d["e"],axis=0),axis=1); print(n,"smooth at",f,j[f].round(),"->",k.max().round(),int(k.argmax()),flush=True)
json.dump(A_,open(W/"arms.json","w")); print("left",left)
