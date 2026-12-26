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
    def __init__(s,n,k):
        s.n=n; f=here.parent/f'Normal-7B/Models/7274IS{n}/7274IS{n}-jointed.blend'; s.src=hashlib.sha256(f.read_bytes()).hexdigest()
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
        s.c=np.zeros((len(s.bones),3)); s.k=k   # c: 静止姿で骨を動かす量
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
        base=s.c.copy(); rest={i:np.eye(4) for i in range(len(s.bones))}
        for i in rest: rest[i][:3,3]=s.shift[i]
        for o in s.obs:
            v=hom(hom(s.V[o.name],rest[s.ob[o.name]]),Ai); o.data.vertices.foreach_set('co',v.astype('f4').ravel()); o.data.update()
        R=s.R.copy(); R[:,:3,3]+=s.shift+s.c
        P=np.array([[s.D[t,i]@np.linalg.inv(rest[i])@R[i] for i in range(len(s.bones))] for t in range(205)])
        bpy.context.view_layer.objects.active=s.rig; bpy.ops.object.mode_set(mode='EDIT')
        for b in s.rig.data.edit_bones: b.use_connect=False
        for b in s.rig.data.edit_bones:
            L=b.length*s.k; M=Matrix(Ai@R[s.ix[b.name]]@A); b.matrix=M; b.length=L
        bpy.ops.object.mode_set(mode='OBJECT')
        Rb=np.array([np.array(b.matrix_local) for b in s.rig.data.bones]); err=np.abs(Rb-Ai@R@A).max(); assert err<1e-4,err   # 骨の向きは単精度。動きは実際の Rb から計算し直す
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
        sc.frame_set(88); out=here/f'Models/7274IS{s.n}'; out.mkdir(parents=True,exist_ok=True)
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

def u82():
    k=770/620; m=Model('82',k); cut,E,stow,lo,hi=130.,20.,30.,72.,262.;
    for o in m.parts([m.ix['Guide071'],m.ix['Guide052']]):   # 腿の節を小さくして、縮めた膝の輪と離す
        c=np.array([(56 if m.bones[m.ob[o]]=='Guide071' else -56)*k,274*k,0]); m.put(o,88,(m.at(o,88)-c)*.68+c)
    fl=m.floor(); g=lambda y: np.where(y>hi,y,np.where(y<lo,y+cut,hi-(hi-y)*(hi-lo-cut)/(hi-lo))); m.shift=np.zeros((len(m.bones),3)); D88=m.D[87].copy()
    for s in ('left','right'):   # 脛の中ほどだけを cut 縮め、膝の伸びを E 残す
        sh=m.under(s+'LowerLeg'); T,S=m.D[:,m.ix[s+'UpperLeg']]@np.linalg.inv(D88[m.ix[s+'UpperLeg']]),m.D[:,m.ix[s+'LowerLeg']]@np.linalg.inv(D88[m.ix[s+'LowerLeg']])
        guide=m.ix['Guide069' if s=='left' else 'Guide050'],m.ix['Guide075' if s=='left' else 'Guide056']; T,S=[m.D[:,i]@np.linalg.inv(D88[i]) for i in guide]
        rel=(np.linalg.inv(T)@S)[:,1,3]; u=ramp(49,59); e=(rel[0]-cut+stow)*(1-u)+E*u-rel
        for o in m.parts(sh): w=m.at(o,88); w[:,1]=g(w[:,1]); m.put(o,88,w)
        for i in sh: y=(D88[i]@np.r_[m.R[i,:3,3],1])[1]; m.c[i,1]=g(y)-y; m.shift[i,1]+=E
        m.D[:,sh,:3,3]+=T[:,:3,1]*e[:,None]   # 添字の並びは (骨,コマ,3)
    m.D[:,:,1,3]+=(fl-m.floor())[:,None]; m.shift[:,1]-=cut+E
    z0,ymid,rin,rod,fz=130*k,182*k,169.4,42.,17.1; dy=174.7-ymid
    for o in m.parts([m.ix['Guide019']]):
        if 'rod' in o:   # 支柱は板の裏まで届かせる
            v=m.at(o,1); low='352' in o; v[:,1]-=-9.5 if low else rod; v[:,0]+=9*np.sign(v[:,0].mean())*low   # 下の2本は扉と手の隙間(x=±15)へ
            tip=v[:,2]>z0-2; v[tip,2]+=np.sqrt(rin**2-(v[tip,1]-ymid)**2-v[tip,0]**2)-v[tip,2].max()+.8; m.put(o,1,v)
        else: curve(m,o,ymid,rin,.85,.63,z0,13*k if any(w in o for w in('housing','Pilot','chest ID')) else 0,(8.7,.45) if 'tube' in o else None)
    m.move(['Guide019'],np.array([0,dy,0])*(1-ramp(18,34))[:,None]+np.array([0,0,1])*(fz*ramp(50,60)+26*ramp(2,9)*(1-ramp(52,60)))[:,None])
    m.move(['Guide040','Guide026','Link hand L0 rod','Link hand L1 rod','Link hand R0 rod','Link hand R1 rod'],np.array([0,0,-4.])*(1-ramp(13,24))[:,None])
    m.move(['Guide002'],np.array([0,0,-4.])*(1-ramp(3,9))[:,None])
    return m
for n in sys.argv[sys.argv.index('--')+1:]: globals()['u'+n]().write()
