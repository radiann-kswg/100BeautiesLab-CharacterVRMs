"""blender -b --factory-startup --python-exit-code 1 -P build.py -- <unit>...
通常機のコア球を母体の原寸へ戻し、脚を縮めて DB の身長に収め、胸の表示板を球面に沿わせる。
入力 ../Normal-7B/Models/7274IS<n>/  出力 Models/7274IS<n>/7274IS<n>-jointed.blend  (1部品1骨・剛体のまま、拡縮キーなし)
計算は mm、x=右左 y=上 z=前。骨ごとの変形行列 D[コマ,骨] と頂点 V を書き換え、最後に骨の姿勢キーへ戻す。"""
import bpy,sys,hashlib,numpy as np
from mathutils import Matrix
from pathlib import Path
here=Path(__file__).resolve().parent
A=np.diag([1000.,1000,1000,1])@np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1.]]); Ai=np.linalg.inv(A)
half=np.minimum(np.arange(1,206),np.arange(205,0,-1))
def ramp(a,b): u=np.clip((half-a)/(b-a),0,1); return u*u*(3-2*u)
def hom(v,M): return v@M[...,:3,:3].swapaxes(-1,-2)+M[...,None,:3,3]

class Model:
    def __init__(s,n,k,base=here.parent/'Normal-7B',out=here):
        s.n=n; s.dst=out; f=base/f'Models/7274IS{n}/7274IS{n}-jointed.blend'; s.src=hashlib.sha256(f.read_bytes()).hexdigest()
        bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False); sc=bpy.context.scene
        s.rig,=[o for o in sc.objects if o.type=='ARMATURE']; s.bones=[b.name for b in s.rig.data.bones]; s.ix={b:i for i,b in enumerate(s.bones)}
        s.par=[s.ix[b.parent.name] if b.parent else -1 for b in s.rig.data.bones]
        s.obs=[o for o in sc.objects if o.type=='MESH' and len(o.data.polygons) and not o.hide_render and not o.hide_viewport]
        s.ob={o.name:s.ix[o.vertex_groups[0].name] for o in s.obs}; s.V={}
        for o in s.obs:
            v=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',v); s.V[o.name]=hom(v.reshape(-1,3).astype(float),A)*k
        S=np.diag([k,k,k,1.]); Si=np.linalg.inv(S)
        s.R=np.array([S@A@np.array(b.matrix_local)@Ai@Si for b in s.rig.data.bones])   # 静止姿の骨
        s.D=np.empty((205,len(s.bones),4,4))
        for t in range(205):
            sc.frame_set(t+1); s.D[t]=[S@A@np.array(b.matrix@b.bone.matrix_local.inverted())@Ai@Si for b in s.rig.pose.bones]
        s.c=np.zeros((len(s.bones),3)); s.k=k; s.D0=s.D[87].copy()   # c: 縮めた部品の中で骨の付け根を動かす量
    def under(s,name,strict=False):
        out=set()
        for i in range(len(s.bones)):
            j=i
            while j>=0 and s.bones[j]!=name: j=s.par[j]
            if j>=0 and not(strict and i==j): out.add(i)
        return sorted(out)
    def parts(s,ids): ids=set(ids); return [o for o,b in s.ob.items() if b in ids]
    def at(s,o,f): return hom(s.V[o],s.D[f-1,s.ob[o]])
    def put(s,o,f,w): s.V[o]=hom(w,np.linalg.inv(s.D[f-1,s.ob[o]]))
    def move(s,names,d):
        ids=set().union(*(s.under(x) for x in names)); s.D[:,sorted(ids),:3,3]+=d   # 添字の並びは (骨,コマ,3)
    def floor(s): return np.min([(s.V[o]@s.D[:,b,1,:3].T).min(0)+s.D[:,b,1,3] for o,b in s.ob.items()],0)
    def write(s):
        """静止姿を縮めた脚に合わせ直し、全コマの姿勢キーを書く"""
        rest=[s.D[87,i]@np.linalg.inv(s.D0[i]) for i in range(len(s.bones))]
        for o in s.obs:
            v=hom(hom(s.V[o.name],rest[s.ob[o.name]]),Ai); o.data.vertices.foreach_set('co',v.astype('f4').ravel()); o.data.update()
        R=s.R.copy(); R[:,:3,3]+=s.c; R=np.array([a@b for a,b in zip(rest,R)])
        P=np.array([[s.D[t,i]@np.linalg.inv(rest[i])@R[i] for i in range(len(s.bones))] for t in range(205)])
        bpy.context.view_layer.objects.active=s.rig; bpy.ops.object.mode_set(mode='EDIT')
        for b in s.rig.data.edit_bones: b.use_connect=False
        for b in s.rig.data.edit_bones:
            L=b.length*s.k; M=Matrix(Ai@R[s.ix[b.name]]@A); b.matrix=M; b.length=L
        bpy.ops.object.mode_set(mode='OBJECT')
        Rb=np.array([np.array(s.rig.data.bones[b].matrix_local) for b in s.bones]); err=np.abs(Rb-Ai@R@A).max(); assert err<1e-4,err   # 骨の向きは単精度。動きは実際の Rb から計算し直す
        Pb=Ai@P@A; prev={}; keys={}
        for t in range(205):
            for i,b in enumerate(s.bones):
                j=s.par[i]; B=np.linalg.inv(Rb[i])@Pb[t,i] if j<0 else np.linalg.inv(Pb[t,j]@np.linalg.inv(Rb[j])@Rb[i])@Pb[t,i]
                q=Matrix(B[:3,:3]).to_quaternion(); q.normalize()
                if i in prev and q.dot(prev[i])<0: q.negate()
                prev[i]=q; keys.setdefault(i,[]).append((*B[:3,3],*q))
        cs=s.rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
        for c in cs:
            b,ch=c.data_path.split('"')[1],c.data_path.split('.')[-1]; col=c.array_index+(3 if ch=='rotation_quaternion' else 0); assert ch in('location','rotation_quaternion')
            kp=np.empty(410); c.keyframe_points.foreach_get('co',kp); assert (kp[::2]==np.arange(1,206)).all()
            kp[1::2]=[x[col] for x in keys[s.ix[b]]]; c.keyframe_points.foreach_set('co',kp)
            for q in c.keyframe_points: q.interpolation='LINEAR'
            c.update()
        # 書いた結果を読み直して確かめる
        sc=bpy.context.scene; worst=0
        for t in (1,20,33,45,60,88,150):
            sc.frame_set(t); worst=max(worst,max(np.abs(np.array(s.rig.pose.bones[b].matrix)-Pb[t-1,i]).max() for i,b in enumerate(s.bones)))
        assert worst<6e-5,worst
        sc.frame_set(88); out=s.dst/f'Models/7274IS{s.n}'; out.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out/f'7274IS{s.n}-jointed.blend'),compress=True); print('SAVED',s.n,'元',s.src[:12],'骨の誤差 m',worst,flush=True)

