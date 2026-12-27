"""7274IS181 + 182 の合体。保存済みの武装 VRM 2 機を読み、受け金具を足し、1 つの VRM に書く。
単位は mm、座標は glTF（x=左、y=上、z=前）。ルッカ（182）は背中合わせで 181 の後ろに付く。
blender -b --factory-startup --python-exit-code 1 -P dock.py -- hits [F ...]   静止した交差の下見
blender -b --factory-startup --python-exit-code 1 -P dock.py -- export         VRM と JSON を書く"""
import sys,json,struct,math
from collections import Counter
from pathlib import Path
import numpy as np, bpy, bmesh
from mathutils import Quaternion as Q, Vector as V
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent.parent
ROOT=HERE.parents[3]
ARMED=ROOT/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Armed'
SRC={u:ARMED/f'7274IS{u}/7274IS{u}-Armored-WIP.vrm' for u in ('181','182')}
OUT=HERE/'7274IS181-182-Docked-WIP.vrm'
N=205
P='L182_'          # ルッカの骨と部品の頭に付ける名前

# ---------- 行列 ----------
def T(p):m=np.eye(4);m[:3,3]=p;return m
def R4(r):m=np.eye(4);m[:3,:3]=r;return m
def rx(d):c,s=math.cos(math.radians(d)),math.sin(math.radians(d));return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def rz(d):c,s=math.cos(math.radians(d)),math.sin(math.radians(d));return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def about(p,r):return T(p)@R4(r)@T(-np.asarray(p,float))
def unit(v):v=np.asarray(v,float);return v/np.linalg.norm(v)
def swing(a,b):return np.array(V(unit(a)).rotation_difference(V(unit(b))).to_matrix())
def slerp(a,b,t):return np.array(Q(M3(a)).slerp(Q(M3(b)),t).to_matrix())
def M3(a):
    from mathutils import Matrix
    return Matrix(a.tolist()).to_quaternion()
def ease(f,a,b):t=min(1,max(0,(f-a)/(b-a)));return t*t*(3-2*t)

# ---------- 読む ----------
class Vrm:
    def __init__(s,path):
        s.raw=path.read_bytes();n=struct.unpack_from('<I',s.raw,12)[0]
        s.d=json.loads(s.raw[20:20+n]);s.bin=s.raw[28+n:];s.nodes=s.d['nodes'];sk,=s.d['skins'];s.joints=sk['joints']
        s.parent={c:i for i,x in enumerate(s.nodes) for c in x.get('children',[])}
        s.org={}
        for j in s.joints:
            p=np.zeros(3);k=j
            while k is not None:
                x=s.nodes[k];assert 'rotation' not in x and 'scale' not in x
                p=p+np.array(x['translation'],float)*1000;k=s.parent.get(k)
            s.org[s.nodes[j]['name']]=p
        s.up={s.nodes[j]['name']:s.nodes[s.parent[j]]['name'] if j in s.parent else None for j in s.joints}
    def get(s,i):
        a=s.d['accessors'][i];v=s.d['bufferViews'][a['bufferView']]
        t={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];w={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        assert 'byteStride' not in v
        return np.frombuffer(s.bin,t,a['count']*w,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    def parts(s):
        for x in s.nodes:
            if 'mesh' not in x:continue
            p,=s.d['meshes'][x['mesh']]['primitives'];a=p['attributes']
            assert set(a)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'} and (s.get(a['WEIGHTS_0'])==[1,0,0,0]).all()
            j,=np.unique(s.get(a['JOINTS_0'])[:,0])
            q=dict(name=x['name'],bone=s.nodes[s.joints[j]]['name'],v=s.get(a['POSITION']).astype(float)*1000,
                n=s.get(a['NORMAL']).astype(float),f=s.get(p['indices']).reshape(-1,3).astype(int),mat=s.d['materials'][p['material']])
            if s is L and q['name'] in RAIL:yield from rail(q)
            else:yield q

RAIL=('leftUpperLeg Frame','rightUpperLeg Frame')
def rail(q):
    """ルッカの後脚の腿の骨に入っていた角形の支え（腰から前脚の付け根へ伸びる桁）は胴の部品。
    腿と一緒に回ると前脚の腿を通るので、つながった殻ごと腰の骨へ移す"""
    _,inv=np.unique(q['v'].round(3),axis=0,return_inverse=True);inv=inv.ravel();par=list(range(inv.max()+1))
    def find(i):
        while par[i]!=i:par[i]=par[par[i]];i=par[i]
        return i
    for t in inv[q['f']]:par[find(t[0])]=find(t[1]);par[find(t[1])]=find(t[2])
    root=np.array([find(i) for i in inv]);pick=np.zeros(len(root),bool)
    for r in set(root):
        m=root==r;v=q['v'][m]
        if abs(v[:,0]).min()>350 and abs(v[:,0]).max()>455 and np.ptp(v[:,2])>200:pick|=m
    assert pick.sum()>=24,q['name']
    for sel,name,bone in((~pick,q['name'],q['bone']),(pick,q['name'].replace('UpperLeg','Rail'),'hips')):
        f=q['f'][sel[q['f'][:,0]]];idx=np.flatnonzero(sel);re=np.full(len(sel),-1);re[idx]=np.arange(len(idx))
        yield dict(q,name=name,bone=bone,v=q['v'][idx],n=q['n'][idx],f=re[f])

# ---------- 受け金具の形 ----------
def solid(bm):
    bmesh.ops.triangulate(bm,faces=bm.faces);bm.normal_update();v=[];n=[]
    for f in bm.faces:
        for l in f.loops:v.append(l.vert.co[:]);n.append(f.normal[:])
    bm.free();return np.array(v),np.array(n)
def box(a,b,bevel=3):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);a,b=np.minimum(a,b),np.maximum(a,b)
    for v in bm.verts:v.co=V((np.array(v.co)+.5)*(b-a)+a)
    if bevel:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bevel,(b-a).min()*.3),segments=1,affect='EDGES',profile=.5)
    return solid(bm)
