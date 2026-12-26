"""1本のリンクの両端の軸・節の長さの配分・角度の経路を GPU で探す。search.py <base.npz> <FoldXi> [候補数] [seed]
面までの距離の格子（骨ごと、4 mm）で、節の中心線が半径 R 以内に入らない経路を、単砲と二丁の両方で見つける。"""
import sys,json,time,os
import numpy as np,torch as th
from scipy.ndimage import distance_transform_edt
th.set_num_threads(2);th.set_grad_enabled(False)
t0=time.time();base,fold=sys.argv[1:3];n=int(sys.argv[3]) if len(sys.argv)>3 else 1500;seed=int(sys.argv[4]) if len(sys.argv)>4 else 0
d=np.load(base,allow_pickle=False);rng=np.random.default_rng(seed);dev='cuda';H=float(__import__('os').environ.get('HH',4));R=float(sys.argv[5]) if len(sys.argv)>5 else 6.5
A,B=fold+'_0',fold+'_1';pa=str(d['A|'+A][0]);P0=d['P|'+A]
if os.environ.get('PA'):
    pa=os.environ['PA'];v_=d['V|'+pa];P0=v_[np.linalg.norm(v_-v_.mean(0),axis=1).argmin()]+[0,0,0]
modes=('ToGatling','ToTwin');S=lambda c,k:d[f'S|{c}|{k}'];W=lambda c,k:d[f'B|{c}|{k}']
bodies=[k[2:] for k in d.files if k.startswith('V|') and k[2:] not in(A,B)]
# 相手側の骨と、もう一方の軸の位置
best=None
for k in bodies:
    if k.startswith(('H:','Fold','Bridge','Clevis','Barrel')):continue
    p=[];q=[]
    for c in modes:
        Ri=S(c,k)[:,:3,:3].transpose(0,2,1);p.append(np.einsum('nij,nj->ni',Ri,W(c,B)[:,:3,3]-S(c,k)[:,:3,3]));q.append(np.einsum('nij,nj->ni',Ri,W(c,B)[:,:3,2]))
    p=np.vstack(p);q=np.vstack(q);dp,dq=p-p.mean(0),q-q.mean(0);l=-(dp*dq).sum()/max((dq*dq).sum(),1e-12);r=abs(dp+l*dq).max()
    if best is None or r<best[0]:best=(r,k,l,(p+l*q).mean(0))
r,pb,L1,Q0=best;assert r<.05,best
L0=np.linalg.norm(W(modes[0],B)[0,:3,3]-W(modes[0],A)[0,:3,3])
def samples(k):
    v,f=d['V|'+k],d['F|'+k];t=v[f];e=np.linalg.norm(t[:,[1,2,0]]-t,axis=2).max(1);m=np.clip(np.ceil(e/3.).astype(int),1,120);out=[]
    for q in np.unique(m):
        i,j=np.meshgrid(np.arange(q+1),np.arange(q+1));o=(i+j)<=q;u=np.stack([i[o],j[o]],1)/q;w=np.c_[1-u.sum(1),u]
        out.append(np.einsum('sk,tkx->tsx',w,t[m==q]).reshape(-1,3))
    return np.vstack(out)
fld=[]
for k in bodies:
    p=samples(k);lo=p.min(0)-20;sh=np.ceil((p.max(0)+20-lo)/H).astype(int)+1;g=np.ones(sh,bool);g[tuple(((p-lo)/H).round().astype(int).T)]=0
    fld.append((k,th.tensor(np.minimum(distance_transform_edt(g)*H,20.),dtype=th.float32,device=dev),th.tensor(lo,dtype=th.float32,device=dev)))
T=lambda x:th.tensor(np.asarray(x),dtype=th.float32,device=dev)
F0=35;IX=[0,7,14,21,28,*range(35,145)];inv={c:{k:T(np.linalg.inv(S(c,k))[IX]) for k in bodies} for c in modes}
Sa={c:T(S(c,pa)[IX]) for c in modes};Sb={c:T(S(c,pb)[IX]) for c in modes}
import os
ST=float(os.environ.get('ST',6));NP=int(360/ST);ph=T(np.radians(np.arange(NP)*ST));ts=T(np.linspace(0,1,int(os.environ.get('NS',48))))
def geom(c,p,q,ratio,Ls=None):
    x=Sa[c][:,:3,:3]@p+Sa[c][:,:3,3];y=Sb[c][:,:3,:3]@q+Sb[c][:,:3,3];return x,y
FULL=(ph,ts,fld)
QUICK=(ph[::2],T(np.linspace(0,1,24)),[x for x in fld if x[0] in(pa,pb)])
arm=[k for k in bodies if not k.startswith(('H:','Fold','Bridge','Clevis','Core','Tray','BaseRail','Slide'))]
def wbox(c,f,ks):
    w=np.vstack([d['V|'+k]@S(c,k)[f][:3,:3].T+S(c,k)[f][:3,3] for k in ks]);return w.min(0),w.max(0)