def curve(m,o,ymid,rin,q,t,z0,drop=0,squash=None):
    """板 o を F1 の姿で半径 rin の球面へ曲げる。長い三角形だけ 4 分割(最大2回)してから曲げる。"""
    ob=bpy.data.objects[o]; me=ob.data; me.calc_loop_triangles(); f=np.array([x.vertices[:] for x in me.loop_triangles]); v=m.at(o,1)[f]
    L=np.linalg.norm(v-v[:,[1,2,0]],axis=2).max()
    for _ in range(2 if L>90 else 1 if L>30 else 0):
        e=(v+v[:,[1,2,0]])/2; v=np.stack([np.stack([v[:,0],e[:,0],e[:,2]],1),np.stack([e[:,0],v[:,1],e[:,1]],1),np.stack([e[:,2],e[:,1],v[:,2]],1),e],1).reshape(-1,3,3)
    u,inv=np.unique(v.reshape(-1,3).round(4),axis=0,return_inverse=True); f=inv.reshape(-1,3); f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    th,ph,r=u[:,0]*q/rin,(u[:,1]-drop-ymid)*q/rin,u[:,2]-z0
    if squash: r=squash[0]+(r-squash[0])*squash[1]
    r=rin+r*t; w=np.array([0,ymid,0])+r[:,None]*np.c_[np.sin(th)*np.cos(ph),np.sin(ph),np.cos(th)*np.cos(ph)]
    new=bpy.data.meshes.new(me.name+' curved'); new.from_pydata(w.tolist(),[],f.tolist()); new.materials.append(me.materials[0]); new.shade_smooth(); new.set_sharp_from_angle(angle=np.radians(30))
    vg=ob.vertex_groups[0].name; ob.data=new; ob.vertex_groups.clear(); ob.vertex_groups.new(name=vg).add(range(len(u)),1,'REPLACE'); m.put(o,1,w)