def tube(axis,c,lo,hi,r,hole=0,seg=32):
    """axis=0,1,2 に沿う円筒。hole>0 で中空。c は残り 2 軸の中心"""
    prof=[(hole,lo),(r-1.5,lo),(r,lo+1.5),(r,hi-1.5),(r-1.5,hi),(hole,hi)];k=len(prof);bm=bmesh.new();o=[i for i in range(3) if i!=axis];ring=[]
    for i in range(seg):
        t=2*math.pi*i/seg;row=[]
        for rad,h in prof:
            p=[0,0,0];p[axis]=h;p[o[0]]=c[0]+rad*math.cos(t);p[o[1]]=c[1]+rad*math.sin(t);row.append(bm.verts.new(p))
        ring.append(row)
    for i in range(seg):
        for j in range(k if hole else k-1):
            q=[ring[i][j],ring[i][(j+1)%k],ring[(i+1)%seg][(j+1)%k],ring[(i+1)%seg][j]]
            bm.faces.new(q)
    if not hole:bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return solid(bm)

HD,DZ=200.,-592.   # 合体したときのルッカの上がり幅と前後位置
STAND=-770.        # 受け始めの前後位置
def gear():
    """(名前, 骨, 材質, 形)。形は全部、合体した姿の世界座標で書く。"""
    g=[]
    def add(bone,mat,*shapes):g.append((bone,mat,shapes))
    for s in (-1,1):
        X=lambda a,b:(s*a,s*b)
        def b(x,y,z,bev=3):return box([s*x[0],y[0],z[0]],[s*x[1],y[1],z[1]],bev)
        # 181 の背：縦の柱 2 本
        add('chest','Armor',b((203,239),(762,1166),(-288,-213),6))
        add('chest','Frame',b((213,229),(780,1150),(-290,-286),1))
        add('chest','Input',*[b((205.5,211),(y,y+16),(-290,-286),1) for y in (917,1117)])
        # 181 の肩の後ろ：箱を載せる座と、横ずれ止め
        add('chest','Steel',b((62,196),(1150,1173.5),(-247,-206),4))
        # 昇降台：柱の後ろを上下に滑る。耳の筒に腕を通す
        add('DockLift','Frame',b((201,243),(1088,1162),(-322,-291),4),b((241,247),(1096,1154),(-322,-222),2))
        add('DockLift','Steel',tube(2,(s*262,1125),-322,-232,18,12.5))
        # 水平の腕：昇降台の筒の中を前後に滑る
        add('DockArm','Steel',tube(2,(s*262,1125),-428,-186,12))
        add('DockArm','Input',tube(2,(s*262,1125),-438,-428,8))
        # 182 の受け筒と、噛み合う回転環
        add(P+'chest','Frame',b((236,248),(1098,1152),(-436,-399),3))
        add(P+'chest','Steel',tube(2,(s*262,1125),-436,-398,19,12.5))
        side='left' if s>0 else 'right'
        add('DockRing_'+side,'Plate',tube(2,(s*262,1125),-397,-385,23,12.5),b((254,270),(1146,1158),(-397,-385),2))
        add('DockRing_'+side,'Output',b((259,265),(1157,1161),(-396,-386),1))
        # 181 の腰の下：受けの両頬と、横から差す錠
        add('hips','Frame',b((37,51),(470,526),(-146,-125),3),b((37,51),(470,526),(-105,-84),3))   # 錠はこの 2 本の間を通る
        add('hips','Steel',b((37,51),(516,526),(-158,-72),2))
        add('DockPin_'+side,'Steel',tube(0,(488,-115),*sorted(X(24,58)),7))
        add('DockPin_'+side,'Output',tube(0,(488,-115),*sorted(X(58,62)),10))
    add('hips','Steel',box([-36,509,-146],[36,526,-84],3))
    # 181 の座の中央：箱 2 つの隙間（±22）に入る横ずれ止め
    add('chest','Steel',box([-17,1150,-247],[17,1236,-203],5))
    # 181 の柱をつなぐ横桁
    add('chest','Frame',box([-203,766,-284],[203,790,-268],3),box([-203,1124,-284],[203,1146,-268],3))
    # 182 の腰下：折りたたむ支え。根元の軸 → 支柱 → 足
    add(P+'hips','Frame',box([-160,888,-402],[-62,914,-362],4),box([62,888,-402],[160,914,-362],4))
    add('DockStrut','Steel',tube(0,(900,-382),-61,61,17))
    for x in(-1,1):
        add('DockStrut','Armor',box([x*35,500,-402],[x*58,880,-362],5));add('DockStrut','Frame',tube(0,(488,-382),*sorted((x*36,x*58)),24))
        add('DockStrut','Input',box([x*57,700,-388],[x*59.5,790,-376],1))
    add('DockStrut','Frame',*[box([-36,y,-394],[36,y+34,-370],3) for y in (570,690,810)])
    add('DockFoot','Steel',tube(0,(488,-382),-34,34,20))
    add('DockFoot','Armor',box([-31,472,-362],[31,500,-132],5))
    add('DockFoot','Steel',tube(0,(488,-115),-31,31,15,8.5))   # 錠の受け穴
    add('DockFoot','Frame',box([-20,466,-330],[20,473,-180],2))
    add('DockFoot','Input',box([-18,500,-210],[18,506,-150],2))
    return g
