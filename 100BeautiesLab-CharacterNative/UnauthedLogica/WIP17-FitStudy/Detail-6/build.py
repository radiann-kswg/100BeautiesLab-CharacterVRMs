"""blender -b --factory-startup --python-exit-code 1 -P build.py -- dump|write <機番>...
通常6機(00・07・14・20・112・225)の作り込み。元の原本は src.py。計算は mm、x=左右 y=上 z=前。
 底の受け  骨盤の下に、コアの球面(半径 174.3)に沿う板と二本の縁を足す。通り道は room.py で確かめた範囲だけ使う
 足裏      底面を 1.8mm 上げ、同じ厚みの踏み面の桟を並べる(身長と接地面は変わらない)
 接地      足の前後の底が同時に床へ着くよう、着地の間だけ全身を前後へわずかに傾ける
 dump のあと timing.py が時刻配分と体の高さを決め、write が姿勢キーへ書く。拡縮キー・シェイプキーは使わない"""
import bpy,sys,numpy as np
from pathlib import Path
from mathutils.geometry import convex_hull_2d
here=Path(__file__).resolve().parent; sys.dont_write_bytecode=True; sys.path.insert(0,str(here))
import src,importlib.util
sys.path.insert(0,str(here.parent/'Deploy-35')); import fuse
_s=importlib.util.spec_from_file_location('n35',here.parent/'Normal-35/build.py'); B=importlib.util.module_from_spec(_s); _s.loader.exec_module(B)   # 同じ名前の build.py なので場所で読む
C=np.array([0,174.7,0]); R=174.3
# 底の受け (x の半幅, z の始め, z の終わり)。二脚は股の間の細い板と、前の幅広い板に分ける
PLATE={**{n:[(76,-43,43),(20,45,72),(20,-72,-45)] for n in ('00','112')},**{n:[(14,-50,34),(72,37,66)] for n in ('07','14','20')},'225':[(21,43,68)]}
CAP={'225':24.}      # 骨盤の下へ出してよい深さ(脚とゲートの通り道)
LAND={'00':(42,54),'112':(42,54),'07':(47,54),'225':(54,60)}   # 傾きを入れ始めるコマと戻し終えるコマ
def add(m,like,name,w,f,mat=None):
    """like と同じ骨に付く新しい部品を、F1 の姿の座標 w で足す"""
    o=bpy.data.objects[like].copy(); me=bpy.data.meshes.new(name); me.from_pydata(w.tolist(),[],[tuple(map(int,x)) for x in f]); me.materials.append(mat or bpy.data.objects[like].data.materials[0])
    bpy.context.scene.collection.objects.link(o); o.name=name; o.data=me; vg=bpy.data.objects[like].vertex_groups[0].name; o.vertex_groups.clear(); o.vertex_groups.new(name=vg).add(range(len(w)),1,'REPLACE')
    me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(30)); m.obs.append(o); m.ob[o.name]=m.ix[vg]; m.V[o.name]=np.zeros_like(w); return o.name
def slab(top,fn,xs,zs):
    """格子の下面 fn(x,z) と平らな上面 top を閉じた板にする"""
    X,Z=np.meshgrid(xs,zs,indexing='ij'); a,b=len(xs),len(zs); lo=np.c_[X.ravel(),fn(X,Z).ravel(),Z.ravel()]; hi=lo.copy(); hi[:,1]=np.maximum(top,lo[:,1]+.4); v=np.vstack([lo,hi]); i=lambda p,q,k=0:p*b+q+k*a*b
    f=[]
    for p in range(a-1):
        for q in range(b-1): f+=[(i(p,q),i(p+1,q),i(p+1,q+1),i(p,q+1)),(i(p,q,1),i(p,q+1,1),i(p+1,q+1,1),i(p+1,q,1))]
    for p in range(a-1): f+=[(i(p,0),i(p,0,1),i(p+1,0,1),i(p+1,0)),(i(p,b-1),i(p+1,b-1),i(p+1,b-1,1),i(p,b-1,1))]
    for q in range(b-1): f+=[(i(0,q),i(0,q+1),i(0,q+1,1),i(0,q,1)),(i(a-1,q),i(a-1,q,1),i(a-1,q+1,1),i(a-1,q+1))]
    return v,f
def grid(a,b,extra,h=5.):
    k=sorted({a,a+1.2,a+3,b-3,b-1.2,b,*[x for x in extra if a+3<x<b-3]}); out=[k[0]]
    for x in k[1:]: n=max(1,int(np.ceil((x-out[-1])/h))); out+=list(np.linspace(out[-1],x,n+1)[1:])
    return np.array(out)
