"""82 • static design study. Run from the repository root with moderngl, scipy and Pillow."""
from pathlib import Path
import hashlib, json, sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from review import (File,assets,poses,ctx,gl,Image,ImageDraw,ImageFont,np,basis,Rotation)
scratch=Path('.cache/stance-blade82')
scratch.mkdir(parents=True,exist_ok=True)
p,=(here.parents[1]/'Axis/7274IS82').glob('*.vrm')
m=File(p); bones=[m.nodes[j]['name'] for j in m.joints]
clips={c['name']:poses(m,c) for c in m.doc['animations']}
def prims():
 for k,mesh in enumerate(m.doc['meshes']):
  pr,=mesh['primitives'];a=pr['attributes'];xyz=m.get(a['POSITION'])*1000;t=m.get(pr['indices']).astype('i4').reshape(-1,3)
  yield k,mesh['name'],xyz,t,pr

from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
def islands(v,tri):
 pts,idx=np.unique(np.round(v,3),axis=0,return_inverse=True)
 ix=idx.ravel()[tri]; graph=coo_matrix((np.ones(ix.size),(ix.ravel(),np.roll(ix,1,axis=1).ravel())),shape=(len(pts),)*2)
 count,y=connected_components(graph,directed=False)
 for i in range(count):
  u=tri[y[ix[:,0]]==i];yield u,v[u.ravel()]

sha=hashlib.sha256(p.read_bytes()).hexdigest()
assert sha==json.loads((here.parent/'Review/review.json').read_bytes())['units']['82']['sha256']
arm=clips['ArmsCycle']
angles=Rotation.from_matrix(arm[:,bones.index('leftLowerArm'),:3,:3]).magnitude()*180/np.pi
peak=angles.argmax()
carry=np.ptp(arm[:,bones.index('Carry'),1,3])*1000
assert abs(angles[peak]-62)<.01 and abs(carry-81)<.01
assert np.allclose(arm[:,bones.index('chest')],np.eye(4))
colors=np.asarray([c['pbrMetallicRoughness']['baseColorFactor'][:3] for c in m.doc['materials']])**.455
parts=list(prims())
tip=parts[61][2][np.argmax(parts[61][2][:,1])].copy()
tip[2]=290
a=np.deg2rad(18.75)
axis=np.array([np.sin(a),np.cos(a),0])
span=np.array([axis[1],-axis[0],0])
length=np.ptp(parts[61][2]@axis)
assert abs(length-830)<.2
base=tip-length*axis
metal,ivory,dark,heat=2,3,1,10

def foil(row):
    # Each section is a closed, double-sided profile. The dark support and
    # the amber path replace facets of the web, keeping them flush on both sides.
    if row=='A':
        ribs=[(0,-63,111,54),(170,-80,88,54),(222,-79,86,53),(529,-68,100,43),(638,-64,78,34),(733,-38,42,22)]
        curve=[(0,.68),(.07,1),(.15,.96),(.23,.92),(.32,.875),(.41,.83),(.55,.76),(.76,.44),(1,.055)]
        mat=[metal,ivory,dark,heat,dark,ivory,metal,0]
    else:
        ribs=[(0,-63,111,32),(170,-81,90,32),(222,-80,86,31),(412,-74,78,29),(549,-60,60,23),(705,-35,32,13)]
        curve=[(0,.48),(.085,1),(.15,.94),(.21,.89),(.31,.80),(.39,.735),(.49,.65),(.9,.16),(1,.0625)]
        mat=[metal,0,dark,heat,dark,metal,0,metal]
    def ring(s,l,r,depth):
        front=[base+axis*(s+(58*q if s==0 else 0))+span*(l+q*(r-l))+[0,0,z*depth/2] for q,z in curve]
        return np.vstack((front, (np.array(front[::-1])-[0,0,290])*[1,1,-1]+[0,0,290]))
    rows=[ring(*r) for r in ribs]
    materials=mat+[metal]+mat[::-1]+[dark]
    tris=[]
    n=len(materials)
    for k,section in enumerate(rows):
        for i,col in enumerate(materials):
            j=(i+1)%n
            if k==0:tris.append((metal,[section.mean(0),section[j],section[i]]))
            if k==len(rows)-1:
                tris.append((metal,[section[i],section[j],tip]))
            else:
                nextrow=rows[k+1]
                if k==0 and col==heat:col=dark
                tris.extend([(col,[section[i],section[j],nextrow[j]]),(col,[section[i],nextrow[j],nextrow[i]])])
    return tris

