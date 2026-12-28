"""755IU.LD1（60）と LE2（23）・LR1（50）・LR3（53）の合体を、1 組ずつ 1 つの VRM に焼く。
動きは Unity の合同再生（LD1-fold/Receiver/LD1Docking.cs）が書き出した全骨の行列が元。変えるのは cassette()・arms()・deck() の 3 か所だけ。
blender -b --factory-startup --python-exit-code 1 -P bake.py -- <LE2|LR1|LR3> <LE2.bin と LE2.txt のあるフォルダ>
内部の単位は mm、座標は glTF（x=左、y=上、z=前）。原点は合体した時の使い手の足元。"""
import sys,json,struct,hashlib
from pathlib import Path
import numpy as np,bpy,bmesh
from mathutils import Matrix,Vector as V
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent.parent;U=HERE.parents[1];ROOT=U.parents[1]
unit,rec=sys.argv[sys.argv.index('--')+1:];rec=Path(rec)
SRC={'host':ROOT/f'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/755IUAutomatons/Armed/755IU-{unit}/755IU-{unit}-Armored-WIP.vrm',
     'LD1':U/'WIP17-FitStudy/Armed-Followup/755IU-LD1/755IU-LD1-Armored-WIP.vrm'}
NAME=f'755IU-{unit}-LD1-Docked';OUT=HERE/NAME/f'{NAME}-WIP.vrm';OUT.parent.mkdir(exist_ok=True)
CORE=.30                       # 渡す間だけ見える LD1 のコアの、三角形を残す割合
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
known=json.loads((U/f'WIP17-FitStudy/Armed-Followup/Unity/{unit}-vs-LD1.json').read_bytes())
assert (sha(SRC['host']),sha(SRC['LD1']),sha(rec/f'{unit}.bin'))==(known['hostSha256'],known['guestSha256'],known['posesSha256']),'検査済みの記録と違う'

class Vrm:
    def __init__(s,path):
        raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0]
        s.d=json.loads(raw[20:20+n]);s.bin=raw[28+n:];s.nodes=s.d['nodes'];sk,=s.d['skins'];s.joints=sk['joints']
        parent={c:i for i,x in enumerate(s.nodes) for c in x.get('children',[])}
        s.up={s.nodes[j]['name']:s.nodes[parent[j]]['name'] if j in parent else None for j in s.joints}
        s.ib={s.nodes[j]['name']:m.reshape(4,4).T.astype(float) for j,m in zip(s.joints,s.get(sk['inverseBindMatrices']))}
        for m in s.ib.values():m[:3,3]*=1000
    def get(s,i):
        a=s.d['accessors'][i];v=s.d['bufferViews'][a['bufferView']]
        t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];w={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        assert 'byteStride' not in v
        return np.frombuffer(s.bin,t,a['count']*w,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    def parts(s):
        for x in s.nodes:
            if 'mesh' not in x:continue
            for p in s.d['meshes'][x['mesh']]['primitives']:
                a=p['attributes'];assert (s.get(a['WEIGHTS_0'])==[1,0,0,0]).all()
                j,=np.unique(s.get(a['JOINTS_0'])[:,0])
                yield dict(name=x['name'],bone=s.nodes[s.joints[j]]['name'],v=s.get(a['POSITION']).astype(float)*1000,
                    n=s.get(a['NORMAL']).astype(float),f=s.get(p['indices']).reshape(-1,3).astype(int),mat=s.d['materials'][p['material']])
def split(p):
    """使い手の前腕の点検板。元は手の骨に付くが、LD1Docking.cs の PinGuards と同じ範囲を前腕へ移す"""
    if p['bone'] not in GUARD:yield p;return
    q=p['v']@A.ib[p['bone']][:3,:3].T+A.ib[p['bone']][:3,3];keep=(q[:,1]>85)&(q[:,2]<-70);t=keep[p['f']]
    assert (t.all(1)==t.any(1)).all()
    for sel,b in((~t[:,0],p['bone']),(t[:,0],p['bone'].replace('Hand','LowerArm'))):
        if sel.any():
            i,f=np.unique(p['f'][sel],return_inverse=True)
            yield dict(p,name=p['name']+('' if b==p['bone'] else ' guard'),bone=b,v=p['v'][i],n=p['n'][i],f=f.reshape(-1,3))
def thin(p):
    v,i=np.unique(p['v'].round(3),axis=0,return_inverse=True);f=i.ravel()[p['f']];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    me=bpy.data.meshes.new('c');me.from_pydata(v.tolist(),[],f.tolist());me.validate();ob=bpy.data.objects.new('c',me);bpy.context.scene.collection.objects.link(ob)
    if len(f)>10000:          # 受け台に載る底の 30 mm は元の形のまま残す
        g=ob.vertex_groups.new(name='g');low=min(q['v'][:,1].min() for q in L.parts() if q['bone']=='Core');g.add(np.flatnonzero(v[:,1]>low+30).tolist(),1,'REPLACE')
        m=ob.modifiers.new('d','DECIMATE');m.ratio=CORE;m.use_collapse_triangulate=True;m.vertex_group='g'
    e=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()));e.shade_smooth_by_angle(angle=.6) if hasattr(e,'shade_smooth_by_angle') else e.set_sharp_from_angle(angle=.6)
    e.calc_loop_triangles();c=np.array([x.co[:] for x in e.vertices]);nn=np.array([x.vector[:] for x in e.corner_normals])
    li=np.array([t.loops[:] for t in e.loop_triangles]).ravel();vi=np.array([l.vertex_index for l in e.loops])[li]
    a,i=np.unique(np.hstack([c[vi],nn[li]]).round(4),axis=0,return_inverse=True)
    p.update(v=a[:,:3],n=a[:,3:],f=i.reshape(-1,3));bpy.data.objects.remove(ob);return p
