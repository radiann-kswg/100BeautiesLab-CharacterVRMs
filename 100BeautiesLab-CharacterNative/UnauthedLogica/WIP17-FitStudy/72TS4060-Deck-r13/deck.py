"""Localize deck1 and upright1 on a handed-off 4060 GLB, one articulation only."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"72TS-NormalVRM-r11"))
from export import build,digest,pack,unpack,store,bind_gpu_buffers
import verify
path=Path(sys.argv[1])
model=verify.File(path)
motion=model.motion()
def read(name):
    nd,=[n for n in model.nodes if n["name"]==name]
    def get(tag,fallback):
        if (name,tag) in motion:
            t,k=motion[(name,tag)]
            return k[np.maximum(0,np.searchsorted(t,np.arange(205,dtype="f")/24,side="right")-1)]
        return np.tile(nd.get(tag,fallback),(205,1))
    rot=Rotation.from_quat(get("rotation",[0,0,0,1])).as_matrix()
    pos=get("translation",[0,0,0]).astype(float)*1000
    parts=[]
    for pr in model.g["meshes"][nd["mesh"]]["primitives"]:
        v=model.array(pr["attributes"]["POSITION"]).astype(float)*1000
        parts.append(v[model.array(pr["indices"]).reshape(-1,3)])
    v=np.concatenate(parts,axis=0)
    return v,rot,pos
def axes(a):
    e=np.roll(a,1,axis=-2)-a
    n=np.cross(e[:,0],e[:,1])
    return e,n
def examine(a,b):
    i,j=np.where((a.min(1)[:,None,:]<b.max(1)[None,:,:]).all(2)&(a.max(1)[:,None,:]>b.min(1)[None,:,:]).all(2))
    if not len(i):return 0
    x,y=a[i],b[j]
    e,n=axes(x);l,m=axes(y)
    r=np.cross(e[:,:,None,:],l[:,None,:,:]).reshape(len(i),9,3)
    dirs=np.concatenate([r,n[:,None,:],m[:,None,:],np.cross(e,n[:,None,:]),np.cross(l,m[:,None,:])],axis=1)
    s=np.linalg.norm(dirs,axis=2)
    dirs/=np.maximum(1.e-10,s[:,:,None])
    u=np.einsum("nsi,nti->nst",dirs,x);v=np.einsum("nsi,nti->nst",dirs,y)
    depth=np.minimum(u.max(2)-v.min(2),v.max(2)-u.min(2))
    return int(((s<1.e-9)|(depth>.00025)).all(axis=1).sum())
assert model.sha=="de8bb59e704482f1210b479b86934114f5729d2709b2356152b74a7751cb75aa"
from scipy.spatial.transform import Rotation as R
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/norm(x)[...,None]
def rot(a,b):
    c=np.cross(a,b)
    if norm(c)<1.e-8:return np.eye(3)
    return R.from_rotvec(unit(c)*np.arctan2(norm(c),a@b)).as_matrix()
f=9
def frame(v,r,t):
    return v@r[f].T+t[f]
names=['Arm__deck1__'+k+str(i) for k in 'ab' for i in range(7)]
tubes=[read(n) for n in names]
a=tubes[0][2][f]
e=tubes[7][2][f]
b=tubes[13][2][f]+tubes[13][1][f,:,2]*52
print("ends",a,e,b,"lengths",norm(a-e),norm(b-e))
print("F8 and 10",tubes[7][2][8],tubes[7][2][10])
box=frame(*read("Bogie__-1__-1__upright1"))
print("bounds",box.min((0,1)),box.max((0,1)))
static={}
for n in model.nodes:
    if "mesh" not in n or n["name"] in names:continue
    tri=frame(*read(n["name"]))
    static[n["name"]]=(tri,tri.min((0,1)),tri.max((0,1)),tri.min(1),tri.max(1))
def assemble(p):
    out=[];pose=[]
    for i,(v,r,t) in enumerate(tubes):
        start,end=(a,p) if i<7 else (p,b)
        u=unit(end-start)
        mat=rot(r[f-1,:,2],u)@r[f-1]
        trans=start+u*(norm(end-start)-52)*((i%7)/6.)
        out.append(v@mat.T+trans)
        pose.append((trans,mat))
    return out,pose
def check(moving):
    tr=np.concatenate(moving)
    lo,hi=tr.min((0,1)),tr.max((0,1))
    hits={}
    for n,(u,L,H,l,h) in static.items():
        if (lo>H).any() or (hi<L).any():continue
        m=u[((l<=hi)&(h>=lo)).all(1)]
        for j,part in enumerate(moving):
            if n.endswith('deck1__base') and j==0 or n.endswith('deck1__pad') and j==13:continue
            x=m[((m.min(1)<=part.max((0,1)))&(m.max(1)>=part.min((0,1)))).all(1)]
            if len(x):
                nint=examine(part,x)
                if nint:hits[(n,j)]=nint
    return hits
old,_=assemble(e)
assert max(abs(x-frame(*t)).max() for x,t in zip(old,tubes))<.0001
old_hits=check(old)
assert old_hits=={('Bogie__-1__-1__upright1',6):60,('Bogie__-1__-1__upright1',7):28}
new=e+[2.5,-2.,0.]
moved,pose=assemble(new)
assert not check(moved)
g=model.g
anim,=g["animations"]
raw=bytearray(path.read_bytes())
binary=len(raw)-len(model.b)
assert digest(raw)==model.sha
changed=[]
for c in anim["channels"]:
    nm=model.nodes[c["target"]["node"]]["name"]
    if nm not in names:continue
    t=names.index(nm)
    trans,mat=pose[t]
    tag=c["target"]["path"]
    samp=anim["samplers"][c["sampler"]]
    k=samp["output"]
    assert sum(s["output"]==k for s in anim["samplers"])==1
    acc=g["accessors"][k]
    bv=g["bufferViews"][acc["bufferView"]]
    shift=binary+bv.get("byteOffset",0)+acc.get("byteOffset",0)
    data=model.array(k).copy()
    assert data.shape[0]==206 and data.dtype==np.float32
    x=trans/1000 if tag=="translation" else R.from_matrix(mat).as_quat()
    if tag=="rotation" and np.dot(x,data[9])<0:x=-x
    if tag=="rotation":assert min(data[[8,10]]@x)>0
    data[[9,195]]=x
    if "min" in acc:
        assert np.all(data.min(0)>=np.array(acc["min"])-1.e-7) and np.all(data.max(0)<=np.array(acc["max"])+1.e-7)
    raw[shift:shift+data.nbytes]=data.tobytes()
    changed.append((nm,tag))
assert len(changed)>=26
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
glb=out/"CoreDeploy.glb"
store(glb,bytes(raw))
model=verify.File(glb)
motion=model.motion()
test=[read(n) for n in names]
assert not check([frame(*x) for x in test])
delta=[]
angle=[]
for (v,r,t),(V,Q,T) in zip(tubes,test):
    unchanged=np.ones(205,bool)
    unchanged[[9,195]]=False
    assert np.array_equal(v,V) and np.array_equal(r[unchanged],Q[unchanged]) and np.array_equal(t[unchanged],T[unchanged])
    assert np.array_equal(Q[9],Q[195]) and np.array_equal(T[9],T[195])
    for mat in [r,Q]:
        rot_=R.from_matrix(mat[8:11])
        angle.append(np.degrees((rot_[:-1].inv()*rot_[1:]).magnitude()).tolist())
    implied=rot(Q[9,:,2],Q[10,:,2])@Q[9]
    delta.append(np.degrees(R.from_matrix(implied.T@Q[10]).magnitude()))
stats=dict(source=digest(path.read_bytes()),glb=model.sha,edit_mm=[2.5,-2.,0.],elbow_mm=new.tolist(),
           frames=[9,195],changed=changed,oldHits={names[k]:count for (n,k),count in old_hits.items()},
           afterHits={},span_mm=[norm(a-new),norm(b-new)],beforeMaxDeg=float(np.max(angle[::2])),
           afterMaxDeg=float(np.max(angle[1::2])),mismatchAt10Deg=float(max(delta)),unchangedFrames=203)
print("after",len(changed),stats["beforeMaxDeg"],stats["afterMaxDeg"],stats["mismatchAt10Deg"],flush=True)
store(out/"joint.json",stats)
tp="72TS4060-Normal-A"
template=(here.parent/"72TS-Unity-r01/Models"/tp/(tp+"-WIP.vrm")).read_bytes()
assert digest(template)==build.TEMPLATES["4060"]
g,buf=unpack(bytes(raw))
writer,bind=build.skeleton(unpack(template)[0],g,buf)
counts=build.skinned(writer,g,buf,bind)
print("counts",str(counts)[:380],flush=True)
bind_gpu_buffers(writer.g)
writer.g["buffers"]=[dict(byteLength=len(writer.buf))]
writer.g["extensions"]["VRMC_vrm"]["meta"]["version"]="WIP-TS350-Deck-r13"
writer.g["asset"]["generator"]="72TS4060 / deck1 test / r13"
vrm=out/"72TS4060-Normal-Deck-r13-WIP.vrm"
store(vrm,pack(writer.g,writer.buf))
report=verify.inspect(vrm,"4060",source=glb,serial_nodes=("Armor__Coil07",))
assert report["parts"]==1525 and report["shell"]==model.sha
report["counts"]=counts
store(out/"readback.json",report)
print(report["vrm"],report["triangles"],report["parts"])