def plate(contour,front,back,trim=6,mat=ivory):
    # Beveled convex cheeks, top/bottom outlines drafted separately.
    p=np.array(contour,dtype=float)
    if np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))<0:p=p[::-1]
    e=np.roll(p,-1,axis=0)-p
    n=np.c_[-e[:,1],e[:,0]]/np.linalg.norm(e,axis=1)[:,None]
    b=np.roll(n,1,axis=0)
    inset=p+trim*(n+b)/(1+np.sum(n*b,axis=1)[:,None])
    loops=[np.c_[v,np.full(len(p),z)] for v,z in [(inset,back),(p,back+trim),(p,front-trim),(inset,front)]]
    tr=[]
    for i in range(1,len(p)-1):
        tr.extend([(mat,loops[0][[0,i+1,i]]),(mat,loops[-1][[0,i,i+1]])])
    for a,b in zip(loops,loops[1:]):
        for i in range(len(p)):
            j=(i+1)%len(p)
            tr.extend([(mat,[a[i],a[j],b[j]]),(mat,[b[j],b[i],a[i]])])
    return tr

def panels(row):
    # Keep the existing display, bolts, hot/cold contacts, core box and all pivots.
    result=[]
    for y,sign in ((880,-1),(1072,1)):
        if row=='A':
            points=[(-236,-15),(-205,-66),(170,-66),(236,-30),(236,32),(202,72),(-193,72),(-236,30)]
        else:
            points=[(-233,-19),(-202,-61),(132,-61),(236,-18),(236,37),(191,73),(-184,73),(-233,31)]
        result+=plate([(x,y+sign*h) for x,h in points],320,195)
    if row=='A':
        result+=plate([(-226,916),(-182,916),(-182,1036),(-226,1036)],275,181,4,metal)
    else:
        result+=plate([(-245,891),(-212,916),(-212,1036),(-245,1061)],291,182,5,metal)
        result+=plate([(-124,975),(-88,948),(76,948),(118,975),(76,1004),(-88,1004)],224,196,5,dark)
    return result

def batch(raw):
    tri=np.stack([v for c,v in raw])
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    scale=np.linalg.norm(normals,axis=1)
    assert scale.min()>.01
    nr=normals/scale[:,None]
    cols=colors[[c for c,v in raw]]
    heats=np.array([c==heat for c,v in raw])
    return np.c_[tri.reshape(-1,3),np.repeat(np.c_[nr,cols,heats],3,axis=0)]

def model(row):
    data={}
    def put(bone,arr):
        data.setdefault(bone,[]).append(arr)
    for k,n,v,t,pr in parts:
        a=pr['attributes']
        ids=m.get(a['JOINTS_0'])[:,0]
        assert ids.min()==ids.max() and np.allclose(m.get(a['WEIGHTS_0'])[:,0],1)
        bone=bones[ids[0]]
        if row!='R3' and k in (61,84,85):continue
        if k in (11,82,83):
            for tr,w in islands(v,t):
                if k==11 and w[:,2].max()>300:
                    if row!='R3':continue
                elif k in (82,83) and w[:,1].max()>1030:
                    if row!='R3':continue
                color=colors[pr['material']]
                tag='Blade' if k in (82,83) and w[:,1].max()>1030 else bone
                put(tag,np.c_[v,m.get(a['NORMAL']),np.tile(color,(len(v),1)),np.zeros(len(v))][tr.ravel()])
            continue
        col=colors[pr['material']]
        if k in (61,84,85):bone='Blade'
        put(bone,np.c_[v,m.get(a['NORMAL']),np.tile(col,(len(v),1)),np.full(len(v),int(k==84))][t.ravel()])
    if row!='R3':
        put('Blade',batch(foil(row)))
        put('Panels',batch(panels(row)))
    result={n:np.vstack(arr).astype('f4') for n,arr in data.items()}
    assert sum(map(len,result.values()))<=750000
    return result

def posed(parts,frame):
    if frame==1:return np.vstack(list(parts.values()))
    arr=[]
    for key,v in parts.items():
        j={'Blade':'leftHand','Panels':'chest'}.get(key,key)
        x=arm[frame-1,bones.index(j)]
        q=v.copy()
        q[:,:3]=v[:,:3]@x[:3,:3].T+x[:3,3]*1000
        q[:,3:6]=v[:,3:6]@x[:3,:3].T
        arr.append(q)
    return np.vstack(arr)