def box(size,axis=None):
    """金具。元の箱の外へは出さず、角だけ落とす。axis を渡すと、次の段が 0.5 mm の隙間で入る角筒"""
    if axis is not None:
        o=[i for i in range(3) if i!=axis];h=size[axis]/2;a=size[o[0]]/2;b=a-3.5;v=[];n=[]
        for k in range(4):
            c,d=[(1,0),(0,1),(-1,0),(0,-1)][k],[(0,1),(-1,0),(0,-1),(1,0)][k]
            at=lambda r,s,z:[z if i==axis else r*c[o.index(i)]+r*s*d[o.index(i)] for i in range(3)]
            N=lambda s:[0 if i==axis else s*c[o.index(i)] for i in range(3)];Z=lambda s:[s if i==axis else 0 for i in range(3)]
            for q,nn in(([at(a,-1,-h),at(a,1,-h),at(a,1,h),at(a,-1,h)],N(1)),([at(b,-1,-h),at(b,1,-h),at(b,1,h),at(b,-1,h)],N(-1)),
                ([at(a,-1,h),at(a,1,h),at(b,1,h),at(b,-1,h)],Z(1)),([at(a,-1,-h),at(a,1,-h),at(b,1,-h),at(b,-1,-h)],Z(-1))):
                q=np.array(q)
                if np.cross(q[1]-q[0],q[2]-q[0])@nn<0:q=q[::-1]
                v+=[q[0],q[1],q[2],q[0],q[2],q[3]];n+=[nn]*6
        return np.array(v,float),np.array(n,float)
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for x in bm.verts:x.co=V([a*b for a,b in zip(x.co,size)])
    if min(size)>5:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(3,min(size)*.15),segments=1,affect='EDGES',profile=.5)
    bmesh.ops.triangulate(bm,faces=bm.faces);bm.normal_update()
    v=[l.vert.co[:] for f in bm.faces for l in f.loops];n=[f.normal[:] for f in bm.faces for l in f.loops];bm.free();return np.array(v),np.array(n)