def belly(m):
    pel=next(o for o in m.ob if o.startswith('Armour pelvis G')); y0=min(m.at(o,1)[:,1].min() for o in m.parts([m.ob[pel]]))
    for k,(hx,z0,z1) in enumerate(PLATE[m.n]):
        rail=[z for z in (-10,10) if z0<z<z1] or [(z0+z1)/2]; xs=grid(-hx,hx,()); zs=grid(z0,z1,()); cap=y0-CAP.get(m.n,99)
        def fn(x,z,d=1.6):   # d だけ球面より内側。縁は 3mm の丸み
            e=np.minimum(np.minimum(x+hx,hx-x),np.minimum(z-z0,z1-z)); q=R-d-2.2*np.clip(1-e/3,0,1)**2; y=C[1]-np.sqrt(np.maximum(q*q-x*x-z*z,1)); return np.minimum(np.maximum(y,cap+R-q),y0+.6)
        w,f=slab(y0+1.2,fn,xs,zs); n=len(w)//2; cut=w[:n,1]>y0+.5; h=np.hypot(w[:,0],w[:,2]); hm=np.sqrt(R*R-(C[1]-y0-.6)**2); w[:,[0,2]]*=np.minimum(1,hm/np.maximum(h,1))[:,None]
        w[n:,1]=y0+1.2; dead=np.r_[cut,cut]; f=[q for q in f if not dead[list(q)].all()]; use=np.unique(np.concatenate(f)); ix=np.full(len(w),-1); ix[use]=range(len(use)); w=w[use]; f=[tuple(ix[list(q)]) for q in f]   # 球の外へ出る角は落とす
        o=add(m,pel,f'Armour belly rest {k+1}',w,f); m.put(o,1,w); print(m.n,o,'下端',round(w[:,1].min(),2),'深さ',round(y0-w[:,1].min(),1),'半径',round(np.linalg.norm(w-C,axis=1).max(),2))
        for q,c in enumerate(rail):   # 受けの縁：球面の高さで床に当たる、明るい鋼の帯
            t=hx-4 if m.n!='00' and m.n!='112' or k else hx-6; zz=np.array([c-2.6,c-1.8,c+1.8,c+2.6]); g=lambda x,z: fn(x,z,0)+np.where(np.abs(z-c)>2,.7,0)
            w,f=slab(-99,g,grid(-t,t,()),zz); a=len(w)//2; w[a:,1]=w[:a,1]+3; keep=w[:a,1]<y0-1; keep=np.r_[keep,keep]; f=[x for x in f if keep[list(x)].all()]; use=np.unique(np.concatenate(f)); ix=np.full(len(w),-1); ix[use]=range(len(use)); w,f=w[use],[tuple(ix[list(x)]) for x in f]
            o=add(m,pel,f'Armour belly rail {k+1}{"ab"[q]}',w,f,bpy.data.materials['v2_steel']); m.put(o,1,w)