def legs(m,cut,E,stow,lo,hi,sets,u):
    """F88 の高さ lo..hi だけを cut 縮め、膝の伸びを E 残す。収納中は足を元より stow だけ膝側へ置く。sets=(骨の親, 腿の骨, 脛の骨)"""
    fl=m.floor(); D88=m.D[87].copy(); g=lambda y: np.where(y>hi,y,np.where(y<lo,y+cut,hi-(hi-y)*(hi-lo-cut)/(hi-lo)))
    for tops,th,sk in sets:
        sh=sorted(set().union(*(m.under(x) for x in tops))); T,S=[m.D[:,m.ix[b]]@np.linalg.inv(D88[m.ix[b]]) for b in (th,sk)]
        rel=(np.linalg.inv(T)@S)[:,1,3]; e=(rel[0]-cut+stow)*(1-u)+E*u-rel
        for o in m.parts(sh): w=m.at(o,88); w[:,1]=g(w[:,1]); m.put(o,88,w)
        for i in sh: y=(D88[i]@np.r_[m.R[i,:3,3],1])[1]; m.c[i,1]=g(y)-y
        m.D[:,sh,:3,3]+=T[:,:3,1]*e[:,None]   # 添字の並びは (骨,コマ,3)
    return fl
def ground(m,fl): m.D[:,:,1,3]+=(fl-m.floor())[:,None]
def spread(v,f,n): a=np.array([(i/n,j/n,1-(i+j)/n) for i in range(n+1) for j in range(n+1-i)]); return np.einsum('wk,tkc->twc',a,v[f]).reshape(-1,3)
def tris(o): me=bpy.data.objects[o].data; me.calc_loop_triangles(); return np.array([x.vertices[:] for x in me.loop_triangles])
def trim(m,d):
    for o in m.ob:
        if 'shank rod' in o: v=m.at(o,88); v[v[:,1]<v[:,1].min()+20,1]+=d; m.put(o,88,v)   # 腿の棒の下端を詰め、縮めた脛から出さない
def knuckle(m,r=.68):
    for o in m.ob:
        if o.startswith('V2_') and o.endswith(' thigh'): v=m.at(o,88); c=(v.min(0)+v.max(0))/2; m.put(o,88,(v-c)*r+c)   # 腿の節を小さくして、脛の輪と離す
def board(m,bone,z0,ymid,head,q=.85,t=.63,rin=169.4,drop=12.,squash={},rise=(18,34),bump=26.,hands=(),visor='Guide002',fz=None,low=(15,97.),high=42.,back=4.,vis=4.,ride=None,s0=10.,s1=20.,out=(2,9)):
    seat=(s0,s1); dy=174.7-ymid; ps=m.parts([m.ix[bone]]); rods=[o for o in ps if 'display rod' in o]
    for o in ps:
        if o in rods:   # 支柱は板の裏まで届かせ、下の2本は扉と手の隙間へ寄せる
            v=m.at(o,1); c=(v.min(0)+v.max(0))/2; v+=np.array([np.sign(c[0])*low[0]-c[0],low[1]-dy-c[1],0]) if c[1]<ymid else np.array([0,-high,0])
            tip=v[:,2]>z0-2; v[tip,2]+=np.sqrt(rin**2-(v[tip,1]-ymid)**2-v[tip,0]**2)-v[tip,2].max()+.8; m.put(o,1,v)
        else: curve(m,o,ymid,rin,q,t,z0,drop if any(w in o for w in head) else 0,next((x for w,x in squash.items() if w in o),None))
    if fz is None:   # F88 で胸の扉・枠の前面から 1mm 離れる量
        far=set(m.under(bone))|set(m.under('neck'))|set(m.under('leftShoulder'))|set(m.under('rightShoulder')); H={}; cell=lambda v: zip(*np.round(v[:,:2]/2).astype(int).T,v[:,2]); fz=-99
        for o in m.parts(set(m.under('chest'))-far):
            v=m.at(o,88)
            if v[:,2].max()<60: continue
            for a,b,c in cell(spread(v,tris(o),12)): H[a,b]=max(H.get((a,b),-1e9),c)
        for o in ps:
            if o not in rods: fz=max([fz]+[H[a,b]-c+1 for a,b,c in cell(spread(m.at(o,88),tris(o),3)) if (a,b) in H])
        print('板の前出し',round(fz,1))
    if ride:   # 扉ごと跳ね上がる機体：扉が回り出す F20 ごろまでに立ち姿の位置へ着け、あとは扉に固定して回す
        N=m.D[:,m.ix[ride]]@np.linalg.inv(m.D0[m.ix[ride]]); i=m.ix[bone]; r=(np.linalg.inv(N)@m.D[:,i]@np.linalg.inv(m.D0[i]))[:,:3,3]; u=ramp(*seat)[:,None]
        o=(r[0]+[0,dy,0])*(1-u)+np.array([0,0,fz])*u+np.array([0,0,bump])*(ramp(*out)*(1-ramp(*seat)))[:,None]; o[:,0]=r[:,0]
        T=np.tile(np.eye(4),(205,1,1)); T[:,:3,3]=o; m.D[:,i]=N@T@m.D0[i]
    else: m.move([bone],np.array([0,dy,0])*(1-ramp(*rise))[:,None]+np.array([0,0,1])*(fz*ramp(50,60)+bump*ramp(*out)*(1-ramp(52,60)))[:,None])
    m.move([*hands,'Link hand L0 rod','Link hand L1 rod','Link hand R0 rod','Link hand R1 rod'],np.array([0,0,-back])*(1-ramp(13,24))[:,None])
    m.move([visor],np.array([0,0,-vis])*(1-ramp(3,9))[:,None])