A,L=Vrm(SRC['host']),Vrm(SRC['LD1']);twin=unit=='LR3';GUARD=('rightHand','leftHand') if twin else ('rightHand',)
# ---------- 記録を読む ----------
keys=(rec/f'{unit}.txt').read_text(encoding='utf-8-sig').split('\n');keys=[k.strip() for k in keys if k.strip()]
r=np.fromfile(rec/f'{unit}.bin',dtype=[('f','<i4'),('h','<i4'),('w','<f4',(len(keys),3,4))])
W=np.tile(np.eye(4),(len(r),len(keys),1,1));W[:,:,:3]=r['w'];W[:,:,:3,3]*=1000
move=np.r_[True,np.abs(np.diff(W[:,:,:3],axis=0)).max((1,2,3))>.002];W=W[move];FR=r['f'][move]   # 検査用の待ち（止まったコマ）を抜く
s=np.diag([-1.,1,1,1]);W=s@W@s
size={k:np.linalg.norm(W[0,i,:3,:3],axis=0) for i,k in enumerate(keys)}
hw=[k for k in keys if not np.allclose(size[k],1,atol=1e-4)]
for k in hw:W[:,keys.index(k),:3,:3]/=size[k]
K={k:i for i,k in enumerate(keys)};T=lambda p:np.block([[np.eye(3),np.reshape(p,(3,1))],[0,0,0,1]])
ease=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
TRAY=[K['LD1/'+b] for b in('BaseRail','SlideA','SlideB','Tray')]
BODY=[i for i,k in enumerate(keys) if k.startswith('LD1/') and i not in TRAY and k!='LD1/Core']
def cassette():
    """コアを渡した後、LD1 の空の台が帯の中に残ったまま装甲が畳み始め、台と帯・橋がぶつかる。
    コアを持ち上げる→空の台を使い手の下へ抜く→畳み始める、の順に入れ替える（35 コマ増える）"""
    global W,FR
    assert (FR[:51]==np.arange(1,52)).all()
    host=np.r_[0:51,[50]*20,[50]*15,51:len(W)];body=np.r_[0:36,[35]*15,[35]*20,36:51,51:len(W)]
    X=W[host].copy();X[:,BODY]=W[body][:,BODY];park=W[int(np.flatnonzero(FR==83)[0])]
    u=ease(np.arange(1,21)/20)
    for i in TRAY:
        X[51:71,i,:3,3]=W[50,i,:3,3]+u[:,None]*(park[i,:3,3]-W[50,i,:3,3])
        stop=int(np.flatnonzero(FR[body]>=83)[0]);X[71:stop,i]=park[i]
    W=X;FR=FR[body]