BONES=[ # 足した骨：名前, 親, 合体した姿での原点
 ('DockLift','chest',(0,1125,-300)),('DockArm','DockLift',(0,1125,-300)),
 ('DockPin_left','hips',(40,488,-115)),('DockPin_right','hips',(-40,488,-115)),
 ('DockRing_left',P+'chest',(262,1125,-391)),('DockRing_right',P+'chest',(-262,1125,-391)),
 ('DockStrut',P+'hips',(0,900,-382)),('DockFoot','DockStrut',(0,488,-382))]

# ---------- 動き ----------
WALK=(9,57)
def lift(f):return 215*ease(f,64,98)-15*ease(f,125,132)
def back(f):
    a=min(1,max(0,(f-WALK[0])/(WALK[1]-WALK[0])));a=a*a*(3-2*a)*.5+a*.5
    return -1200+(STAND+1200)*a+(DZ-STAND)*ease(f,109,124)
LIMB={ # 骨の名, 股の軸, 膝の軸, 刃先
 1:(('UpperArm','LowerArm','Hand'),(354,854,93),(220,564,409),(220,0,409)),
 -1:(('UpperLeg','LowerLeg','Foot'),(260,803,-141),(468,564,-317),(468,0,-317))}
def limb(s,t):
    n,h,k,p=LIMB[t];m=np.array([s,1,1]);side='left' if s>0 else 'right'
    return [side+x for x in n],h*m,k*m,p*m
