"""py -3.12 -B fuse_vrm.py <元の WIP.vrm> <元の motion.json> <出力フォルダ>
書き出し済みの VRM のまま、一緒に動く骨を代表の骨の子に付け替える(原本の .blend が要らない版。考え方は Deploy-35/fuse.py と同じ)。
 組     静止姿と、内蔵の全クリップの全キーで、互いの位置(0.02mm)と向き(5e-5)が変わらない骨
 代表   組の中で根にいちばん近い骨。人型の骨と、人型の骨を子孫に持つ骨は付け替えない
 書き換え 親子(children)・付け替えた骨の静止姿・その骨のアニメーションのチャンネル(削除)・motion.json のトラック(削除)。頂点・材質・ほかの骨のキー・バイナリは変えない
結果は <出力フォルダ>/fuse.json。全キーの全頂点が元と同じ所にあるかも測る。"""
import sys,json,struct,hashlib,numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as Q
src,mot,out=map(Path,sys.argv[1:4]); raw=src.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]; d=json.loads(raw[20:20+n]); binc=raw[20+n:]; buf=binc[8:]; N=d['nodes']
CT={5126:'<f4'}; NC={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(i):
    a=d['accessors'][i]; v=d['bufferViews'][a['bufferView']]; assert 'byteStride' not in v; return np.frombuffer(buf,CT[a['componentType']],a['count']*NC[a['type']],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1).astype(float)
par={c:i for i,x in enumerate(N) for c in x.get('children',[])}
def poses(nodes,par):
    """静止姿と、全クリップの全キーでの骨の姿勢 (姿勢の数, 骨の数, 4, 4) m。静止姿が先頭"""
    blocks=[[{}, 1]]
    for a in d['animations']:
        ch={}; cnt=1
        for c in a['channels']:
            s=a['samplers'][c['sampler']]; assert s.get('interpolation','LINEAR')=='LINEAR' and c['target']['path'] in('translation','rotation'); y=acc(s['output']); ch[c['target']['node'],c['target']['path']]=y; cnt=max(cnt,len(y))
        assert all(len(y) in(1,cnt) for y in ch.values()); blocks.append([ch,cnt])
    P=sum(c for _,c in blocks); L=np.tile(np.eye(4),(P,len(nodes),1,1)); o=0
    for ch,cnt in blocks:
        for i,x in enumerate(nodes):
            assert 'matrix' not in x and np.allclose(x.get('scale',[1,1,1]),1,atol=1e-6)
            t=ch.get((i,'translation'),np.array([x.get('translation',[0,0,0])],float)); q=ch.get((i,'rotation'),np.array([x.get('rotation',[0,0,0,1])],float))
            L[o:o+cnt,i,:3,3]=t; L[o:o+cnt,i,:3,:3]=Q.from_quat(q).as_matrix()
        o+=cnt
    W=np.empty_like(L); done=set()
    def w(i):
        if i not in done: W[:,i]=w(par[i])@L[:,i] if i in par else L[:,i]; done.add(i)
        return W[:,i]
    for i in range(len(nodes)): w(i)
    return W
W=poses(N,par); J=d['skins'][0]['joints']; assert len(d['skins'])==1
human={v['node'] for v in d['extensions']['VRMC_vrm']['humanoid']['humanBones'].values()}; keep=set()
for h in human:
    while h is not None and h not in keep: keep.add(h); h=par.get(h)
dep=lambda i: 0 if i not in par else 1+dep(par[i]); left=sorted(J,key=dep); new={}
while left:
    r=left.pop(0); rel=np.linalg.inv(W[:,r])[:,None]@W[:,left]; e=np.abs(rel-rel[:1]); same=(e[...,:3,:3].max((0,2,3))<5e-5)&(e[...,:3,3].max((0,2))<2e-5)
    for j,s,x in zip(list(left),same,np.moveaxis(rel,1,0)):
        if not s: continue
        left.remove(j)
        if j in keep or par.get(j)==r: continue
        M=np.eye(4); M[:3,:3]=x[0,:3,:3]; M[:3,3]=(x[:,:3,3].min(0)+x[:,:3,3].max(0))/2; new[j]=(r,M)   # 向きは静止姿、位置は全キーの中ほど
nodes=json.loads(json.dumps(N))
for j,(r,M) in new.items():
    if j in par: nodes[par[j]]['children'].remove(j)
    else: d['scenes'][0]['nodes'].remove(j)
    nodes[r].setdefault('children',[]).append(j); nodes[j]['translation']=[float(v) for v in M[:3,3]]; nodes[j]['rotation']=[float(v) for v in Q.from_matrix(M[:3,:3]).as_quat()]
for x in nodes:
    if x.get('children')==[]: del x['children']
par2={c:i for i,x in enumerate(nodes) for c in x.get('children',[])}
for i in range(len(nodes)):   # 輪が無いこと
    k=0
    while i in par2: i=par2[i]; k+=1; assert k<=len(nodes)
before_ch=[a['channels'] for a in d['animations']]; before=[len(x) for x in before_ch]; d['nodes']=nodes
for a in d['animations']: a['channels']=[c for c in a['channels'] if c['target']['node'] not in new]
W2=poses(nodes,par2); move=np.linalg.norm((W2-W)[:,J,:3,3],axis=-1).max()*1000; turn=np.abs((W2-W)[:,J,:3,:3]).max()
# 全姿勢の全頂点の差(骨ごとに、その骨の頂点の外接箱の角で測れば足りる)
ibm=acc(d['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); box={}
for x in N:
    if 'mesh' not in x: continue
    for p in d['meshes'][x['mesh']]['primitives']:
        a=d['accessors'][p['attributes']['JOINTS_0']]; v=d['bufferViews'][a['bufferView']]; j=np.frombuffer(buf,{5121:'u1',5123:'<u2'}[a['componentType']],a['count']*4,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,4)[:,0]; pos=acc(p['attributes']['POSITION'])
        for k in np.unique(j): q=pos[j==k]; lo,hi=box.get(k,(q.min(0),q.max(0))); box[k]=(np.minimum(lo,q.min(0)),np.maximum(hi,q.max(0)))
vert=0.
for k,(lo,hi) in box.items():
    c=np.array([[x,y,z,1] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]); a=(W[:,J[k]]@ibm[k])@c.T; b=(W2[:,J[k]]@ibm[k])@c.T; vert=max(vert,float(np.linalg.norm((a-b)[:,:3],axis=1).max())*1000)
js=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode(); js+=b' '*(-len(js)%4); out.mkdir(parents=True,exist_ok=True)
(out/src.name).write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(js)+len(binc),len(js),b'JSON')+js+binc)
m=json.loads(mot.read_text(encoding='utf8')); names={nodes[j]['name'] for j in new}; moved={c['target']['node'] for x in before_ch for c in x}; assert not names&{nodes[i]['name'] for i in moved if i not in new},'同じ名前の、動く骨がある'
tb=len(m['tracks']); m['tracks']=[t for t in m['tracks'] if t['bone'] not in names]; (out/mot.name).write_bytes(json.dumps(m,separators=(',',':'),ensure_ascii=False).encode())
r=dict(source=hashlib.sha256(raw).hexdigest(),vrm=hashlib.sha256((out/src.name).read_bytes()).hexdigest(),motion=hashlib.sha256((out/mot.name).read_bytes()).hexdigest(),poses=int(len(W)),joints=len(J),reparented=len(new),
       channels=[before,[len(a['channels']) for a in d['animations']]],tracks=[tb,len(m['tracks'])],bone_move_max_mm=round(float(move),5),bone_turn_max=float(f'{turn:.2e}'),vertex_move_max_mm=round(vert,5),
       parents={nodes[j]['name']:[N[par[j]]['name'] if j in par else None,nodes[r]['name']] for j,(r,_) in new.items()})
(out/'fuse.json').write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8'); print({k:v for k,v in r.items() if k!='parents'},flush=True)
assert vert<.02