def arms():
    """LR3：肘だけで両手を寄せると、前腕が胸の横の張り出しへ最大 46 mm 入る。肩を前へ 40 度回し、肘が胸の前へ出るのを先にして寄せる。
    握っている間の手の左右位置・高さ・向きは記録のまま。手が前へ出る分だけ、使い手は後ろに立つ"""
    h0=lambda f:np.linalg.inv(W[f,K['host/hips']])@W[f]
    hipz=lambda f:W[f,K['host/hips'],2,3];lock=int(np.flatnonzero(FR>120)[0]);old=W.copy();shift=np.zeros(len(W));fwd=np.zeros(len(W))
    for side,sg in(('left',1),('right',-1)):
        u,e,h=(K['host/'+side+b] for b in('UpperArm','LowerArm','Hand'));gun=[i for i in BODY if (keys[i].split('/')[1] in SIDE)==(sg>0)]
        fit=[i for i,k in enumerate(keys) if i>=0 and k in hw and host_of(k) in(side+'Hand',side+'LowerArm')]
        for f in range(len(W)):
            S,E,H=(old[f,i,:3,3] for i in(u,e,h));c=abs(H[0]-E[0])/232.
            if c<1e-4:continue
            a=-sg*np.radians(40)*min(c*2,1);R=lambda t:np.array([[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]])
            r=np.hypot(H[0]-E[0],H[2]-E[2]);el=S+R(a)@(E-S);last=np.arcsin((S+R(-sg*np.radians(40))@(E-S)-[S[0]+sg*51,0,0])[0]*-1/r)
            t=np.interp(min(c,1),[0,.05,.2,.35,1],[0,sg*np.radians(6),sg*np.radians(4),0,last])   # 肩が 16 度回るまで前腕を外へ 6 度まで逃がす
            new=np.array([el[0]+r*np.sin(t),H[1],el[2]+r*np.cos(t)]);side_=new[0]-H[0];fwd[f]=new[2]-H[2]
            W[f,u]=T(S)@np.block([[R(a),np.zeros((3,1))],[0,0,0,1]])@T(-S)@old[f,u]
            W[f,e]=T(el)@np.block([[R(t),np.zeros((3,1))],[0,0,0,1]])
            d=T([side_,0,fwd[f]])
            for i in [h,K['host/GunSocket'+side[0].upper()]]+fit:W[f,i]=d@old[f,i]
            if f>=lock:
                for i in gun:W[f,i]=d@old[f,i]
    full=np.flatnonzero(fwd>fwd.max()-1e-3);z=np.array([hipz(f) for f in range(len(W))])
    go=np.flatnonzero((np.arange(len(W))>=full[0])&(np.r_[0,np.abs(np.diff(z))]>.01));a,b=go[0],go[-1];shift[a:]=-fwd.max()*ease((np.arange(a,len(W))-a+1)/(b-a+1))
    stay=set(BODY)
    for f in range(len(W)):
        for i in range(len(keys)):
            if i in stay and f<lock:continue
            W[f,i,2,3]+=shift[f]
    assert np.abs(W[lock-1,K['host/leftHand'],:3,3]-old[lock-1,K['host/leftHand'],:3,3]).max()<.01
SIDE={k.split('/')[1] for k in keys if k.startswith('LD1/') and 'L' in k.split('/')[1].rstrip('_0123456789')[-1:]}
def host_of(k):
    """足した骨の親。合体した後に腕を動かすと銃と金具が付いてくる"""
    n=k.split('/')[1]
    if k.startswith('LD1/'):
        if n in('BaseRail','SlideA','SlideB','Tray','Core'):return 'chest'
        side='left' if twin and (n.endswith('L') or 'L' in n[-3:]) else 'right'
        g='GunGrip'+('L' if n.rstrip('0123456789_')[-1:]=='L' or 'L' in n[len(n.rstrip('LR0123456789_')):] else 'R')
        return side+'Hand' if n==g else 'LD1_'+g
    if n.startswith(('Carriage','Sill')):return 'hips'
    if n.startswith(('Rail','Bearing','Fork','Jack')):return 'chest'
    i=int(next(c for c in n if c.isdigit())) if not n.startswith('Fore') else 0
    return ('right','left')[i]+('LowerArm' if n.startswith(('Cross','Fore')) else 'Hand')