def tip(s,t,f):
    """刃先の世界位置。対角の 2 本ずつ踏み替え、着いている間は動かさない"""
    _,_,_,p0=limb(s,t);first=0 if s*t<0 else 1;w=6
    p0=p0+[s*22*(t<0),0,0]
    sw=[(WALK[0]+w*i,WALK[0]+w*(i+1)) for i in range(first,8,2)]
    z=back(1);y=0
    for i,(a,b) in enumerate(sw):
        nxt=sw[i+1][0] if i+1<len(sw) else None
        goal=back((b+nxt)/2) if nxt else STAND
        if f>=b:z=goal
        elif f>a:
            u=ease(f,a,b);y=36*math.sin(math.pi*u);z=z+(goal-z)*u;break
        else:break
    x0=limb(s,t)[3][0];x=p0[0] if f>=sw[0][1] else x0+(p0[0]-x0)*ease(f,*sw[0])
    return np.array([-x,p0[1]+y,z-p0[2]])
def ik(H,Pt,h,k,p):
    """股 H と刃先 Pt から、腿と刃の向き（ルッカ胴の座標）。膝は元の姿勢と同じ側へ曲げる"""
    a,b=np.linalg.norm(k-h),np.linalg.norm(p-k);d=Pt-H;l=min(np.linalg.norm(d),a+b-.5);e=unit(d)
    x=(a*a-b*b+l*l)/(2*l);pole=(k-h)-e*((k-h)@e);K=H+e*x+unit(pole)*math.sqrt(max(0,a*a-x*x))
    return unit(K-H),unit(Pt-K)
def hinge(k0,d,b,near=0.,w=1.):
    """膝は左右軸のちょうつがいだけ。腿を d、刃を b へ向ける股の回転 R と膝の角 a を解く"""
    R0=swing(k0,d);best=None;n=720
    g=[2*math.pi*i/n for i in range(n+1)]
    def roll(t):return np.array(Q(V(unit(d)),t).to_matrix())@R0
    v=[(roll(t)[:,0]@b) for t in g]
    for i in range(n):
        if v[i]*v[i+1]>0:continue
        lo,hi=g[i],g[i+1]
        for _ in range(30):
            m=(lo+hi)/2
            if (roll(m)[:,0]@b)*v[i]>0:lo=m
            else:hi=m
        R=roll(lo);q=R.T@b;ang=math.degrees(math.atan2(-q[2],-q[1]))   # rx(a)(0,-1,0)=(0,-cos,-sin)
        t=(lo+math.pi)%(2*math.pi)-math.pi;c=w*abs(math.degrees(t))+abs(ang-near)
        if best is None or c<best[0]:best=(c,R,ang)
    return best and best[1:]            # None＝膝の軸の向きのせいで届かない
FINAL={ # 合体後の四肢。ルッカ胴の座標で腿の向き、刃の向き、膝の角の目安
 1:(lambda s:unit([s,-.2,1.4]),lambda s:unit([s*.1,-.3,-.93]),87.),
 -1:(lambda s:unit([s,-.9,-.25]),lambda s:unit([s,.1,-.93]),78.)}
VIA=(.6468,-.054,-.3907,.6527)   # 前脚の腿が自分の肩を避ける途中の向き（左、wxyz）。乱数探索で当たり 0 の道から選んだ
REAR=(64,92,81,110);RVIA=None      # 後脚の時刻（腿の始終、膝の始終）と途中の向き
RELEASE=64   # ここまで着地。以後は昇降台が持ち上げる
FOOT={}
def stance(s,t,f):
    """着地中と踏み替え中。刃の一番低い点が床（または上げた高さ）に合うまで刃先を直す"""
    if (s,t,f) in FOOT:return FOOT[s,t,f]
    nm,h,k,p=limb(s,t);base=T([0,lift(f),back(f)])@R4(np.diag([-1.,1,-1]));inv=np.linalg.inv(base);want=tip(s,t,f);aim=want.copy();v=HAND[nm[2]]
    for _ in range(6):
        d,b=ik(h,(inv@np.append(aim,1))[:3],h,k,p);R,a=hinge(k-h,d,b);m=base@about(h,R)@about(k,rx(a))
        low=(v@m[1,:3]+m[1,3]).min();aim[1]+=want[1]-low
        if abs(want[1]-low)<.02:break
    FOOT[s,t,f]=R,a;return R,a