def treads(m,h=1.8,pitch=11.,bar=6.6,inset=4.):
    for s in [o for o in m.ob if ' sole' in o and 'Foot side' not in o]:
        v=m.at(s,88); lo=v[:,1].min(); 
        if lo>.6: continue
        k=v[:,1]<lo+.6; q=v[k][:,[0,2]]
        H=q[convex_hull_2d(q.tolist())]; e=np.roll(H,-1,0)-H; a=e[np.linalg.norm(e,axis=1)>8]; a/=np.linalg.norm(a,axis=1)[:,None]
        ax=min(a,key=lambda d: np.prod(np.ptp(H@np.array([d,[-d[1],d[0]]]).T,axis=0))); M=np.array([ax,[-ax[1],ax[0]]]); 
        if np.ptp(H@M[0])>np.ptp(H@M[1]): M=np.array([-M[1],M[0]])   # M[1] が足の長い向き
        P=H@M.T
        if np.ptp(P,axis=0).min()<25: continue   # つま先の細い板はそのまま
        v[k,1]+=h; m.put(s,88,v); W=[];F=[]
        def span(t):   # 長い向きの位置 t での左右の端
            Q=np.roll(P,-1,0); c=[(p+(q_-p)*((t-p[1])/(q_[1]-p[1])))[0] for p,q_ in zip(P,Q) if (p[1]-t)*(q_[1]-t)<0]; return min(c)+inset,max(c)-inset
        no=[]   # 収納中のかかとの車輪が通る所には桟を置かない
        for t in [o for o in m.ob if 'heel wheel tyre' in o and o[:4]==s[:4]]:
            for g in range(1,89,3):
                x=(m.D[87,m.ob[s]]@np.linalg.inv(m.D[g-1,m.ob[s]])@m.D[g-1,m.ob[t]]); x=m.V[t]@x[:3,:3].T+x[:3,3]; x=x[x[:,1]<lo+h+6]
                if len(x): x=x[:,[0,2]]@M.T; no.append(np.r_[x.min(0)-1.5,x.max(0)+1.5])
        a0,a1=P[:,1].min()+inset,P[:,1].max()-inset; n=int((a1-a0+pitch-bar)//pitch); s0=(a0+a1-(n*pitch-(pitch-bar)))/2
        for i in range(n):
            t0,t1=s0+i*pitch,s0+i*pitch+bar; (l0,r0),(l1,r1)=span(t0),span(t1); L,Rr=max(l0,l1),min(r0,r1); mid=(L+Rr)/2
            for x0,x1 in ((L,mid-2),(mid+2,Rr)):
                if x1-x0<6 or any(x0<b[2] and x1>b[0] and t0<b[3] and t1>b[1] for b in no): continue
                base=np.array([(x0,t0),(x1,t0),(x1,t1),(x0,t1)]); c=base.mean(0); tip=c+(base-c)*[1-1.6/(x1-x0),1-1.6/bar]; j=len(W)*8
                W.append(np.vstack([np.c_[b@M,np.full(4,y)][:,[0,2,1]] for b,y in ((base,lo+h+.5),(tip,lo))])); F+=[(j,j+1,j+2,j+3),(j+7,j+6,j+5,j+4)]+[(j+a_,j+4+a_,j+4+(a_+1)%4,j+(a_+1)%4) for a_ in range(4)]
        w=np.vstack(W); f=np.array(F); 
        n0=np.cross(w[f[1][1]]-w[f[1][0]],w[f[1][2]]-w[f[1][0]])[1]; f=f[:,::-1] if n0>0 else f   # 踏み面の法線を下へ
        o=add(m,s,s.replace(' sole',' sole tread'),w,f,bpy.data.materials['v2_black']); m.put(o,88,w); print(m.n,s,'桟',len(W))
def level(m):
    """着地の間、足の前側と後側の底を同じ高さにする全身の傾き(X 軸まわり)。原点まわりに回し、高さは timing.py が決める"""
    if m.n not in LAND: return
    a,b=LAND[m.n]; feet=[o for o in m.ob if ' sole' in o or 'tyre' in o]; ang=np.zeros(205); P=[(m.V[o],m.ob[o]) for o in feet]
    for t in range(a,b):
        p=np.vstack([v@m.D[t,i,:3,:3].T+m.D[t,i,:3,3] for v,i in P]); mid=(p[:,2].min()+p[:,2].max())/2; f,r=p[p[:,2]>mid],p[p[:,2]<=mid]; g=0.
        for _ in range(6): lf,lr=[q[(q[:,1]*np.cos(g)-q[:,2]*np.sin(g)).argmin()] for q in (f,r)]; g=np.arctan2(lf[1]-lr[1],lf[2]-lr[2])
        ang[t]=np.degrees(g)
    print(m.n,'傾き',{t+1:round(ang[t],2) for t in range(a,b)}); ang=np.clip(ang,-3,3); k=np.arange(205.)
    ang[a:b]*=np.clip((k[a:b]-a+1)/(3 if m.n in('07','225') else 1),0,1)*np.clip((b-k[a:b])/3,0,1); ang=np.maximum(ang,ang[::-1]) if ang.max()>-ang.min() else np.minimum(ang,ang[::-1]); c,s=np.cos(np.radians(ang)),np.sin(np.radians(ang))
    T=np.tile(np.eye(4),(205,1,1)); T[:,1,1]=T[:,2,2]=c; T[:,1,2]=-s; T[:,2,1]=s; m.D=T[:,None]@m.D
def shape(n):
    m=B.Model(n,1.,src.get(n),here); belly(m); treads(m); level(m); m.D[:,:,1,3]+=np.maximum(0,-m.floor())[:,None]; return m   # 足した受けの厚みだけ、床から持ち上げる
if __name__=='__main__':
    mode,*ns=sys.argv[sys.argv.index('--')+1:]
    for n in ns:
        m=shape(n)
        if mode=='write':
            new=np.load(src.cache/f'{n}-out.npy'); old=m.D; assert max(np.abs(new[k]-old[k])[:,:3,:3].max() for k in (0,87,117,204))<1e-4; fuse.apply(m,fuse.plan(m.bones,m.par,old)); m.D=new; m.write(); continue
        T=[B.tris(o) for o in m.ob]; off=np.cumsum([0]+[len(m.V[o]) for o in m.ob])
        np.savez(src.cache/f'{n}.npz',bones=m.bones,par=m.par,par2=fuse.plan(m.bones,m.par,m.D),D=m.D,R=m.R,ob=list(m.ob),own=list(m.ob.values()),V=np.vstack(list(m.V.values())),off=off,F=np.vstack([f+o for f,o in zip(T,off)]),fc=[len(f) for f in T],floor=m.floor(),mat=[bpy.data.objects[o].data.materials[0].name for o in m.ob]); print('DUMP',n,len(m.ob),sum(map(len,T)),flush=True)