def deck():
    """元の記録は床を足裏に合わせていて、移動台が床の下 27.5 mm にあった。台を床に置き、使い手をその上に立たせる。
    床に立つ 60 との高さの差は 2 か所で吸収する。コアの受け渡し：レールとフォークを床から見て元の高さに吊り（軸受けとジャッキを長くする）、
    コアを持ち上げる量を増やす。武器の受け取り：手を下ろす支柱を長く伸ばす"""
    c=K['host/Carriage'];up=float(size['host/Carriage'][1]*500-W[0,c,1,3]);assert 27<up<28 and np.ptp(W[:,c,1,3])<1e-3
    y=lambda k:W[:,K['host/'+k],1,3].copy()
    fork=y('Fork0')-y('hips');top=int(np.flatnonzero(FR==51)[0]);u=np.clip((fork-fork[0])/(fork[top]-fork[0]),0,1)    # フォークが上がった割合
    core=np.maximum.accumulate(u)
    lock=int(np.flatnonzero(FR>120)[0])
    drop={}
    for s in ('right','left')[:1+twin]:h=y(s+'Hand');drop[s]=(h.max()-h)/np.ptp(h)
    off=np.full((len(W),len(keys)),up)
    for i,k in enumerate(keys):
        g,n=k.split('/')
        if g=='LD1':
            s='left' if twin and n in SIDE else 'right'
            off[:,i]=up*(core if n=='Core' else 0 if i in TRAY else np.where(np.arange(len(W))<lock,0,1-drop[s]))
        elif k in hw and n.startswith('Fork') or n[:4]=='Jack' and n[-1]=='2':off[:,i]=up*u
        elif n[:4]=='Jack' and n[-1]=='1':off[:,i]=up*u/2
        elif k in hw and n[:4]in('Jack','Rail'):off[:,i]=0
        elif k in hw and n.startswith('Bearing'):off[:,i]=up/2;size[k][1]+=up/1000        # 上の端はそのまま、下へ伸ばす
        else:
            s=n[:-4] if n in('rightHand','leftHand') else {'R':'right','L':'left'}[n[-1]] if n.startswith('GunSocket') else host_of(k)[:-4] if k in hw and host_of(k).endswith('Hand') else None
            if s in drop and not n.startswith('Collar'):off[:,i]=up*(1-drop[s]*(int(n[-1])/4 if n.startswith('Lift') else 1))
    W[:,:,1,3]+=off
    for k in hw:
        if k.startswith('host/Jack'):size[k][1]+=up/2000;W[:,K[k],1,3]-=up/4   # 段の重なりを元と同じ 20 mm に保つ
    assert abs(W[:,c,1,3]-size['host/Carriage'][1]*500).max()<1e-3
cassette()
if twin:arms()
deck()
N=len(W)
base=W[-1,K['host/hips']]@np.linalg.inv(np.linalg.inv(A.ib['hips']));base[1,3]=0   # 使い手の原点
assert np.allclose(base[:3,:3],np.eye(3),atol=1e-5);W=np.linalg.inv(base)@W
# ---------- 骨と部品 ----------
# 755IU の配色では IS Ivory が濃紺、IS Graphite が明るい灰色
MAT=lambda n:'IS '+('Signal' if n.startswith('Signal') else 'Brass' if n.startswith(('Sill','Fork','Wrist','Collar','Latch')) or n[:4]=='Jack' and n[-1]=='1' else
    'Black ceramic' if n=='Carriage' else 'Graphite' if n.startswith(('Cross','Riser')) or n[:4] in('Rail','Lift') and int(n[-1])%2 or n[:4]=='Fore' and int(n[-1])%2==0 else 'Ivory')
end=W[-1];parts=[];bones={}   # 名: (親, 記録の番号)
for b in A.up:bones[b]=(A.up[b],K['host/'+b])
def put(p,name,bone,k,ib):
    m=end[K[k]]@ib;parts.append(dict(p,name=name,bone=bone,v=p['v']@m[:3,:3].T+m[:3,3],n=p['n']@m[:3,:3].T))
for x in A.parts():
    if x['bone']=='Core':continue            # 前の扉は最後まで閉じたまま。見えない使い手のコアは入れない
    for p in split(x):put(p,p['name'],p['bone'],'host/'+p['bone'],A.ib[p['bone']])
for x in L.parts():
    b=x['bone'];k='LD1/'+b;bones['LD1_'+b]=(host_of(k),K[k])
    put(thin(x) if b=='Core' else x,'LD1 '+x['name'],'LD1_'+b,k,L.ib[b])
