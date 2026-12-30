"""72TS4060 r11 の形と最終姿勢（mm、Z上、正面 -Y）。numpy だけ。"""
import numpy as np
from math import *
C=np.array([0,0,174.7]); RI,RB,RO=173.75,174.35,174.9; H=70.; YE=159.6
HUB0=np.array([0,87,97.]); HUB1=np.array([0,87,422.]); CC=np.array([0,87,600.021-174.78])
IV,SA,MI,ST,GR,GO,RE,SE=0,1,2,3,4,5,6,16
def unit(v): return v/np.linalg.norm(v,axis=-1,keepdims=True)
def between(a,b):                       # a を b へ向ける最短の回転
    a,b=unit(np.array(a,float)),unit(np.array(b,float)); c=a@b; v=np.cross(a,b)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
class Band:                             # X軸まわりの帯。a:x、b:角度
    def __init__(s,p0,p1,notch=0): s.p,s.n=(p0,p1),notch
    def dir(s,a,b):
        x=(2*np.asarray(a)-1)*H; w=np.radians(s.p[0]+np.asarray(b)*(s.p[1]-s.p[0])); cut=np.sqrt(np.maximum(0,11.2**2-x*x))/RO
        w=w-cut*b if s.n>0 else w+cut*(1-np.asarray(b)) if s.n<0 else w
        q=np.sqrt(RO*RO-x*x); return np.stack(np.broadcast_arrays(x,q*np.cos(w),q*np.sin(w)),-1)/RO
class Side:                             # 左右の面。a:y、b:水平から帯の縁まで
    def __init__(s,sx,y0,y1,t0,t1): s.s,s.y,s.t=sx,(y0,y1),(t0,t1)
    def dir(s,a,b):
        y=s.y[0]+np.asarray(a)*(s.y[1]-s.y[0]); q=np.sqrt(RO*RO-y*y); t=s.t[0]+np.asarray(b)*(s.t[1]-s.t[0]); th=t*np.arccos(H/q)
        return np.stack(np.broadcast_arrays(s.s*q*np.cos(th),y,q*np.sin(th)),-1)/RO
def grid(f,a0,a1,b0,b1,g,step):
    """端から g mm ずつ内へ入れた四角い範囲の方向の格子"""
    la=max(np.linalg.norm(f.dir(a1,.5)-f.dir(a0,.5))*RO,1); lb=max(np.linalg.norm(f.dir(.5,b1)-f.dir(.5,b0))*RO,1)
    n,m=max(2,int(la/step)+2),max(2,int(lb/step)+2); a=np.linspace(a0,a1,n); b=np.linspace(b0,b1,m); A,B=np.meshgrid(a,b)
    e=1e-4
    da=np.linalg.norm(f.dir(A+e,B)-f.dir(A-e,B),axis=-1)*RO/(2*e); db=np.linalg.norm(f.dir(A,B+e)-f.dir(A,B-e),axis=-1)*RO/(2*e)
    u=(A-a0)/(a1-a0)*2-1; w=(B-b0)/(b1-b0)*2-1
    A=A-u*np.minimum(g/np.maximum(da,1e-6),.3*(a1-a0)); B=B-w*np.minimum(g/np.maximum(db,1e-6),.3*(b1-b0)); return A,B
class Mesh:
    def __init__(s): s.v=[]; s.f={}; s.n=0
    def add(s,v,f,m): s.v.append(np.asarray(v,float).reshape(-1,3)); s.f.setdefault(m,[]).append(np.asarray(f).reshape(-1,3)+s.n); s.n+=len(s.v[-1])
    def done(s,o=0): return np.vstack(s.v)-o,{m:np.vstack(f) for m,f in s.f.items()}
def quads(h,w):
    p=(np.arange(h-1)[:,None]*w+np.arange(w-1)).ravel(); return np.vstack([np.c_[p,p+1,p+w+1],np.c_[p,p+w+1,p+w]])
def rim(h,w): return np.r_[np.arange(w-1),np.arange(h-1)*w+w-1,h*w-1-np.arange(w-1),(h-1-np.arange(h-1))*w]
def solid(M,f,rect,g,layers,mt,ms,mb=None,step=6):
    """layers: [(半径, 追加の内寄せ)...] 下から上。最後が表。mb があれば裏も閉じる"""
    ds=[]
    for r,i in layers:
        A,B=grid(f,*rect,g+i,step); ds.append(f.dir(A,B)*r)
    h,w=ds[0].shape[:2]; q=quads(h,w); top=ds[-1]
    if (np.cross(top[0,1]-top[0,0],top[1,0]-top[0,0])@top[0,0])<0: q=q[:,::-1]; flip=True
    else: flip=False
    M.add(top,q,mt); 
    if mb is not None: M.add(ds[0],q[:,::-1],mb)
    e=rim(h,w); n=len(e); k=np.arange(n); j=(k+1)%n
    for lo,hi in zip(ds,ds[1:]):
        F=np.vstack([np.c_[k,j,j+n],np.c_[k,j+n,k+n]]); M.add(np.vstack([lo.reshape(-1,3)[e],hi.reshape(-1,3)[e]]),F[:,::-1] if flip else F,ms)