def skin(f):
    """各骨の、元の頂点（合体後座標で書いた金具はその姿）に掛ける行列"""
    S={b:np.eye(4) for b in A.org}
    base=T([0,lift(f),back(f)])@R4(np.diag([-1.,1,-1]));home=T([0,HD,DZ])@R4(np.diag([-1.,1,-1]))
    for b in L.org:S[P+b]=base
    for s in(-1,1):
        for t in(1,-1):
            nm,h,k,_=limb(s,t);R,a=stance(s,t,min(f,RELEASE))
            if f>RELEASE:
                d,b,near=FINAL[t];R1,a1=hinge(k-h,d(s),b(s),near,.2)
                if t>0:
                    u=ease(f,66,112);v=ease(f,70,120);w,x,y,z=VIA;mid=np.array(Q((w,x,s*y,s*z)).to_matrix())
                    R=slerp(R,mid,u/.7) if u<.7 else slerp(mid,R1,(u-.7)/.3)
                else:
                    u=ease(f,*REAR[:2]);v=ease(f,*REAR[2:])
                    if RVIA:w,x,y,z=RVIA;mid=np.array(Q((w,x,s*y,s*z)).to_matrix());R=slerp(R,mid,u/.5) if u<.5 else slerp(mid,R1,(u-.5)/.5)
                    else:R=slerp(R,R1,u)
                a=a+(a1-a)*v
            S[P+nm[0]]=S[P+nm[1]]=base@about(h,R);S[P+nm[2]]=base@about(h,R)@about(k,rx(a))
    # 金具
    up=lift(f)-HD if f>=60 else -HD;S['DockLift']=T([0,up,0])
    S['DockArm']=T([0,up,(STAND-DZ)*(ease(f,18,40)-ease(f,109,124))])
    d=base@np.linalg.inv(home)          # 合体後座標で書いたルッカ側の金具
    S['gear']=d
    for s,side in((1,'left'),(-1,'right')):
        S['DockRing_'+side]=d@about((s*262,1125,-391),rz(-s*90*(1-ease(f,132,142))))
        S['DockPin_'+side]=T([s*20*(1-ease(f,166,176)),0,0])
    st=about((0,900,-382),rx(90*(1-ease(f,130,152))))
    S['DockStrut']=d@st;S['DockFoot']=d@st@about((0,488,-382),rx(90*(1-ease(f,146,166))))
    return S

# ---------- 組む ----------
A,L=Vrm(SRC['181']),Vrm(SRC['182'])
for _s in(1,-1):                       # 刃は膝の軸で曲がるので、刃の骨の原点を膝へ移す
    for _t in(1,-1):_n,_,_k,_=limb(_s,_t);L.org[_n[2]]=_k
HAND={b:np.vstack([p['v'] for p in L.parts() if p['bone']==b]) for b in ('leftHand','rightHand','leftFoot','rightFoot')}
def build():
    """部品（合体した姿に焼いた頂点）と骨の表"""
    end=skin(N);home=T([0,HD,DZ])@R4(np.diag([-1.,1,-1]));bones={}
    for b in A.org:bones[b]=(A.up[b],A.org[b])
    for b in L.org:bones[P+b]=((P+L.up[b]) if L.up[b] else 'chest',(end[P+b]@np.append(L.org[b],1))[:3])
    for b,u,o in BONES:bones[b]=(u,np.array(o,float))
    parts=[]
    for x in A.parts():
        if x['bone']!='Core':parts.append(x)   # 軽量化：扉を開けない合体 VRM では見えないコア 2 個（約 33 万三角形）を入れない
    for x in L.parts():
        if x['bone']=='Core':continue
        m=end[P+x['bone']];x.update(name=P+x['name'],bone=P+x['bone'],v=x['v']@m[:3,:3].T+m[:3,3],n=x['n']@m[:3,:3].T);parts.append(x)
    mats={m['name']:m for m in A.d['materials']};acc={}
    for bone,mat,shapes in gear():acc.setdefault((bone,mat),[]).extend(shapes)
    for (bone,mat),sh in acc.items():
        v=np.vstack([a for a,_ in sh]);n=np.vstack([a for _,a in sh])
        parts.append(dict(name=f'Dock {bone} {mat}',bone=bone,v=v,n=n,f=np.arange(len(v)).reshape(-1,3),mat=mats['IS '+mat]))
    return parts,bones
