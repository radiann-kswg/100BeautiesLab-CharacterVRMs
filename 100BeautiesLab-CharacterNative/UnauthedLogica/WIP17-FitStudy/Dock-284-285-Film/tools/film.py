"""284・285 の合体動画を、181・182 の合体動画と同じスタジオ（shoot.py の照明・床・背景・色変換）で撮る。
構図は CreationsDB の前の版（方位 -23 度・仰角 9 度・1080 四方）のまま。VRM と動きは変えない。
blender -b -t 2 --factory-startup --python-exit-code 1 -P film.py -- <出力フォルダ> <a-b または F,F,..>
"""
import sys,json,struct,math
from pathlib import Path
import numpy as np,bpy
from mathutils import Matrix as M,Vector as V,Quaternion as Q
sys.dont_write_bytecode=True
out,fr=sys.argv[sys.argv.index('--')+1:]
out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
study=Path(__file__).resolve().parents[2];root=study.parents[2]
src=root/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Docked/7274IS284-285/7274IS284-285-Docked-WIP.vrm'
FRAMES=241

def load(path):
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];return raw,json.loads(raw[20:20+n]),28+n

# 1. スタジオは 181・182 の撮影スクリプトの行をそのまま使う（読み込みと材質の行は除く）
ref=study/'Dock-181-182/tools/shoot.py'
text=ref.read_text(encoding='utf8')
studio=text[text.index('C=M('):text.index('mats=[]')]
spp='8'
exec(compile(studio,str(ref),'exec'))
floor=bpy.context.object

raw,d,off=load(src)
def get(i):
    a=d['accessors'][i];k={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];bv=d['bufferViews'][a['bufferView']]
    assert 'byteStride' not in bv and 'sparse' not in a
    return np.frombuffer(raw,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*k,off+bv.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)

# 2. 同じ名前の材質（装甲・骨組・鋼・ゴム・入力）は、181・182 の色と金属感・粗さで描く
same={m['name']:m for m in load(study/'Dock90-181-182-Walk/7274IS181-182-Docked-WIP.vrm')[1]['materials']}
SHARED={'IS Armor','IS Frame','IS Steel','IS Rubber','IS Input'}
mats=[]
for x in d['materials']:
    y=same[x['name']] if x['name'] in SHARED else x
    m=bpy.data.materials.new(x['name']);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;p=y['pbrMetallicRoughness']
    b['Base Color'].default_value=p['baseColorFactor'];b['Metallic'].default_value=p['metallicFactor'];b['Roughness'].default_value=p['roughnessFactor']
    b['Emission Color'].default_value=(*y.get('emissiveFactor',[0,0,0]),1);b['Emission Strength'].default_value=1;mats.append(m)

# 3. 剛体（1 頂点 1 骨）なので、骨ごとに分けて行列だけを動かす
nodes=d['nodes'];par={c:i for i,x in enumerate(nodes) for c in x.get('children',[])};sk=d['skins'][0];J=sk['joints']
ib=[M(m.reshape(4,4).T.tolist()) for m in get(sk['inverseBindMatrices'])]
obs=[];tri=0
for x in nodes:
    if 'mesh' not in x:continue
    for p in d['meshes'][x['mesh']]['primitives']:
        a=p['attributes'];P=get(a['POSITION'])[:,[0,2,1]]*[1,-1,1];N=get(a['NORMAL'])[:,[0,2,1]]*[1,-1,1];F=get(p['indices']).reshape(-1,3).astype('i8')
        w=get(a['WEIGHTS_0']);assert w.max(1).min()>.999
        j=get(a['JOINTS_0'])[np.arange(len(w)),w.argmax(1)];fj=j[F];assert (fj==fj[:,:1]).all()
        for k in np.unique(fj[:,0]):
            f=F[fj[:,0]==k];u,inv=np.unique(f,return_inverse=True)
            me=bpy.data.meshes.new(x['name']);me.from_pydata(P[u].tolist(),[],inv.reshape(-1,3).tolist());me.update()
            me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.normals_split_custom_set_from_vertices(N[u].tolist());me.materials.append(mats[p['material']])
            o=bpy.data.objects.new(x['name'],me);s.collection.objects.link(o);obs.append((o,int(k),x['name'],P[u]));tri+=len(f)
