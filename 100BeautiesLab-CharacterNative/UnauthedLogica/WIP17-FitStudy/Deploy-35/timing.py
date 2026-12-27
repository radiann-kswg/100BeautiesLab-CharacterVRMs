"""py -3.12 -B timing.py <機番>...  変形の時刻配分と体の上下を決める → timing.json
部品どうしの位置関係は変えず、元の時刻 h をコマ t に割り当て直す(全部品で共通・逆戻りなし)。
速い所と、支える部品が切り替わる所に時間を回し、F76〜88 の待ち時間を使う。体の高さは床を割らず、加速が小さく、浮きが少ない線にする。
入力 .cache/detail/<機番>.npz (dump.py)。単位 mm・コマ。"""
import sys,json,numpy as np
from pathlib import Path
from scipy.interpolate import PchipInterpolator as Pchip, interp1d
from scipy.optimize import minimize, linprog
here=Path(__file__).resolve().parent; cache=here.parents[3]/'.cache/detail'; T=np.arange(88.); K=np.linspace(0,87,24); HOP=0.   # HOP: 支えが移る瞬間の、コマの間の浮きを嫌う重み
def need_floor(f): # 床からの高さの目標。F1 の高さから下り、いったん下りたら浮かせない(280 だけ 16mm の浮上)
    g=np.minimum(f,16 if f[87]>10 else 99); return np.minimum.accumulate(g) if f[87]<1 else g
def warp(p):
    s=np.exp(np.interp(np.linspace(0,87,871),K,p)); t=np.r_[0,np.cumsum((1/s[1:]+1/s[:-1])/2)]; return np.interp(T,t/t[-1]*87,np.linspace(0,87,871))
def height(need,A,lift):
    """y>=need, |2階差分|<=A, 両端は need。浮きの最大と合計を小さくする"""
    n=len(need); D2=np.zeros((n-2,n+1)); 
    for i in range(n-2): D2[i,i:i+3]=1,-2,1
    e=np.c_[np.eye(n),-np.ones(n)]
    r=linprog(np.r_[np.ones(n)*.02,1],A_ub=np.vstack([D2,-D2,e]),b_ub=np.r_[np.full(2*(n-2),A),need],bounds=[(a,a if i in(0,n-1) else None) for i,a in enumerate(need)]+[(0,lift)]); return r.x[:n] if r.status==0 else None
sys.path.insert(0,str(Path(__file__).resolve().parent)); from fuse import groups   # 元の動きで互いに動かない骨の組
def pose(z,h):
    """決めた時刻での全骨の姿勢。一緒に動く骨は一体のまま、ほかは親から見て、ねじの動き(関節なら円弧)で補う"""
    from scipy.spatial.transform import RigidTransform as X
    D,R,par=z['D'][:88],z['R'],z['par']; g=groups(D); a=np.minimum(h.astype(int),86); u=h-a; memo={}
    def dep(i): return 0 if par[i]<0 else 1+dep(par[i])
    best={c:min(np.flatnonzero(g==c),key=dep) for c in set(g)}
    def fix(M): U,_,Vt=np.linalg.svd(M[:,:3,:3]); M=M.copy(); M[:,:3,:3]=U@Vt; return M
    def get(i):
        if i not in memo:
            b=best[g[i]]; p=par[i]
            if b!=i: memo[i]=get(b)@fix(np.linalg.inv(D[:1,b])@D[:1,i])
            else:
                L=fix(D[:,i] if p<0 else np.linalg.inv(D[:,p])@D[:,i]); d=X.from_matrix(np.linalg.inv(L[a])@L[a+1]).as_exp_coords(); M=L[a]@X.from_exp_coords(d*u[:,None]).as_matrix(); memo[i]=M if p<0 else get(p)@M
        return memo[i]
    return np.stack([get(i) for i in range(len(par))],1)