mats0={m['name']:m for m in A.d['materials']}
for k in hw:
    n=k.split('/')[1];v,nn=box(size[k]*1000,{'Lift':1,'Fore':2}.get(n[:4]));bones['Fit_'+n]=(host_of(k),K[k])
    put(dict(v=v,n=nn,f=np.arange(len(v)).reshape(-1,3),mat=mats0[MAT(n)]),'Fit '+n,'Fit_'+n,k,np.eye(4))
org={b:end[i][:3,3] for b,(_,i) in bones.items()}
order=[];todo=['hips']
while todo:b=todo.pop(0);order.append(b);todo+=[c for c in bones if bones[c][0]==b]
assert len(order)==len(bones),set(bones)-set(order)
ix={b:i for i,b in enumerate(order)}
# 骨の世界行列。合体した姿で全部の骨が無回転になるように直す
P=np.empty((N,len(order),4,4))
for b,i in ix.items():
    e=np.linalg.inv(end[bones[b][1]]);o=np.eye(4);o[:3,3]=org[b];P[:,i]=W[:,bones[b][1]]@e@o
# ---------- 書く ----------
raw=bytearray();views=[];acc=[]
def store(a,kind=5126,bounds=False):
    a=np.asarray(a,{5126:'<f4',5123:'<u2',5125:'<u4'}[kind]);w=a.shape[1] if a.ndim==2 else 1;raw.extend(bytes(-len(raw)%4))
    views.append(dict(buffer=0,byteOffset=len(raw),byteLength=a.nbytes));raw.extend(a.tobytes())
    i=dict(bufferView=len(views)-1,componentType=kind,count=len(a),type={1:'SCALAR',3:'VEC3',4:'VEC4',16:'MAT4'}[w])
    if bounds:i.update(min=a.reshape(-1,w).min(0).tolist(),max=a.reshape(-1,w).max(0).tolist())
    acc.append(i);return len(acc)-1
nodes=[]
for b in order:
    u=bones[b][0];x=dict(name=b,translation=((org[b]-(org[u] if u else 0))/1000).tolist());c=[ix[k] for k in order if bones[k][0]==b]
    if c:x['children']=c
    nodes.append(x)
ibm=[]
for b in order:m=np.eye(4);m[:3,3]=-org[b]/1000;ibm.append(m.T.ravel())
ibm=store(ibm);mats=[];meshes=[]
for p in parts:
    m=p['mat'];same=[i for i,x in enumerate(mats) if x==m]
    if not same:
        if any(x['name']==m['name'] for x in mats):m=dict(m,name=m['name']+' LD1');same=[i for i,x in enumerate(mats) if x==m]
        if not same:mats.append(m);same=[len(mats)-1]
    n=len(p['v']);nodes.append(dict(name=p['name'],skin=0,mesh=len(meshes)))
    meshes.append(dict(name=p['name'],primitives=[dict(attributes=dict(POSITION=store(p['v']/1000,bounds=True),NORMAL=store(p['n']/np.linalg.norm(p['n'],axis=1,keepdims=True)),
        JOINTS_0=store(np.tile([ix[p['bone']],0,0,0],(n,1)),5123),WEIGHTS_0=store(np.tile([1,0,0,0],(n,1)))),indices=store(p['f'].ravel(),5125),material=same[0])]))
time=store(np.arange(N)/24,bounds=True);anim=dict(name='Dock',channels=[],samplers=[]);tracks=[]
def channel(b,path,a):
    anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=ix[b],path=path)));anim['samplers'].append(dict(input=time,output=store(a),interpolation='LINEAR'))
    tracks.append(dict(bone=b,rotation=path=='rotation',data=(a*([1,-1,-1,1] if path=='rotation' else [-1,1,1])).ravel().round(7).tolist()))
