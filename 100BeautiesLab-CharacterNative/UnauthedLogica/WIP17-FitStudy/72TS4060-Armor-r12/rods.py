"""arms.json・links.json から、支える腕と板どうしのつなぎの部品を作る：[(名前,Mesh,位置(103,3),回転)]"""
from rig import *
import json,re
def carry(D,z0=None):                      # 局所 +Z を向き D(103,3) へ。前のコマからの最小の回転でつなぐ
    q=Ro.from_matrix(between((0,0,1),D[0])); o=[q]
    for a,b in zip(D[:-1],D[1:]):
        c=np.cross(a,b); s=np.linalg.norm(c); q=(Ro.from_rotvec(c/s*atan2(s,a@b)) if s>1e-9 else Ro.identity())*q; o.append(q)
    return Ro.concatenate(o)
unit=lambda x:x/np.linalg.norm(x,axis=-1,keepdims=True)
def rod(nm,P,Q,Lt,n,r0,dr,mats,sides,end=None):
    d=Q-P; l=np.linalg.norm(d,axis=1); d=d/l[:,None]; R=carry(d); st=(l-Lt)/(n-1); assert st.min()>-.01 and st.max()<Lt-1.5,(nm,st.min(),st.max(),Lt); o=[]
    for i in range(n):
        M=Mesh(); tube(M,0.02*i,Lt-.02*(n-1-i),r0-dr*i,mats[i%len(mats)],sides)
        if end and i==n-1: end(M,Lt)
        o.append((f"{nm}{i}",M,P+d*(st*i)[:,None],R))
    return o
def pad(nm,P,N,r,m,h=2.6,pin=0):
    M=Mesh(); z=1.7 if pin else -.15             # pin: 細い軸で浮かせ、隣の伸縮段に触れさせない
    if pin: cyl(M,(0,0,-.4),(0,0,1.75),.65,m,10,.1)
    cyl(M,(0,0,z),(0,0,h),r,m,14,.4); cyl(M,(0,0,h),(0,0,h+.9),r*.62,GO,12,.25); return [(nm,M,P,carry(unit(N)))]
def ball(M,z,r,m): cyl(M,(-r*.8,0,z),(r*.8,0,z),r,m,12,.5)
def rods():
    out=[]; A=json.load(open("arms.json")); Z=np.load("poses.npz")
    for g,d in A.items():
        a,e,b,na,nb=(np.array(d[k]) for k in("a","e","b","na","nb")); s1,s2=d["s"]
        for nm,x in((g,1),(g+"L",-1)) if g in("hullF","hullB","wing","bellyF","bellyB") else((g,1),):
            k=np.array([x,1,1]); a1=a+unit(na)*4.2; b1=b+unit(nb)*3.4; r_=3.1 if g=="wing" else 3.4
            out+=rod(f"Arm__{nm}__a",a1*k,e*k,s1-2.,7,(2.3 if g in("coilF","hullF") else 2.75),(.17 if g in("coilF","hullF") else .24),[ST,MI],10,lambda M,z:ball(M,z,2.4,RE)); out+=rod(f"Arm__{nm}__b",e*k,b1*k,s2-2.,7,2.6,.23,[ST,MI],10,lambda M,z:ball(M,z,2.4,GO)); out+=pad(f"Arm__{nm}__base",a*k,na*k,r_,ST,3.4,1); out+=pad(f"Arm__{nm}__pad",b*k,nb*k,2.9,ST)
    for pr,ls in json.load(open("links.json")).items():
        for j,l in enumerate(ls):
            for x in((1,) if "Coil" in pr else(1,-1)):
                k=np.array([x,1,1]); w=[];K=pr.replace(" ","-"); K=K if x>0 else re.sub(r"R(?=\d)","L",K)
                for (loc,u),q in zip(l["foot"],pr.split()):
                    R,p=Z[q+"_R"],Z[q+"_p"]; foot=R@np.array(loc)+p; n=R@np.array(u); w.append(foot+n*l["h"]); M=Mesh(); cyl(M,(0,0,.02),(0,0,l["h"]+1.3),2.2,ST,10,.3); out.append((f"Link__{K}__{j}{'ab'[len(w)-1]}",M,foot*k,carry(unit(n*k))))
                n=1 if l["hi"]-l["lo"]<.01 else 4
                if n==1:
                    M=Mesh(); D=w[1]-w[0]; L=np.linalg.norm(D[0]); cyl(M,(0,0,0),(0,0,L),1.3,MI,10,.3); out.append((f"Link__{K}__{j}r",M,w[0]*k,carry(unit(D*k))))
                else: out+=rod(f"Link__{K}__{j}r",w[0]*k,w[1]*k,l["lo"]-.1,4,1.3,.14,[MI,ST],10)
    return out