def disc(M,f,a,b,r,m,h=RO,n=12,lo=RB,inner=None):
    d=f.dir(a,b); x=unit(np.cross(d,[.3,.5,.81])); y=np.cross(d,x); t=np.arange(n)*2*pi/n
    def ring(rr,R): o=(np.cos(t)[:,None]*x+np.sin(t)[:,None]*y)*rr; return o+d*np.sqrt(R*R-rr*rr)
    k=np.arange(n); j=(k+1)%n; V=np.vstack([ring(r,lo),ring(r,h-.2),ring(r-.25,h),[d*h]])
    M.add(V,np.vstack([np.c_[k,j,j+n],np.c_[k,j+n,k+n],np.c_[k+n,j+n,j+2*n],np.c_[k+n,j+2*n,k+2*n],np.c_[k+2*n,j+2*n,0*k+3*n]]),m)
G=.42; TILE=[(RB,0),(RO-.34,0),(RO-.12,.24)]
def tile(M,f,r,m,s=None): solid(M,f,r,G,TILE,m,ST if s is None else s)
def slots(M,f,r,n,along=0):
    a0,a1,b0,b1=r
    for i in range(n):
        q=(a0+(a1-a0)*i/n,a0+(a1-a0)*(i+.62)/n,b0,b1) if along==0 else (a0,a1,b0+(b1-b0)*i/n,b0+(b1-b0)*(i+.62)/n)
        solid(M,f,q,0,[(RB,0),(RO-.15,0),(RO,.12)],GR,GR)
def plate(kind,k,f):
    M=Mesh(); solid(M,f,(0,1,0,1),.16,[(RI,.12),(RB-.12,0),(RB,.1)],ST,ST,GR)
    if kind=="coil":
        if k==7:
            tile(M,f,(0,.075,0,1),SA); tile(M,f,(.075,.925,0,1),SE); tile(M,f,(.925,1,0,1),SA)
        else:
            tile(M,f,(0,.17,0,.5),IV); tile(M,f,(0,.17,.5,1),MI if k%2 else IV); tile(M,f,(.17,.80,0,1),IV); tile(M,f,(.80,.87,0,1),SA); tile(M,f,(.87,1,0,1),IV)
            disc(M,f,.085,.25,6.2,ST,RO-.06); disc(M,f,.085,.25,4.2,RE,RO,16)
            if k%2: slots(M,f,(.03,.14,.6,.92),4)
            else:
                for b in(.62,.88): disc(M,f,.05,b,1.6,GO); disc(M,f,.12,b,1.6,GO)
            for a in(.905,.965):
                for b in(.1,.9): disc(M,f,a,b,1.5,MI)
            for a,b in((.2,.1),(.2,.9),(.77,.1),(.77,.9)): disc(M,f,a,b,1.5,ST,RO,10,RO-.4)
    if kind=="keel":
        tile(M,f,(0,.12,0,1),IV); tile(M,f,(.12,.18,0,1),SA); tile(M,f,(.18,.82,0,1),IV); tile(M,f,(.82,.88,0,1),SA); tile(M,f,(.88,1,0,1),IV)
        for a in(.05,.95):
            for b in(.14,.86): disc(M,f,a,b,1.7,GO)
        slots(M,f,(.03,.09,.3,.7),5,1); slots(M,f,(.91,.97,.3,.7),5,1)
    end=k in(0,3); o=(k==3); fa=lambda a,b:(a,b) if not (k>=2) else (1-b,1-a)      # 前後で鏡
    if kind=="roof":
        for q,m in(((*fa(0,1),0,.10),SA),((*fa(.0,.30),.10,1),IV),((*fa(.30,1),.10,1),IV)): tile(M,f,q,m)
        for a in((.36,.64,.94) if not o else (.06,.36,.64)): disc(M,f,a,.17,1.7,GO)
        if not end: slots(M,f,(*fa(.5,.86),.52,.84),7); 
        else: disc(M,f,*((.72,.45) if k==0 else (.28,.45)),5,ST,RO-.06,16); disc(M,f,*((.72,.45) if k==0 else (.28,.45)),3.4,MI,RO,16)
    if kind=="skirt":
        for q,m in(((0,1,0,.12),MI),((0,1,.12,.20),RE),((*fa(0,.62),.20,1),IV),((*fa(.62,1),.20,1),IV)): tile(M,f,q,m)
        for a in((.40,.68,.95) if not o else (.05,.32,.60)): disc(M,f,a,.93 if not end else .8,1.7,GO)
        if not end: slots(M,f,(*fa(.70,.92),.42,.74),5)
    if kind=="hull":
        for q,m in(((0,1,0,.09),MI),((0,1,.09,.17),SA),((*fa(0,.5),.17,.62),IV),((*fa(.5,1),.17,.62),IV),((0,1,.62,1),IV)): tile(M,f,q,m)
        for a in((.3,.6,.93) if not o else (.07,.4,.7)): disc(M,f,a,.215,1.7,GO)
        if not end: slots(M,f,(*fa(.62,.90),.30,.52),6)
    if kind=="belly":
        for q,m in(((0,1,0,.3),SA),((0,1,.3,1),IV)): tile(M,f,q,m)
        for a in(.1,.5,.9): disc(M,f,a,.65,1.7,GO)
    return M