def two(l,lk,r,rk): return ((('leftLowerLeg',),l,lk),(('rightLowerLeg',),r,rk))

def u82(stow=30.):
    k=770/620; m=Model('82',k)
    for o in m.parts([m.ix['Guide071'],m.ix['Guide052']]):   # 腿の節を小さくして、縮めた膝の輪と離す
        c=np.array([(56 if m.bones[m.ob[o]]=='Guide071' else -56)*k,274*k,0]); m.put(o,88,(m.at(o,88)-c)*.68+c)
    ground(m,legs(m,130.,20.,stow,72.,262.,two('Guide069','Guide075','Guide050','Guide056'),ramp(49,59)))
    board(m,'Guide019',130*k,182*k,('housing','Pilot','chest ID'),drop=13*k,squash={'tube':(8.7,.45)},hands=('Guide040','Guide026'),fz=17.1); return m
def u93(stow=20.,rod=70.,kn=.6,vis=0.,**a):
    m=Model('93',730/610); trim(m,rod); knuckle(m,kn); ground(m,legs(m,90.,30.,stow,76.,262.,two('Guide068','Guide072','Guide087','Guide088')+((('ThirdShin',),'Guide052','Guide056'),),ramp(50,64)))
    board(m,'Guide017',137.,222.,('housing','Pilot','chest ID'),hands=('Guide040','Guide025'),vis=vis,ride='Guide015',**a); return m