def play(W,par,u,R):
    """再生と同じ補い方(親から見た位置は直線、向きは球面)で、キー k と k+1 の間 u の姿勢を返す"""
    from scipy.spatial.transform import Rotation as Q
    D,W=W,W@R; n=W.shape[1]; out=np.empty((len(W)-1,n,4,4)); done=set()   # 骨の姿勢は 動き×静止姿。位置を補う起点は骨の付け根
    while len(done)<n:
        for i,p in enumerate(par):
            if i in done or (p>=0 and p not in done): continue
            L=W[:,i] if p<0 else np.linalg.inv(W[:,p])@W[:,i]; a=Q.from_matrix(L[:-1,:3,:3]); M=np.tile(np.eye(4),(len(W)-1,1,1))
            M[:,:3,:3]=(a*Q.from_rotvec((a.inv()*Q.from_matrix(L[1:,:3,:3])).as_rotvec()*u)).as_matrix(); M[:,:3,3]=L[:-1,:3,3]*(1-u)+L[1:,:3,3]*u; out[:,i]=M if p<0 else out[:,p]@M; done.add(i)
    return out@np.linalg.inv(R)
def settle(z,W,par,eps=.002,steps=8):
    """コマの間(1/8 刻み)も床を割らないよう、キーの体の高さを足す。F1 と F88 は動かさない"""
    from scipy.spatial import ConvexHull
    V,off,own,R=z['V'],z['off'],z['own'],z['R']; H=[]
    for i in np.unique(own):
        v=np.vstack([V[a:b] for a,b,o in zip(off,off[1:],own) if o==i]); H.append((i,v[ConvexHull(v,qhull_options='QJ').vertices]))
    fl=lambda M: np.min([(v@M[:,i,1,:3].T).min(0)+M[:,i,1,3] for i,v in H],0); W=W.copy(); total=np.zeros(88)
    for it in range(12):
        add=np.zeros(88); d=np.clip(eps-fl(W),0,None); d[[0,87]]=0; add=np.maximum(add,d); low=float(fl(W)[1:87].min())
        for k in range(1,steps):
            u=k/steps; d=np.clip(eps-fl(play(W,par,u,R)),0,None); low=min(low,float((eps-d).min()) if d.any() else low)
            wl=np.where(np.arange(87)==0,0,1-u); wr=np.where(np.arange(87)==86,0,u); s=wl+wr; add[:87]=np.maximum(add[:87],np.where(wl>0,d/s,0)); add[1:]=np.maximum(add[1:],np.where(wr>0,d/s,0))
        if add.max()<1e-5: break
        W[:,:,1,3]+=add[:,None]; total+=add
    return W,total
def drift(D,W,par,R):
    """元の動きで一緒に動く骨どうしが、コマの間(1/2)でずれる最大 mm"""
    g=groups(D); M=play(W,par,.5,R); worst=0.
    for i in np.flatnonzero(g!=np.arange(len(g))):
        a=np.linalg.inv(M[:,g[i]])@M[:,i]; b=np.linalg.inv(W[:-1,g[i]])@W[:-1,i]; worst=max(worst,float(np.linalg.norm(a[:,:3,3]-b[:,:3,3],axis=1).max()))
    return round(worst,4)