def motion(f):
    """焼いた頂点に掛ける行列"""
    end,S=skin(N),skin(f)
    r={b:S[b]@np.linalg.inv(end[b]) for b in S if b!='gear'}
    return r

def hits(frames):
    parts,bones=build();g={}
    for b in bones:
        ps=[p for p in parts if p['bone']==b]
        if not ps:continue
        k=np.cumsum([0]+[len(p['v']) for p in ps]);v=np.vstack([p['v'] for p in ps]);f=np.vstack([p['f']+i for p,i in zip(ps,k)])
        g[b]=(v,f,[p['name'] for p in ps for _ in p['f']])
    seen=set()   # F1 で既にはまっている部品の組（元の関節）は出さない
    for fr in dict.fromkeys([1]+frames):
        M=motion(fr);w={b:v@M[b][:3,:3].T+M[b][:3,3] for b,(v,_,_) in g.items()}
        tr={}
        def tree(b):
            if b not in tr:tr[b]=BVHTree.FromPolygons(w[b].tolist(),g[b][1].tolist(),all_triangles=True)
            return tr[b]
        ks=list(g);lo={b:w[b].min(0) for b in ks};hi={b:w[b].max(0) for b in ks}
        print('--- F',fr,'floor',round(min(lo[b][1] for b in ks),1),'bbox',np.min(list(lo.values()),0).round(),np.max(list(hi.values()),0).round())
        for i,a in enumerate(ks):
            for b in ks[i+1:]:
                if (lo[a]>hi[b]).any() or (lo[b]>hi[a]).any():continue
                own=(a in A.org and b in A.org)
                if own:continue
                o=[(i,j) for i,j in tree(a).overlap(tree(b)) if (g[a][2][i],g[b][2][j]) not in seen]
                if fr==1:seen|={(g[a][2][i],g[b][2][j]) for i,j in o}
                elif o:
                    c=Counter((g[a][2][i],g[b][2][j]) for i,j in o).most_common(2)
                    pt=np.mean([w[a][g[a][1][i]].mean(0) for i,_ in o],0).round();print('  ',a,'|',b,len(o),pt,c)