def u225(stow=28.,kn=.5,ext=.45,link=40.,**a):
    m=Model('225',760/620); trim(m,30); knuckle(m,kn); fl=legs(m,112.,28.,stow,65.,258.,two('Guide068','Guide076','Guide048','Guide056'),ramp(50,60))
    # 後ろの駆動輪：支柱の伸びを ext 倍に減らし、腕を後ろへ寝かせて 140mm 上げる。車輪の向きは元のまま
    wheel=[m.ix[b] for b in ('Wheel stem','Guide088','Guide089','Guide090','Guide091','Guide092','Guide093')]; s1,s2,s3,ln=[m.ix[b] for b in ('Strut 1','Strut 2','Strut 3','Strut link')]
    N=lambda i: m.D[:,i]@np.linalg.inv(m.D0[i]); old={i:N(i) for i in (s1,s2,s3,ln)}
    for a_,b_,mv in ((s1,s2,[s2,s3]+wheel),(s2,s3,[s3]+wheel)):
        r=(np.linalg.inv(old[a_])@old[b_])[:,:3,3]; d=-(1-ext)*np.einsum('tij,tj->ti',old[a_][:,:3,:3],r-r[59]); m.D[:,mv,:3,3]+=d
    def turn(ids,own,p,deg):
        q=np.einsum('tij,j->ti',N(own),np.r_[p,1])[:,:3]; c,s=np.cos(np.radians(deg)),np.sin(np.radians(deg)); M=np.tile(np.eye(4),(205,1,1)); M[:,1,1]=M[:,2,2]=c; M[:,1,2]=-s; M[:,2,1]=s
        M[:,:3,3]=q-np.einsum('tij,tj->ti',M[:,:3,:3],q)
        for i in ids: m.D[:,i]=M@m.D[:,i]
    w=ramp(68,79); turn([ln,s1,s2,s3]+wheel,ln,(0,310.,-53.),link*w)
    low=lambda: np.min([(m.V[o]@m.D[:,m.ob[o],1,:3].T).min(0)+m.D[:,m.ob[o],1,3] for o in m.parts(wheel)],0)
    keep=m.D.copy(); lo,hi=-30.,90.   # 腕の角度は、車輪の下端がちょうど足と同じ高さになる値を二分法で決める
    pin=(0,251.5,-78.5)
    for _ in range(20):
        deg=(lo+hi)/2; m.D=keep.copy(); turn([s1,s2,s3]+wheel,ln,pin,deg*w); turn(wheel,s3,(0,136.,-128.),-(deg+link)*w); feet=min(m.at(o,88)[:,1].min() for o in m.parts(m.under('leftFoot'))); lo,hi=(deg,hi) if low()[87]<feet else (lo,deg)
    print('腕の角度',round(deg,1),'車輪下端-床 F69..88',(low()-np.min([(m.V[o]@m.D[:,m.ob[o],1,:3].T).min(0)+m.D[:,m.ob[o],1,3] for o in m.parts(m.under('leftFoot'))],0))[68:88:3].round(1))
    ground(m,fl); board(m,'Guide018',163.,228.5,('housing','Pilot','chest ID'),rin=169.,hands=('Guide041','Guide026'),**a); return m
def u280(stow=20.,rod=110.,kn=.6,py=320.,pr=.65,**a):
    m=Model('280',744/604); trim(m,rod); knuckle(m,kn)
    for o in m.parts([m.ix[f'Guide{i}'] for i in range(110,120)]): v=m.at(o,88); y=v[:,1]; v[:,1]=np.where(y<py,py-(py-y)*pr,y); m.put(o,88,v)   # 腰の花弁も脚に合わせて短くする
    fl=legs(m,102.,38.,stow,104.,277.,((('leftLowerLeg','Ankle LH'),'Guide074','Guide078'),(('rightLowerLeg','Ankle RH'),'Guide096','Guide097'),(('ThirdShin','Ankle LF'),'Guide055','Guide059')),ramp(50,64)); ground(m,fl-(fl[87]-16)*ramp(50,74))   # 浮上は 16mm のまま
    board(m,'Guide020',164.,229.,('housing','Pilot','chest ID'),hands=('Guide043','Guide028'),ride='Guide018',**a); return m
if __name__=='__main__':
    for a in sys.argv[sys.argv.index('--')+1:]:   # 例: 93  /  試算だけ: 93:stow=30,bump=20:<出力.npz>
        n,*r=a.split(':',2); m=globals()['u'+n](**{x.split('=')[0]:float(x.split('=')[1]) for x in (r[0].split(',') if r and r[0] else [])})
        if len(r)<2: m.write(); continue
        F=[tris(o) for o in m.ob]; off=np.cumsum([0]+[len(m.V[o]) for o in m.ob]); cnt=[len(f) for f in F]
        np.savez(r[1],groups=m.bones,labels=list(m.ob),W=m.D,V=np.vstack(list(m.V.values())),F=np.vstack([f+o for f,o in zip(F,off)]),fg=np.repeat(list(m.ob.values()),cnt),fl=np.repeat(np.arange(len(F)),cnt))
        C=np.array([0,174.7,0]); r1=sorted(((float(np.linalg.norm(m.at(o,1)-C,axis=1).max().round(1)),o) for o in m.ob),reverse=True)[:3]; q=np.vstack([m.at(o,88) for o in m.ob]); print('試算',a.split(':')[:2],'F1半径',r1,'F88',q.min(0).round(1),q.max(0).round(1),'三角形',sum(cnt))