BOX={(c,f):tuple(map(T,wbox(c,f,arm))) for c in modes for f in(F0,-1)}
NOW={(c,f):max(0,float(np.maximum(BOX[c,f][0].cpu().numpy()-wbox(c,f,[A,B])[0],wbox(c,f,[A,B])[1]-BOX[c,f][1].cpu().numpy()).max())) for c in modes for f in(F0,-1)}
if os.environ.get('LIM'):NOW={k:float(os.environ['LIM']) for k in NOW}
def table(c,p,q,l0,l1,mode=None,fs=slice(None)):
    ph,ts,fld=mode or FULL
    x,y=geom(c,p,q,0);x,y=x[fs],y[fs];ch=y-x;D=ch.norm(dim=1);ax=ch/D[:,None]
    al=(D*D+l0*l0-l1*l1)/(2*D);h2=l0*l0-al*al
    if h2.min()<9:return None
    rad=th.empty_like(ax);v=th.linalg.cross(ax[0],T([.358,.08,1.]));rad[0]=v/v.norm();a_=ax.cpu().numpy();r_=rad.cpu().numpy()
    for f in range(1,len(a_)):
        v=r_[f-1]-a_[f]*(r_[f-1]@a_[f]);r_[f]=v/np.linalg.norm(v)
    rad=T(r_);per=th.linalg.cross(ax,rad)
    dirn=rad[:,None]*ph.cos()[None,:,None]+per[:,None]*ph.sin()[None,:,None]
    e=(x+al[:,None]*ax)[:,None]+h2.sqrt()[:,None,None]*dirn
    pts=th.cat([x[:,None,None]+(e-x[:,None])[:,:,None]*ts[None,None,:,None],e[:,:,None]+(y[:,None]-e)[:,:,None]*ts[None,None,:,None]],2) # F,phi,96,3
    m=th.full(pts.shape[:2],20.,device=dev);F,K,M,_=pts.shape
    if os.environ.get('FLOOR'):
        nf=th.tensor(IX,device=dev)[fs]<120;y_=pts[...,1].amin(-1);m=th.where(nf[:,None]&(y_<5.5),th.minimum(m,R-.1-(5.5-y_)),m)
    out=th.zeros_like(m)
    for f in((F0,-1) if fs==slice(None) else (F0,)):
        lo,hi=BOX[c,f];o=th.maximum(lo-pts[-1 if f<0 else 0],pts[-1 if f<0 else 0]-hi).amax((-1,-2)).clamp(min=0);out[-1 if f<0 else 0]=(o-max(3.,NOW[c,f])).clamp(min=0)
        if f<0 and os.environ.get('END') and c=='ToGatling':
            z_=pts[-1][...,2];out[-1]=th.maximum(out[-1],(th.maximum(lo[2]-z_,z_-hi[2]).amax(-1)+float(os.environ['END'])).clamp(min=0))
    dx=th.cat([ts*l0,ts*l1+l0]);thin=float(os.environ.get('THIN',0))*((dx>9)&((dx-l0).abs()>9)&(dx<l0+l1-9))
    for k,g,lo in fld:
        I=inv[c][k][fs];o=(pts.reshape(F,-1,3)@I[:,:3,:3].transpose(1,2)+I[:,None,:3,3]-lo)/H;i=o.round().long();sh=th.tensor(g.shape,device=dev)
        ok=((i>=0)&(i<sh)).all(-1);i=i.clamp(min=0);i=th.minimum(i,sh-1);v=th.where(ok,g[i[...,0],i[...,1],i[...,2]],20.).view(F,K,M)
        # 自分の台座のすぐ脇（12 mm）は、軸そのものなので除く
        if k==pa:v=th.where(dx<12,20.,v)
        if k==pb:v=th.where(dx>l0+l1-12,20.,v)
        m=th.minimum(m,(v+thin).amin(-1))
    return th.where(out>0,th.minimum(m,R-.1-out*float(os.environ.get('BOXW',.05))),m)
def cost_to_go(m,vm=float(os.environ.get('VM',36))):
    # 後ろから解き、始めの向きごとの最小の費用を返す。格納中（始めの6点）は動かさない
    c=th.where(m<R,1e3+100*(R-m),20./(m-R+1.)).cpu().numpy();F,K=c.shape;s=int(vm/ST);D=c[-1].copy();B=np.zeros((F,K),int)
    for f in range(F-2,-1,-1):
        if f<5:D=D+c[f];continue
        # 回る途中の向きも、前半は手前のコマ、後半は次のコマで空いていること
        h0=np.where(c[f]>1e3,1e3,0.);h1=np.where(c[f+1]>1e3,1e3,0.);o=[]
        for k in range(-s,s+1):
            g=np.sign(k);sw=np.zeros(K)
            for u in range(1,abs(k)):sw=np.maximum(sw,np.roll(h0 if 2*u<=abs(k) else h1,-g*u))
            o.append(np.roll(D,-k)+(k*ST/12.)**2+sw)
        o=np.stack(o);a=o.argmin(0);D=o[a,np.arange(K)]+c[f];B[f]=a-s
    return D,B