def export():
    parts,bones=build();names=list(bones)
    order=[];todo=['hips']                        # 親が先
    while todo:
        b=todo.pop(0);order.append(b);todo+= [c for c in names if bones[c][0]==b]
    assert len(order)==len(names);names=order;ix={b:i for i,b in enumerate(names)}
    raw=bytearray();views=[];acc=[]
    def put(a,kind=5126,bounds=False):
        a=np.asarray(a,{5126:'<f4',5123:'<u2',5125:'<u4'}[kind]);w=a.shape[1] if a.ndim==2 else 1;raw.extend(bytes(-len(raw)%4))
        views.append(dict(buffer=0,byteOffset=len(raw),byteLength=a.nbytes));raw.extend(a.tobytes())
        i=dict(bufferView=len(views)-1,componentType=kind,count=len(a),type={1:'SCALAR',3:'VEC3',4:'VEC4',16:'MAT4'}[w])
        if bounds:i.update(min=a.reshape(-1,w).min(0).tolist(),max=a.reshape(-1,w).max(0).tolist())
        acc.append(i);return len(acc)-1
    nodes=[]
    for b in names:
        u,o=bones[b];x=dict(name=b,translation=((o-(bones[u][1] if u else 0))/1000).tolist());c=[ix[k] for k in names if bones[k][0]==b]
        if c:x['children']=c
        nodes.append(x)
    ibm=put([T(-bones[b][1]/1000).T.ravel() for b in names]);mats=[];meshes=[]
    for p in parts:
        m=p['mat']
        same=[i for i,x in enumerate(mats) if x['name']==m['name']]
        if same and mats[same[0]]!=m:m=dict(m,name=m['name']+' 182');same=[i for i,x in enumerate(mats) if x==m]
        if not same:mats.append(m);same=[len(mats)-1]
        n=len(p['v']);nodes.append(dict(name=p['name'],skin=0,mesh=len(meshes)))
        meshes.append(dict(name=p['name'],primitives=[dict(attributes=dict(POSITION=put(p['v']/1000,bounds=True),NORMAL=put(p['n']/np.linalg.norm(p['n'],axis=1,keepdims=True)),
            JOINTS_0=put(np.tile([ix[p['bone']],0,0,0],(n,1)),5123),WEIGHTS_0=put(np.tile([1,0,0,0],(n,1)))),indices=put(p['f'].ravel(),5125),material=same[0])]))
    # Dock：行列から親に対する位置と回転を出す
    W=np.array([[(lambda M:[M[b]@T(bones[b][1]) for b in names])(motion(f))] for f in range(1,N+1)])[:,0]
    time=put(np.arange(N)/24,bounds=True);anim=dict(name='Dock',channels=[],samplers=[]);tracks=[]
    def channel(an,b,path,arr,tm,store):
        an['channels'].append(dict(sampler=len(an['samplers']),target=dict(node=ix[b],path=path)));an['samplers'].append(dict(input=tm,output=put(arr),interpolation='LINEAR'))
        flip=[1,-1,-1,1] if path=='rotation' else [-1,1,1];store.append(dict(bone=b,rotation=path=='rotation',data=(np.asarray(arr)*flip).ravel().round(9).tolist()))
    from mathutils import Matrix
    for i,b in enumerate(names):
        u=bones[b][0];loc=W[:,i] if u is None else np.linalg.inv(W[:,ix[u]])@W[:,i]
        t=loc[:,:3,3]/1000
        if np.abs(t-nodes[i]['translation']).max()>1e-7:channel(anim,b,'translation',t,time,tracks)
        q=[Matrix(m[:3,:3].tolist()).to_quaternion() for m in loc]
        for a,c in zip(q,q[1:]):
            if a.dot(c)<0:c.negate()
        q=np.array([[c.x,c.y,c.z,c.w] for c in q])
        if np.abs(np.abs(q[:,3])-1).max()>1e-9:channel(anim,b,'rotation',q,time,tracks)
    anims=[anim];js={'dock':(N,tracks)}
    gun=[a for a in A.d['animations'] if a['name']=='GunCycle'][0];g=dict(name='GunCycle',channels=[],samplers=[]);tr=[]
    n=len(A.get(gun['samplers'][0]['input']));tm=put(np.arange(n)/24,bounds=True)   # 合体したまま撃つ。181 のクリップをそのまま写す
    for c in gun['channels']:channel(g,A.nodes[c['target']['node']]['name'],c['target']['path'],A.get(gun['samplers'][c['sampler']]['output']),tm,tr)
    anims.append(g);js['cycle']=(n,tr)
    e=A.d['extensions']['VRMC_vrm'];name='7274IS181-182-Docked'
    human={k:dict(node=ix[A.nodes[v['node']]['name']]) for k,v in e['humanoid']['humanBones'].items()}
    ext=dict(specVersion='1.0',meta=dict(e['meta'],name=name,version='WIP17'),humanoid=dict(humanBones=human),expressions=dict(custom={}))
    raw.extend(bytes(-len(raw)%4))
    doc=dict(asset=dict(version='2.0',generator='7274IS Dock / Blender'),scene=0,scenes=[dict(nodes=[0]+list(range(len(names),len(nodes))))],nodes=nodes,meshes=meshes,materials=mats,
        skins=[dict(joints=list(range(len(names))),skeleton=0,inverseBindMatrices=ibm)],animations=anims,extensionsUsed=['VRMC_vrm','VRMC_materials_mtoon'],
        extensions=dict(VRMC_vrm=ext),accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw))])
    j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4)
    OUT.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(raw),len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\0')+raw)
    for k,(n,t) in js.items():(HERE/f'{name}-{k}.json').write_text(json.dumps(dict(model=name,frames=n,fps=24,tracks=t),separators=(',',':'))+'\n',encoding='utf8')
    print('VRM',OUT.stat().st_size,'tri',sum(len(p['f']) for p in parts),'gear',sum(len(p['f']) for p in parts if p['name'].startswith('Dock ')),'mats',len(mats),'bones',len(names),'meshes',len(meshes))
