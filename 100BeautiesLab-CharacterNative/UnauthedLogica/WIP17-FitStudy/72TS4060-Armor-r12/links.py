"""組の中の隣り合う板を、内側の短い伸縮棒でつなぐ。links.json へ"""
import sys; from pathlib import Path
s_=open(Path(sys.argv[sys.argv.index("--")+1])/"arms3.py",encoding="utf8").read(); exec(s_[:s_.index("for n,d in {**EXT")]); CL=1.7; MX=np.array([-1.,1,1])
for d in json.load(open(W/"arms.json")).items():
    assert d[1]["bad"]==0,d[0]; add(d[1]); d[0] in SY and others.append(tuple(np.array(d[1][k])*[-1,1,1] for k in"aeb"))
C0=np.array([0,0,174.7]); PR=["RoofR0 RoofR1","RoofR0 SkirtR0","RoofR2 RoofR3","SkirtR3 RoofR3"] if TAG=="one" else ["HullR0 HullR1","HullR1 BellyR1","HullR2 HullR3","HullR2 BellyR2","RoofR0 RoofR1","RoofR1 RoofR2","RoofR2 RoofR3","SkirtR0 SkirtR1","SkirtR1 SkirtR2","SkirtR2 SkirtR3","RoofR1 SkirtR1","RoofR2 SkirtR2"]+[f"Coil{i:02d} Coil{i+1:02d}" for i in(0,1,2,3,5,6,7,8,10,11,12)]
ALL={p["name"]:None for p in PL}
def clear(q,x):                            # 足の中心 x(球座標) が、ほかの板の縁から離れているか
    return min(np.linalg.norm(ALL[n]-x,axis=1).min() for n in ALL if n!=q["name"])>3.6
def shell(p):                              # 内側の面の点（球の座標）
    v=p["cv"]+p["c"]-C0; r=np.linalg.norm(v,axis=1); return np.unique(v[(r>173.5)&(r<174.2)].round(1),axis=0)
def foot_free(f,p,q):                     # 足（半径2.2）が自分の板のほかに触れないか
    global CL
    k=CL; CL=2.7; ok=free(f,p,q+(q-p)/np.linalg.norm(q-p)*1.4,.6,0.); CL=k; return ok
for p in PL: ALL[p["name"]]=shell(p)
out=json.load(open(W/"links.json")) if TAG=="one" else {}; LS=[]
if TAG=="one":
    for pr,ls in out.items():
        for l in ls: LS.append([Z[q+"_p"]+np.einsum("fij,j->fi",Z[q+"_R"],np.array(c)+np.array(u)*l["h"]) for (c,u),q in zip(l["foot"],pr.split())])
for pr in PR:
    A_,B_=(by[x] for x in pr.split()); va,vb=shell(A_),shell(B_); D_=np.linalg.norm(va[:,None]-vb[None],axis=2); ia=np.where(D_.min(1)<(6 if TAG!='one' else 9))[0]; ca,cb=va.mean(0),vb.mean(0); best=None; got=[]
    for h in(3.2,4.5,6.5,9.):
        for ins in((9,14,20,28) if TAG!='one' else (7,9,12,16,22,30)):
            for i in ia[rng.permutation(len(ia))[:(24 if TAG!='one' else 200)]]:
                e=va[i]; n=-e/np.linalg.norm(e); P2=[]
                for q,c in((A_,ca),(B_,cb)):
                    t=(cb-ca if q is B_ else ca-cb); t=t-n*(t@n); t/=np.linalg.norm(t); x=e+t*ins; x=x/np.linalg.norm(x)*173.75; P2.append(x)
                if not(clear(A_,P2[0]) and clear(B_,P2[1])): continue
                w=[];foot=[];fw=[];side="Coil" not in pr
                for q,x in zip((A_,B_),P2):
                    l=x+C0-q["c"]; u=-x/np.linalg.norm(x); R=Z[q["name"]+"_R"]; w.append(R@(l+u*h)+Z[q["name"]+"_p"]); foot.append((l,u)); fw.append(R@l+Z[q["name"]+"_p"])
                L=np.linalg.norm(w[0]-w[1],axis=1)
                if L.max()/L.min()>(3.6 if TAG!='one' else 5.) or L.min()<9: continue
                ok=True
                for f in ORD:
                    if side and not free(f,w[0][f]*MX,w[1][f]*MX,.1,.1): ok=False; break
                    if not all(foot_free(f,ft[f],x[f]) and (not side or foot_free(f,ft[f]*MX,x[f]*MX)) for ft,x in zip(fw,w)): ok=False; break
                    if not free(f,w[0][f],w[1][f],.1,.1) or any(segd(w[0][f][None],w[1][f][None],u[f],v[f])[0]<4.6 for u,v in LS): ok=False; break
                    for oa,oe,ob in others:
                        if min(segd(w[0][f][None],w[1][f][None],oa[f],oe[f])[0],segd(w[0][f][None],w[1][f][None],oe[f],ob[f])[0])<5.4: ok=False; break
                    if not ok: break
                if ok: got.append((L.max(),h,ins,foot,L.min(),e,w))
            if len(got)>1: break
        if len(got)>1: break
    got.sort(key=lambda g:g[0]); use=[]
    if got:
        a=got[0]; use=[a]; far=max(got,key=lambda g:np.linalg.norm(g[5]-a[5]))
        if np.linalg.norm(far[5]-a[5])>25: use.append(far)
    for g in use:
        LS.append(g[6]); pass
    print(pr,len(got),[(round(g[4],1),round(g[0],1),g[1],g[2]) for g in use],flush=True)
    out[pr]=[dict(h=g[1],lo=float(g[4]),hi=float(g[0]),foot=[[l.tolist(),u.tolist()] for l,u in g[3]]) for g in use]
json.dump(out,open(W/"links.json","w")); print("time",round(time.time()-T0))