def follow(B,i):
    q=[i];dl=[]
    for f in range(len(B)-1):k=B[f][q[-1]];dl.append(k);q.append((q[-1]+k)%B.shape[1])
    return np.array(q),np.array(dl)
GATE=slice(4,28)
def gate(p,q,l0,l1):
    for c in modes:
        m=table(c,p,q,l0,l1,(ph[::2],T(np.linspace(0,1,40)),fld),GATE)
        if m is None:return False
        ok=(m>=R-1.).cpu().numpy();a=ok[0].copy()
        for f in range(1,len(ok)):
            for _ in range(3):a=a|(np.roll(a,1)|np.roll(a,-1))
            a&=ok[f]
            if not a.any():return False
    return True
tried=[0,0]
def trial(p,q,ratio):
    p,q=T(p),T(q);g={c:geom(c,p,q,0) for c in modes};D=[(y-x).norm(dim=1) for x,y in g.values()];h=.505*max(float(v.max()) for v in D);dl=.5*ratio*min(float(v.min()) for v in D)
    l0,l1=h+dl,h-dl;res=[]
    if os.environ.get('GATE'):
        tried[0]+=1
        if not gate(p,q,l0,l1):return None
        tried[1]+=1
    if best_s[0]<1e9:
        b=0
        for c in modes:
            m=table(c,p,q,l0,l1,QUICK)
            if m is None:return None
            b+=int((~(m>=R-1.5).any(1)).sum())
            if b*1e3>best_s[0]:return None
    for c in modes:
        m=table(c,p,q,l0,l1)
        if m is None:return None
        fr=(m>=R).any(1);res.append((c,m,int((~fr).sum())))
        if best_s[0]<1e9 and res[-1][2]*1e3>best_s[0]:return None
    ds=[cost_to_go(m) for _,m,_ in res];tot=sum(d_ for d_,_ in ds);i0=int(tot.argmin());out=[(float(d_[i0]),*follow(B,i0)) for d_,B in ds];return sum(o[0] for o in out)+.5*max(0,l0+l1-L0-L1),l0,l1,[(c,o,m) for (c,m,_),o in zip(res,out)]
def near(k,p0,cnt,rad):
    v=np.unique(samples(k)[::7].round(0),axis=0);v=v[np.linalg.norm(v-p0,axis=1)<rad];v=v[rng.integers(len(v),size=cnt)];u=rng.normal(size=(cnt,3));u/=np.linalg.norm(u,axis=1)[:,None]
    v=v+u*rng.uniform(7,14,(cnt,1));g,lo=next((g,l) for a,g,l in fld if a==k);i=((T(v)-lo)/H).round().long();i=th.minimum(i.clamp(min=0),th.tensor(g.shape,device=dev)-1);dv=g[i[:,0],i[:,1],i[:,2]].cpu().numpy();return v[(dv>6)&(dv<15)]
best_s=[1e9];r0=(L0-L1)/min(min(np.linalg.norm((np.einsum('nij,j->ni',S(c,pb)[:,:3,:3],Q0)+S(c,pb)[:,:3,3])-(np.einsum('nij,j->ni',S(c,pa)[:,:3,:3],P0)+S(c,pa)[:,:3,3]),axis=1).min() for c in modes),1e9)
print(fold,'今の張り出し',{f'{c}{f}':round(v,1) for (c,f),v in NOW.items()},pa,P0.round(1),pb,Q0.round(1),'L',round(L0,2),round(L1,2),'ratio',round(r0,3),'fields %.0fs'%(time.time()-t0),flush=True)
def report(tag,p,q,ra,t):
    s,l0,l1,o=t;best_s[0]=s
    print('%s %.0f p %s q %s ratio %.2f L %.1f %.1f | '%(tag,s,p.round(1).tolist(),q.round(1).tolist(),ra,l0,l1)+' / '.join('%s 塞%d 当%d 最小余裕%.1f 最大%d度'%(c,int((m<R).all(1).sum()),int((m.cpu().numpy()[np.arange(len(w[1])),w[1]]<R).sum()),m.cpu().numpy()[np.arange(len(w[1])),w[1]].min(),abs(w[2]).max()*ST) for c,w,m in o),'%.0fs'%(time.time()-t0),[(c[2:5],[(IX[i]+1,int(w[1][i]*ST)) for i in np.flatnonzero(m.cpu().numpy()[np.arange(len(w[1])),w[1]]<R)][:6]) for c,w,m in o],flush=True)
    np.savez(f'.cache/ld1clear/{fold}-best{seed}.npz',p=p,q=q,ratio=ra,l0=l0,l1=l1,score=s,pa=pa,pb=pb,**{c+'_phi':np.r_[[w[1][0]*ST]*F0,np.cumsum(np.r_[w[1][0],w[2]])[5:]*ST].astype(float) for c,w,m in o})