def box(M,lo,hi,m,ch=.6):
    lo,hi=np.array(lo,float),np.array(hi,float); v=[]
    c=min(ch,.3*(hi-lo).min()); s=(hi-lo)/2; o=(hi+lo)/2; pts=[]
    from itertools import product
    P=[];N=[]
    for ax in range(3):
        for sg in(-1,1):
            u,w=[i for i in range(3) if i!=ax]
            for a,b in((-1,-1),(1,-1),(1,1),(-1,1)):
                p=np.zeros(3); p[ax]=sg*s[ax]; p[u]=a*(s[u]-c); p[w]=b*(s[w]-c); P.append(p)
    P=np.array(P); hull(M,P+o,m)
def hull(M,P,m):
    from scipy.spatial import ConvexHull
    h=ConvexHull(P); f=h.simplices.copy(); c=P.mean(0); n=np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]); bad=((P[f[:,0]]-c)*n).sum(1)<0; f[bad]=f[bad][:,::-1]; M.add(P,f,m)
def cyl(M,a,b,r,m,n=16,ch=.5):
    a,b=np.array(a,float),np.array(b,float); d=unit(b-a); x=unit(np.cross(d,[.31,.52,.79])); y=np.cross(d,x); t=np.arange(n)*2*pi/n
    R=np.cos(t)[:,None]*x+np.sin(t)[:,None]*y; hull(M,np.vstack([a+R*(r-ch),a+d*ch+R*r,b-d*ch+R*r,b+R*(r-ch)]),m)
# ---- 板の一覧: 名前, 種類, 面, 球での代表点, 最終の回転, 最終の代表点, 寄せる向き ----
YS=[-YE,-80,0,80,YE]
def plates():
    out=[]
    for k in range(14):
        a=-60+20*k; f=Band(a,a+20); d=f.dir(.5,.5); out.append((f"Coil{k:02}","coil",k,f,d*RI,np.eye(3),CC+d*RI,d))
    for k,(a,b,n,y) in enumerate(((220,243.6,0,-80.8),(243.6,270,1,-4.6),(270,285,-1,58.3),(285,300,0,126))):
        f=Band(a,b,n); w=radians((a+b)/2); d=np.array([0,cos(w),sin(w)]); t=(pi/2-w); R=np.array([[1,0,0],[0,cos(t),-sin(t)],[0,sin(t),cos(t)]])
        out.append((f"Deck{k}","keel",k,f,d*RI,R,np.array([0,y,186-RO+RI]),np.array([0,0,1.])))
    for sx in(1,-1):
        for k in range(4):
            y0,y1=YS[k],YS[k+1]; ym=(y0+y1)/2; r=sqrt(RI**2-ym**2); mm=acos(H/r); sg=1 if ym>0 else -1; far=abs(ym)>60; Y=(139 if far else 46)*sg; e=.22 if far else 0; z=0
            for part,t0,t1 in(("roof",.5,1),("skirt",0,.5)):
                th=mm*(t0+t1)/2; d=np.array([sx*r*cos(th),ym,r*sin(th)]); f=Side(sx,y0,y1,t0,t1)
                if part=="roof": q=(between(d,(sx*.10,0,1)),np.array([sx*(168 if far else 180),Y,150]),np.array([0,0,1.]))
                else: q=(between(d,(sx,sg*e,.12)),np.array([sx*(226-e*20),Y,84+e*40]),np.array([sx,0,0.]))
                out.append((f"{part.title()}{'LR'[sx>0]}{k}",part,k,f,d,*q))
            tc=.82 if not far else 1; f=Side(sx,y0,y1,0,-tc); d=np.array([sx*r*.7,ym,-r*.7]); out.append((f"Hull{'LR'[sx>0]}{k}","hull",k,f,d,np.eye(3),C+d+[-sx*(42 if far else 52),22 if k==3 else 18*sg,4],np.array([0,0,1.])))
            if not far:
                f=Side(sx,y0,y1,-tc,-1); d=f.dir(.5,.5)*RI; out.append((f"Belly{'LR'[sx>0]}{k}","belly",k,f,d,np.eye(3),C+d+[-sx*20,18*sg,0],np.array([0,0,1.])))
    return out
if __name__=="__main__":
    n=0; big=0
    for p in plates():
        v,f=plate(p[1],p[2],p[3]).done(); n+=sum(map(len,f.values())); big=max(big,np.linalg.norm(v,axis=1).max()); lo=np.linalg.norm(v,axis=1).min()
        assert big<=RO+1e-6 and lo>=RI-.01,(p[0],big,lo); assert (v[:,2]+C[2]).min()>-.001,(p[0],v[:,2].min()+C[2])
    print(len(plates()),"plates",n,"tris, r<=",big)