def scan(t,turn):
    """四肢の合体姿を総当たりし、元の姿勢で触れていない部品どうしの当たりが少ない順に並べる（左だけ。左右対称）
    turn は肩の箱を軸まわりに回す角。前脚の付け根は箱と一緒に回る"""
    inv=np.linalg.inv(T([0,HD,DZ])@R4(np.diag([-1.,1,-1])));lp=list(L.parts());nm,h,k,_=limb(1,t);I=np.eye(4)
    def tree(ps):
        c=np.cumsum([0]+[len(p['v']) for p,_ in ps]);v=np.vstack([p['v']@m[:3,:3].T+m[:3,3] for p,m in ps])
        return BVHTree.FromPolygons(v.tolist(),np.vstack([p['f']+i for (p,_),i in zip(ps,c)]).tolist(),all_triangles=True),[p['name'] for p,_ in ps for _ in p['f']]
    def cross(a,b,skip=()):return sum(x not in skip for x in((a[1][i],b[1][j]) for i,j in a[0].overlap(b[0])))
    gr=[(dict(name='Dock '+b+m,v=x[0],f=np.arange(len(x[0])).reshape(-1,3)),inv) for b,m,sh in gear() for x in sh]
    al=tree([(p,inv) for p in A.parts() if not any(x in p['bone'] for x in('Core','Tray','Slide','Drum','Wheel'))]+gr)
    sm=about((234,970,0),rx(turn));hull=[p for p in lp if p['bone'] in('chest','hips')];box_=[p for p in lp if p['bone']=='leftShoulder']
    U=[p for p in lp if p['bone'] in nm[:2]];H=[p for p in lp if p['bone']==nm[2]]
    rest=tree([(p,I) for p in hull+box_]);lo=tree([(p,I) for p in U if p['bone']==nm[1]])
    names=lambda a,b:{(a[1][i],b[1][j]) for i,j in a[0].overlap(b[0])}
    j1=names(tree([(p,I) for p in U]),rest);j2=names(lo,tree([(p,I) for p in H]));j3=names(tree([(p,I) for p in box_]),tree([(p,I) for p in hull]))
    sb=tree([(p,sm) for p in box_]);print('肩の箱',turn,'胴',cross(sb,tree([(p,I) for p in hull]),j3),'181と金具',cross(sb,al))
    body=tree([(p,I) for p in hull]+[(p,sm) for p in box_]);top=sm if t>0 else I;res=[]
    for y in((-.5,-.2,.1,.4,.8) if t>0 else(-.6,-.45,-.3,-.1,.1)):
        for z in((1.,1.4,1.8,2.4) if t>0 else(-.4,-.2,0,.2)):
            d=unit([1,y,z])
            for by in((-.3,-.1,.1,.3) if t>0 else(-.5,-.3,-.1)):
                for bx in(-.2,.1,.4):
                    b=unit([bx,by,-.93])
                    for near in(-120,-30,40,100):
                        r=hinge(k-h,top[:3,:3].T@d,top[:3,:3].T@b,near,.2)
                        if not r:continue
                        R,a=r;key=(y,z,by,bx,round(a))
                        if any(r[1]==key for r in res) or abs(a)>100:continue
                        m=top@about(h,R);u=tree([(p,m) for p in U]);n=cross(u,body,j1)+cross(u,al)
                        if n>80:continue
                        q=tree([(p,m@about(k,rx(a))) for p in H]);e=cross(q,body)+cross(q,al);e2=cross(lo,tree([(p,about(k,rx(a))) for p in H]),j2)
                        res.append((n+e+e2,key,round(math.degrees(Q(M3(R)).angle)),n,e,e2))
    for r in sorted(res)[:40]:print(t,turn,r)
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    hits([int(x) for x in a[1:]] or [N]) if a[0]=='hits' else scan(int(a[1]),float(a[2])) if a[0]=='scan' else export()