t=None if os.environ.get('PA') else trial(P0,Q0,r0)
if t:report('今',P0,Q0,r0,t)
import os
if os.environ.get('WARM') and os.path.exists(f'.cache/ld1clear/{fold}-best.npz'):
    w=np.load(f'.cache/ld1clear/{fold}-best.npz');t=trial(w['p'],w['q'],float(w['ratio']))
    if t:P0,Q0,r0=w['p'],w['q'],float(w['ratio']);report('続き',P0,Q0,r0,t)
PA,QB=near(pa,P0,40000,float(os.environ.get('RAD',160))),near(pb,Q0,40000,float(os.environ.get('RAD',160)));cur=(P0,Q0,r0);done=0
if os.environ.get('LOS'):
    # 両端を結ぶ直線が塞がるコマの数で、軸の組を順位付けする
    np_,nq=260,260;X=near(pa,P0,4000,float(os.environ.get('RAD',450)));Y=near(pb,Q0,4000,float(os.environ.get('RAD',450)));X=X[rng.permutation(len(X))[:np_]];Y=Y[rng.permutation(len(Y))[:nq]];u=T(np.linspace(0,1,40));cnt=th.zeros(len(X),len(Y),device=dev);mx=th.zeros_like(cnt);use=[z for z in fld if not z[0].startswith(('H:','Fold','Bridge','Clevis'))]
    for c in modes:
        for f in range(0,110,3):
            x=T(X)@Sa[c][f,:3,:3].T+Sa[c][f,:3,3];y=T(Y)@Sb[c][f,:3,:3].T+Sb[c][f,:3,3];L=th.cdist(x,y);mx=th.maximum(mx,L)
            P=(x[:,None,None]+(y[None,:,None]-x[:,None,None])*u[None,None,:,None]).reshape(-1,3);s_=(u*L[...,None]).reshape(-1);e_=((1-u)*L[...,None]).reshape(-1);bad=th.zeros(len(P),dtype=th.bool,device=dev)
            for k,g,lo in use:
                I=inv[c][k][f];i=((P@I[:3,:3].T+I[:3,3]-lo)/H).round().long();sh=th.tensor(g.shape,device=dev);ok=((i>=0)&(i<sh)).all(-1);i=th.minimum(i.clamp(min=0),sh-1);b=ok&(g[i[:,0],i[:,1],i[:,2]]<R)
                if k==pa:b&=s_>12
                if k==pb:b&=e_>12
                bad|=b
            cnt+=bad.view(len(X),len(Y),-1).any(-1)
    rk=(cnt+mx/200).flatten().argsort()[:4000].cpu().numpy();print('見通し',cnt.min().item(),'/74 組',(cnt<=cnt.min()+1).sum().item(),'%.0fs'%(time.time()-t0),flush=True)
    for i in rk[rng.permutation(len(rk))] if seed%2 else rk:
        if time.time()-t0>float(sys.argv[6])*.7:break
        p,q=X[i//len(Y)],Y[i%len(Y)];ra=rng.uniform(-.4,.4);t=trial(p,q,ra);done+=1
        if t and t[0]<best_s[0]:cur=(p,q,ra);report('見'+str(done),p,q,ra,t)
    PA=np.vstack([X,near(pa,cur[0],4000,30)]);QB=np.vstack([Y,near(pb,cur[1],4000,30)])
while done<n and time.time()-t0<float(sys.argv[6] if len(sys.argv)>6 else 55):
    done+=1
    if done%3==0 or best_s[0]>5e3:p,q,ra=PA[rng.integers(len(PA))] if rng.random()<.8 else cur[0],QB[rng.integers(len(QB))] if rng.random()<.6 else cur[1],rng.uniform(-.5,.5)
    else:
        w=(PA,QB);pick=lambda X,z:(X[np.argsort(np.linalg.norm(X-z,axis=1))[:40]][rng.integers(min(40,len(X)))]);p=pick(PA,cur[0]) if rng.random()<.6 else cur[0];q=pick(QB,cur[1]) if rng.random()<.6 else cur[1];ra=float(np.clip(cur[2]+rng.normal()*.1,-.6,.6))
    t=trial(p,q,ra)
    if t and t[0]<best_s[0]:cur=(p,q,ra);report(str(done),p,q,ra,t)
print('END',fold,done,'門',tried,'best',best_s[0],'%.0fs'%(time.time()-t0))