def solve(n):
    z=np.load(cache/f'{n}.npz'); D,V,off,own=z['D'][:88],z['V'],z['off'],z['own']; hip=list(z['bones']).index('hips'); need=D[:,hip,1,3]-z['floor'][:88]+need_floor(z['floor'][:88]); need=need-need[0]
    P=[]
    for i in np.unique(own):   # 骨ごとに、互いに遠い 6 点で動きを代表させる
        v=np.vstack([V[a:b] for a,b,o in zip(off,off[1:],own) if o==i]); P.append(np.einsum('tij,kj->tki',D[:,i,:3,:3],v[np.r_[v.argmin(0),v.argmax(0)]])+D[:,i,None,:3,3])
    P=np.concatenate(P,1); P[:,:,1]-=D[:,hip,1,3][:,None]; Pi=Pchip(T,P); Ni=interp1d(T,need)
    acc=lambda q: np.linalg.norm(q[2:]-2*q[1:-1]+q[:-2],axis=-1)
    def J(p):
        h=warp(p); a=acc(Pi(h)).max(1); y=Ni(h); b=np.abs(y[2:]-2*y[1:-1]+y[:-2]); return np.mean(a**6)**(1/6)+.5*np.mean(b**6)**(1/6)+.02*np.square(np.diff(p)).sum()*10+.05*np.square(p-p.mean()).sum()+HOP*np.mean(np.clip((y[1:]+y[:-1])/2-Ni((h[1:]+h[:-1])/2),0,None)**6)**(1/6)
    v=np.linalg.norm(np.diff(P,axis=0),axis=2).max(1); p=-np.log(np.interp(K,T[1:]-.5,np.convolve(np.pad(v,3,'edge'),np.ones(7)/7,'valid'))+12); p-=p.mean()
    r=minimize(J,p,method='L-BFGS-B',options=dict(maxiter=60)); h=warp(r.x)
    # 体の高さは、補った後の姿勢の実際の下端から決める。コマの間で足が入れ替わる分も見て、隣どうしの高い方に合わせる
    X=pose(z,h); hy=X[:,hip,1,3].copy(); low=lambda M: np.min([(V[a:b]@M[:,j,1,:3].T).min(0)+M[:,j,1,3]-M[:,hip,1,3] for a,b,j in zip(off,off[1:],own)],0)
    mid=pose(z,(h[1:]+h[:-1])/2); g=interp1d(T,need_floor(z['floor'][:88])); y=g(h)-low(X); ym=g((h[1:]+h[:-1])/2)-low(mid); d=np.clip(ym-(y[1:]+y[:-1])/2,0,None); y[1:-1]+=np.maximum(d[:-1],d[1:]); y0=y[0]; y=y-y0
    best=None
    for lift in (4,8,12,16,24,40):
        for A in (6,8,10,12,14,17):
            q=height(y,A,lift)
            if q is not None: best=(lift,A,q); break
        if best: break
    lift,A,q=best; W=X.copy(); W[:,:,1,3]+=(y0+q-hy)[:,None]; W[0],W[87]=D[0],D[87]; par2=z['par2'] if 'par2' in z else z['par']; before=drift(D,W,z['par'],z['R']); W,up=settle(z,W,par2); i=np.minimum(np.arange(205),204-np.arange(205)).clip(0,87); np.save(cache/f'{n}-out.npy',W[i])
    X=Pi(h); X[:,:,1]+=q[:,None]; X0=P.copy(); X0[:,:,1]+=(D[:,hip,1,3]-D[0,hip,1,3])[:,None]
    sp=lambda x: np.linalg.norm(np.diff(x,axis=0),axis=2).max()
    out=dict(source_frame=h.round(4).tolist(),body_y=q.round(4).tolist(),accel_max=[round(float(acc(X0).max()),1),round(float(acc(X).max()),1)],speed_max=[round(float(sp(X0)),1),round(float(sp(X)),1)],body_accel=[round(float(np.abs(np.diff(X0[:,0,1]-P[:,0,1],2)).max()),1),round(float(np.abs(np.diff(q,2)).max()),1)],lift_max=round(float((q-y).max()),2),lift_frames=int((q-y>1).sum()),settle_max=round(float(up.max()),4),between_key_drift=[before,drift(D,W,par2,z['R'])])
    print(n,{k:v for k,v in out.items() if k not in('source_frame','body_y')},'\n h',h.round(1).tolist(),'\n 加速',acc(X).max(1).round(0).astype(int).tolist(),flush=True); return out
if __name__=='__main__':
    f=here/'timing.json'; o=json.loads(f.read_text('utf8')) if f.exists() else {}
    for n in sys.argv[1:]: o[n]=solve(n)
    f.write_text(json.dumps(o,ensure_ascii=False,indent=1),encoding='utf8')
