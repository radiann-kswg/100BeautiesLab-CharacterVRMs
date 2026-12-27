"""Five normal units. Only the staged copies are written."""
from pathlib import Path
import sys, json, hashlib, os
OUT=Path(__file__).resolve().parent
SURFACE=OUT.parent/'Normal-Surface'
sys.path[:0]=[str(SURFACE),str(OUT.parent/'Ground-5')]
import surface_frame as sf
from surface_frame import Rig, path, ROOT, HERE, C, R, np, IDS, File, curve, rigid, ANGLES
sys.path.insert(0,str(HERE))
import skids, inlay, build
BUILD=ROOT/'.cache/detail5'
MODELS=OUT/'Models'
# Read only the verified 733a14f input, in a sibling checkout if necessary.
FUSED=Path(os.environ.get('DETAIL5_FIT',OUT.parent))/'Deploy-35/Models'
def save(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
def read(p):return json.loads(p.read_bytes())
def name(n,ext):return MODELS/('7274IS'+n)/f'7274IS{n}-{ext}.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ground(n):
    return path(n,BUILD/'Ground' if n=='280' else HERE/'Models')

def hover():
    # Use the recomputed common-motion source, not Ground-5's former Deploy-35.
    src=path('280',FUSED)
    a=Rig(src)
    if a.sha!='07f9f941f03ecd0446cdfb7d677baa2ff1f676f561849cff9ff0e3a7bd16430c':
        raise ValueError('Set DETAIL5_FIT to the WIP17-FitStudy directory of 733a14f')
    # Resolve the change of support between F46 and 47; F87 is a near-still hold.
    # Derive transforms from the source's rigid groups before correcting clearance.
    from scipy.spatial.transform import RigidTransform
    f=np.sort(np.r_[np.arange(1.,87.),46.46875,88.])
    tr,ang=build.make('280',a,f)
    w=a.world(a.raw)
    depth={}
    def rank(j):
        if j not in depth:depth[j]=1+rank(a.parent[j]) if j in a.parent else 0
        return depth[j]
    master={}
    for i in sorted(a.joints,key=rank):
        for j in master:
            if master[j]!=j:continue
            rel=np.linalg.inv(w[j][:88])@w[i][:88]
            delta=np.abs(rel-rel[:1])
            if delta[:,:3,:3].max()<1.e-5 and delta[:,:3,3].max()<.02:
                master[i]=j
                break
        else:master[i]=i
    memo={}
    def at(j):
        if j in memo:return memo[j]
        b=master[j]
        if b!=j:
            m=at(b)@np.linalg.inv(w[b][45])@w[j][45]
        else:
            h=w[j][45:47]
            if j in a.parent:
                p=a.parent[j]
                h=np.linalg.inv(w[p][45:47])@h
            q=RigidTransform.from_matrix(np.linalg.inv(h[0])@h[1])
            m=h[0]@RigidTransform.from_exp_coords(q.as_exp_coords()*.46875).as_matrix()
            if j in a.parent:m=at(a.parent[j])@m
        memo[j]=m
        return m
    for j in a.joints:
        mat=at(j)
        if j in a.parent:mat=np.linalg.inv(at(a.parent[j]))@mat
        for prop,val,default in [('translation',mat[:3,3]/1000,[0,0,0]),('rotation',R.from_matrix(mat[:3,:3]).as_quat(),[0,0,0,1])]:
            arr=tr.get((j,prop))
            ref=arr[46] if arr is not None else np.asarray(a.nodes[j].get(prop,default))
            if prop=='rotation' and val@ref<0:val=-val
            if arr is None:
                if np.max(abs(ref-val))<1.e-7:continue
                arr=tr[j,prop]=np.tile(ref.astype(float),(88,1))
            arr[46]=val
    low=a.floor(a.skin({k:v[46:47] for k,v in tr.items()}))[0]
    tr[a.root,'translation'][46,1]+=(16-low)/1000
    out={k:x[build.MIRROR].astype('<f4') for k,x in tr.items()}
    build.write('280',a,f,ang,out,ground('280'))

def datum(n):
    if n!='280':return sf.datum(n)
    a=Rig(ground(n))
    panel=next(p for p in a.parts if p['name'].startswith('Armour pelvis G'))
    x,z=np.sin(ANGLES[n]),np.cos(ANGLES[n])
    frame=np.array([[x,0,-z,0],[0,1,0,0],[z,0,x,0],[0,0,0,1.]])
    return a,panel,np.linalg.inv(a.skin({k:v[:1] for k,v in a.raw.items()})[panel['bone']][0])@frame