assert tri==sum(d['accessors'][p['indices']]['count']//3 for m in d['meshes'] for p in m['primitives'])

an,=[a for a in d['animations'] if a['name']=='Dock']
tr={(c['target']['node'],c['target']['path']):get(an['samplers'][c['sampler']]['output']) for c in an['channels']}
assert {len(v) for v in tr.values()}=={FRAMES}
def pose(f):
    W={}
    def world(n):
        if n not in W:
            x=nodes[n];t=tr[n,'translation'][f-1] if (n,'translation') in tr else x.get('translation',(0,0,0));r=tr[n,'rotation'][f-1] if (n,'rotation') in tr else x.get('rotation',(0,0,0,1))
            W[n]=(world(par[n]) if n in par else M.Identity(4))@M.LocRotScale(V(map(float,t)),Q((float(r[3]),*map(float,r[:3]))),None)
        return W[n]
    return [C@world(n)@ib[i]@C.transposed() for i,n in enumerate(J)]

# 4. 構図：前の版と同じ角度・同じ測り方（メッシュごとの軸平行の箱を回した外接）で、全コマを画面の 88 % に収める
turn=M.Rotation(math.radians(9),3,'X')@M.Rotation(math.radians(-23),3,'Z');T=np.array(turn)
lo=np.full(3,np.inf);hi=-lo;top=0
for f in range(1,FRAMES+1):
    B=[np.array(m) for m in pose(f)]
    box={}
    for _,k,n,p in obs:
        q=p@B[k][:3,:3].T+B[k][:3,3];l,h=box.get(n,(q.min(0),q.max(0)));box[n]=np.minimum(l,q.min(0)),np.maximum(h,q.max(0))
    for l,h in box.values():
        top=max(top,h[2]);q=np.array([[(l,h)[i>>e&1][e] for e in range(3)] for i in range(8)])@T.T;lo=np.minimum(lo,q.min(0));hi=np.maximum(hi,q.max(0))
c=(lo+hi)/2
bpy.ops.object.camera_add();cam=s.camera=bpy.context.object;cam.data.type='ORTHO';cam.data.clip_end=1000
cam.matrix_world=turn.transposed().to_4x4()@M.Translation(V((c[0],c[1]-20,c[2])))@M.Rotation(math.pi/2,4,'X')
cam.data.ortho_scale=max((hi-lo)[0],(hi-lo)[2])/.88
s.render.resolution_x=s.render.resolution_y=1080;s.render.resolution_percentage=100

# 5. 照明は画面の幅に合わせて相似に拡大する（明るさは距離の 2 乗で補う）。向きもカメラから見て 181・182 と同じにする
k=cam.data.ortho_scale/3.65
spin=M.Rotation(math.atan2(-math.cos(math.radians(23)),math.sin(math.radians(23)))-math.atan2(-.57,1),4,'Z')
for l in [o for o in s.objects if o.type=='LIGHT']:
    l.matrix_world=spin@M.Translation(l.location*k)@l.rotation_euler.to_matrix().to_4x4();l.data.energy*=k*k;l.data.size*=k
# 仰角が低いぶん遠くの床が広く写って暗くなるので、遠くの床だけ明るくして 181・182 の背景の階調に寄せる（FAR が調整つまみ）
FAR=1.45;nt=g.node_tree;N=nt.nodes.new;L=nt.links.new
geo=N('ShaderNodeNewGeometry');ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';mp=N('ShaderNodeMapRange');mp.interpolation_type='SMOOTHSTEP'
mp.inputs['From Min'].default_value=2.5;mp.inputs['From Max'].default_value=8
mix=N('ShaderNodeMix');mix.data_type='RGBA';base=nt.nodes['Principled BSDF'].inputs['Base Color'];near=tuple(base.default_value)
cs=[i for i in mix.inputs if i.type=='RGBA'];cs[0].default_value=near;cs[1].default_value=(*(v*FAR for v in near[:3]),1)
L(geo.outputs['Position'],ln.inputs[0]);L(ln.outputs['Value'],mp.inputs['Value']);L(mp.outputs['Result'],mix.inputs[0]);L(next(o for o in mix.outputs if o.type=='RGBA'),base)
print('SETUP',src.name,tri,len(obs),'scale',round(cam.data.ortho_scale,4),'top',round(top,3),'k',round(k,3),flush=True)

fs=range(*(lambda a,b:(int(a),int(b)+1))(*fr.split('-'))) if '-' in fr else [int(v) for v in fr.split(',')]
for f in fs:
    p=out/f'{f:03d}.png'
    B=pose(f)
    for o,j,*_ in obs:o.matrix_world=B[j]
    s.render.filepath=str(p);bpy.ops.render.render(write_still=True)