for b,i in ix.items():
    u=bones[b][0];loc=P[:,i] if u is None else np.linalg.inv(P[:,ix[u]])@P[:,i];t=loc[:,:3,3]/1000
    if np.abs(t-nodes[i]['translation']).max()>1e-6:channel(b,'translation',t)
    q=[Matrix(m[:3,:3].tolist()).to_quaternion() for m in loc]
    for a,c in zip(q,q[1:]):
        if a.dot(c)<0:c.negate()
    q=np.array([[c.x,c.y,c.z,c.w] for c in q])
    if np.abs(q[:,:3]).max()>1e-6:channel(b,'rotation',q)
e=A.d['extensions']['VRMC_vrm']
ext=dict(specVersion='1.0',meta=dict(e['meta'],name=NAME,version='WIP17'),expressions=dict(custom={}),
    humanoid=dict(humanBones={k:dict(node=ix[A.nodes[v['node']]['name']]) for k,v in e['humanoid']['humanBones'].items()}))
raw.extend(bytes(-len(raw)%4))
doc=dict(asset=dict(version='2.0',generator='755IU Dock / Blender'),scene=0,scenes=[dict(nodes=[0]+list(range(len(order),len(nodes))))],nodes=nodes,meshes=meshes,materials=mats,
    skins=[dict(joints=list(range(len(order))),skeleton=0,inverseBindMatrices=ibm)],animations=[anim],extensionsUsed=['VRMC_vrm','VRMC_materials_mtoon'],
    extensions=dict(VRMC_vrm=ext),accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw))])
j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4)
OUT.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(raw),len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\0')+raw)
(OUT.parent/f'{NAME}-dock.json').write_text(json.dumps(dict(model=NAME,frames=N,fps=24,tracks=tracks),separators=(',',':'))+'\n',encoding='utf8')
# ---------- 読み戻して、元の 2 機を記録の行列で動かした姿と比べる ----------
B=Vrm(OUT);an=B.d['animations'][0];tr={(c['target']['node'],c['target']['path']):B.get(an['samplers'][c['sampler']]['output']) for c in an['channels']};err=0
got={p['name']:p for p in B.parts()};src=[('host/',x) for y in A.parts() if y['bone']!='Core' for x in split(y)]+[('LD1/',x) for x in L.parts() if x['bone']!='Core']
for f in range(0,N,7):
    w={}
    for b in order:
        i=ix[b];m=Matrix.LocRotScale(V(tr[i,'translation'][f].tolist() if (i,'translation') in tr else nodes[i]['translation'])*1000,
            Matrix.Identity(3).to_quaternion() if (i,'rotation') not in tr else __import__('mathutils').Quaternion(tr[i,'rotation'][f][[3,0,1,2]].tolist()),None)
        w[b]=(w[bones[b][0]] if bones[b][0] else np.eye(4))@np.array(m)
    for side,x in src:
        V0=A if side=='host/' else L;m=W[f,K[side+x['bone']]]@V0.ib[x['bone']];g=got[('LD1 ' if side=='LD1/' else '')+x['name']];h=w[g['bone']]@B.ib[g['bone']]
        err=max(err,np.abs((x['v'][::50]@m[:3,:3].T+m[:3,3])-(g['v'][::50]@h[:3,:3].T+h[:3,3])).max())
assert err<.05,err
info=dict(model=NAME,sha256=sha(OUT),bytes=OUT.stat().st_size,frames=N,removedWaits=int((~move).sum()),triangles=int(sum(len(p['f']) for p in parts)),
    coreTriangles=int(sum(len(p['f']) for p in parts if p['bone']=='LD1_Core')),fittingTriangles=int(sum(len(p['f']) for p in parts if p['name'].startswith('Fit '))),
    bones=len(order),meshes=len(meshes),materials=len(mats),readbackErrorMm=round(float(err),5),
    clipFrame={str(k):int(np.flatnonzero(FR==k)[0]+1) for k in(36,51,83,111,120,121,145)},sources={k:sha(p) for k,p in SRC.items()},posesSha256=known['posesSha256'])
(OUT.parent/'bake.json').write_text(json.dumps(info,indent=1)+'\n',encoding='utf8');print(json.dumps(info))
