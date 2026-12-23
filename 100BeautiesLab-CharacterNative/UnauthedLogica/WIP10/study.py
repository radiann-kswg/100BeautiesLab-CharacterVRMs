"""Rigid deployment study, in mm. All parts are constructed at storage coordinates.
An origin for each rig channel is translated to its deployed position before binding.
"""
import hashlib,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
number,base=sys.argv[sys.argv.index("--")+1:]
base=Path(base)
ident="7274IS"+number
model=ident
dest=base/"Armored"
spec=json.loads((dest/"7274-armored-wip.json").read_text(encoding="utf-8-sig"))
item,=[r for r in spec["models"] if r["id"]==ident]
out=base/ident
out.mkdir(exist_ok=True)
alice,looka=number=="181",number=="182"
quad=item["legs"]==4
tripod=item["legs"]==3
hover=number=="27"
floor=16 if hover else 0
H=item["standard_mm"]
cfg=json.loads(Path(__file__).with_name("Source").joinpath("design-spec.json").read_text(encoding="utf8"))["models"][ident]
assert cfg["height"]==H
Z=cfg["core_centre"][2]
hw=cfg["head_w"]/2
hh=cfg["head_h"]
tw=cfg["torso_w"]/2
th=cfg["torso_h"]
td=cfg["torso_d"]/2
ground=.1747
digest=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def mm(x,y,z):return Vector((x,y,z))*.001
bpy.ops.wm.read_homefile(use_empty=True)
scene=bpy.context.scene
scene.world=bpy.data.worlds.new("Studio")
scene.frame_start,scene.frame_end,scene.render.fps=1,205,24
parts,bind,bones={},{},{}
origin=Matrix.Identity(4)
exec(compile(Path(__file__).with_name("part_shapes.py").read_bytes(),"part_shapes.py","exec"))
def insert(n,obj,key,track,assembly):
    assert track in bones and n not in parts and len(n.encode())<63,n
    obj.name=obj.data.name=n
    obj.data.materials.append(mats[key])
    obj["Assembly"]=track
    parts[n]=obj
    bind[n]=track

def joint(name,parent,a,b,neutral=origin):
    bones[name]=(parent,mm(*a),mm(*b),name,neutral)
W,M,N,K,G,E,A="Ceramic","Steel","Charcoal","Glass","Brass","Cyan","Accent"
# 181 standard PBR factors. Match the white family without tinting the housed core.
finish(W,(0.779999971,0.829999983,0.839999974),0.08)
finish(A,(0.50888133,0.590618849,0.637596846),0.08)
finish(M,(0.194617838,0.296138257,0.346704066),0.36)
finish(N,(0.020288562,0.033104766,0.049706567),0.08)
finish(K,(0.008023193,0.014443844,0.020288562),0.08)
finish(G,(0.806952238,0.450785786,0.097587347),0.36)
finish(E,(0.064803265,0.617206573,0.651405632),0.08)
C='chest'
def rect(name,key,pos,dims,t=C,r=4):
    box(name,key,*pos,*dims,t,r)
def plate(name,key,x,y,z,w,h,bevel,d,t):
    a,b=w/2,h/2
    prism(name,key,[(x+i,z+j) for i,j in ((-a+bevel,-b),(a-bevel,-b),(a,-b+bevel),
          (a,b-bevel),(a-bevel,b),(-a+bevel,b),(-a,b-bevel),(-a,-b+bevel))],y-d/2,y+d/2,t, min(4,d/5))
def link(name,k,a,b,r,t=C,steps=24):
    rod(name,k,a,b,r,t,steps)
def lens(name,x,y,z,r,t):
    link(name+" well",K,(x,y+5,z),(x,y-10,z),r,t,32)
    face_ring(name+" rim",M,x,y-8,z,r*.96,r*.70,6,t)
    link(name+" optic",E,(x,y-10,z),(x,y-16,z),r*.61,t,32)
def numberplate(tag,x,y,z,t,scale=1):
    rect(tag+" plaque",N,(x,y,z),(111*scale,6,54*scale),t,2)
    for i,digit in enumerate(number):
        for j in {"0":"012345","1":"12","2":"01643","3":"01623","4":"5612","5":"05623",
                  "6":"056234","7":"012","8":"0123456","9":"015623"}[digit]:
            a,b=[(0,17),(10,8),(10,-8),(0,-17),(-10,-8),(-10,8),(0,0)][int(j)]
            w,h=(19,3) if a==0 else (3,15)
            rect(tag+str(i)+j,W,(x+(a+31*(i-(len(number)-1)/2))*scale,y-3.8,z+b*scale),
                 (w*scale,2,h*scale),t,0)
def hub(name,x,y,z,r,t,s):
    for i,(a,b,k,f) in enumerate([(-1,1,N,1),(.92,1.1,M,.83),(1.1,1.14,K,.57),(1.14,1.2,G,.37)]):
        link(name+str(i),k,(x+a*r*s,y,z),(x+b*r*s,y,z),r*f,t)
"""Armored undercarriages in mm. Loaded from build_armored.py in the rig namespace."""

def ring_axis(n,k,a,b,r,inner,t):
    # Through-bore made with four quad strips. Outside + inside and two ends.
    axis=(Vector(b)-Vector(a)).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    points=[]
    faces=[]
    steps=24
    for i in range(steps):
        unit=u*cos(2*pi*i/steps)+v*sin(2*pi*i/steps)
        for c,rad in [(a,inner),(a,r),(b,r),(b,inner)]:
            points.append(Vector(c)+unit*rad)
        for j in range(4):
            q=i*4+j
            z=i*4+(j+1)%4
            faces.append((q,z,(z+4)%(4*steps),(q+4)%(4*steps)))
    shell(n,k,points,faces,t,0)


finish(W,(.873,.833,.727))
finish(A,(.58,.65,.68),.19)
finish("Navy",(.03,.054,.102),.33)
finish("Flame",(.025,.25,.29),.24)
routes={}
def smooth(f,a,b):
    u=max(0,min(1,(min(f,206-f)-a)/(b-a)))
    return u*u*(3-2*u)
def travel(f,a,b,x=0,y=0,z=0):return Vector((x,y,z))*smooth(f,a,b)
def at(n,parent,a,b,path,neutral=origin):
    joint(n,parent,a,b,neutral)
    routes[n]=path
def still(f):return Vector((0,0,0))
def straight(a,b,x=0,y=0,z=0):return lambda f:travel(f,a,b,x,y,z)

def patch(n,t,x1,x2,a,b,r1=169,r2=174,key=W,steps=12,na=16):
    verts=[]; faces=[]
    for r in (r1,r2):
        for i in range(steps+1):
            u=math.asin(x1/174)+(math.asin(x2/174)-math.asin(x1/174))*i/steps
            for j in range(na+1):
                v=math.radians(a+(b-a)*j/na)
                verts.append((r*sin(u),-r*cos(u)*cos(v),r*cos(u)*sin(v)))
    w=na+1
    h=(steps+1)*w
    for i in range(steps):
        for j in range(na):
            k=i*w+j
            for o in (0,h):faces.append(tuple(k+o+d for d in (0,1,w+1,w)))
    for k in (0,steps*w):
        for j in range(na):faces.append(tuple(k+j+d for d in (0,1,h+1,h)))
    for j in (0,na):
        for i in range(steps):faces.append(tuple(i*w+j+d for d in (0,w,h+w,h)))
    shell(n,key,verts,faces,t)
    parts[n]["Storage"]="Spherical sector"


def wheel(n,t,x,y,z,r,w,sign=1,omni=False):
    # Solid tire with two stepped rims and a recessed axle end.
    nstep=24
    join_rings(n+" tyre",N,[[(x+d*w,y+r*q*cos(2*pi*i/nstep),z+r*q*sin(2*pi*i/nstep)) for i in range(nstep)]
        for d,q in ((-.5,.82),(-.38,1),(.38,1),(.5,.82))],t)
    link(n+" boss",A,(x-w*.51,y,z),(x+w*.51,y,z),r*.69,t,16)
    link(n+" shaft",K,(x-w*.52,y,z),(x+w*.52,y,z),r*.46,t,16)
    link(n+" pin",G,(x-w*.54,y,z),(x+w*.54,y,z),r*.27,t,16)
    if omni:
        for j in range(8):
            a=j*pi*.25
            link(n+" vane"+str(j),M,(x-w*.45,y+.8*r*cos(a),z+.8*r*sin(a)),(x+w*.45,y+.8*r*cos(a),z+.8*r*sin(a)),.19*r,t,8)



import numpy as np,re
sys.path.insert(0,str(Path(__file__).parent))
from readsource import source
glb=Path(__file__).with_name("Source")/(ident+"-normal-design-v2.glb")
digest=hashlib.sha256(glb.read_bytes()).hexdigest()
original=source(glb)
V=Vector
T=Matrix.Translation
C="chest"
I=Matrix.Identity(4)
def xyz(v):return mm(*v)
def mid(points):return V((points.max(axis=0)+points.min(axis=0))*.5)
def shift(v):return T(xyz(v))
def around(a,r,b):return shift(b)@r@shift(-V(a))
def centered(n):return mid(original[n][0])
def rot(ax,a):return Matrix.Rotation(math.radians(a),4,ax)
def up(n,p,a,b,neutral=I):joint(n,p,a,b,neutral)
up("hips",None,(0,0,Z-145),(0,0,Z-99))
up("spine","hips",(0,0,Z-99),(0,0,Z-52))
up(C,"spine",(0,0,Z-52),(0,0,Z+72))
up("neck",C,(0,0,Z+72),(0,0,H-hh+4))
up("head","neck",(0,0,H-hh+4),(0,0,H))
keys=list(original)
legs=cfg["legs"]
mapleg={}
for sign,side in ((-1,"right"),(1,"left")):
    tag="R" if sign<0 else "L"
    shoulder=centered(tag+" shoulder axle")
    shoulder.x=sign*abs(centered(tag+" elbow").x)
    up(side+"Shoulder",C,(sign*90,shoulder.y,shoulder.z),shoulder)
    neutral=around(shoulder,rot('Y',-sign*90),shoulder)
    prev=side+"Shoulder"
    for i,k in enumerate(("UpperArm","LowerArm","Hand")):
        up(side+k,prev,shoulder+V((sign*i*85,0,0)),shoulder+V((sign*(i+1)*85,0,0)),neutral)
        prev=side+k
    groups=sorted([k for k,l in legs.items() if l["hip"][0]*sign>0],key=lambda k:-legs[k]["hip"][1])
    for j,k in enumerate(groups):
        a,b,c=[V(legs[k][p]) for p in ("hip","knee","ankle")]
        if (b-a).length<10:b=(a+c)*.5
        prev="hips"; names=[]
        for t,u,v in (("UpperLeg",a,b),("LowerLeg",b,c),("Foot",c,c+V((0,-36,0)))):
            key=side+("Front" if j else "")+t
            up(key,prev,u,v)
            names.append(key)
            prev=key
        mapleg[k]=names
if tripod:
    a,b,c=[V(legs["gate1"][p]) for p in ("hip","knee","ankle")]
    up("Third","hips",a,b)
    up("ThirdShin","Third",b,c)
    up("ThirdPad","ThirdShin",c,c+V((0,-30,0)))
    mapleg["gate1"]=["Third","ThirdShin","ThirdPad"]
def region(n):
    n=skin_meta["names"].get(n,n)
    if n=="neck":return "neck"
    if keys.index(n)<keys.index("core frame"):return "head"
    if n.startswith(("stay","pelvis","hip beam","waist","belly","dock port","skirt","apron","front block")):return "hips"
    k,_,part=n.partition(" ")
    if k in ("L","R"):
        p="left" if k=="L" else "right"
        if re.match("shoulder|cap|petal|number|no |facet|pod|badge|fin|wing",part):return p+"Shoulder"
        if part in ("upper arm","conductor"):return p+"UpperArm"
        if part in ("elbow","elbow cap","forearm"):return p+"LowerArm"
        if part=="connector" or part.startswith("pin"):return p+"Hand"
    if k in mapleg:
        leg=mapleg[k]
        if part in ("hip","hip cap","hip ring","hip drive","thigh","G","P") or re.fullmatch("input[0-3]",part):return leg[0]
        if alice or re.search(r"shoe|axle|tyre|rim|heel|sole|toe|fork|omni|stator|hover|lift|landing|cap$|truck|mudguard|foot|wheel|caster|motor ring|cuff",part):return leg[2]
        return leg[1]
    return C
def mesh(n,vertices,faces,material,j):
    key="v2_"+material["name"]
    p=material["pbrMetallicRoughness"]
    if key not in mats:
        finish(key,p["baseColorFactor"][:3],p.get("metallicFactor",.08))
        mats[key].roughness=p.get("roughnessFactor",.5)
        mats[key].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=mats[key].roughness
    data=bpy.data.meshes.new(n)
    data.from_pydata((vertices*.001).tolist(),[],faces.tolist())
    data.update()
    ob=bpy.data.objects.new(n,data)
    scene.collection.objects.link(ob)
    insert(n,ob,key,j,j)

# A rotary shutter of six nested meridians. Each blade runs on its own bearing.
# With the shaft vertical, cores roll closed. 181 uses a horizontal wheel axle.
shell_data={}
leg_names=list(legs)
ports,frames=json.loads((base.parent/'Skins'/(ident+'-arm-ports.json')).read_text())
def blades():
    for j,angle in enumerate((-90,-30,30,90,150,210)):
        r=174.45-1.30*j
        for sign in (-1,1):
            p="L" if sign==1 else "R"
            for zone in (["belt"] if alice else ["mantle","guard"] if sign==-1 else ["mantle"]):
                n=p+zone+str(j)
                k=n+"Pivot"
                leg=None
                if zone=="guard":
                    # Split the lower latitude between the original support struts.
                    leg=leg_names[round(j*len(leg_names)/6)%len(leg_names)]
                    parent=mapleg[leg][1]
                else:parent=C
                up(k,parent,(0,0,Z),(0,0,Z+24))
                lo,hi=(.24,min(85.0,174*math.sqrt(1-(150.72/(r-.56))**2))) if alice else (143,173.98) if zone=="guard" else (.24,142.5 if sign<0 else 173.98)
                if j in (1,2) and zone!='guard':
                    for label,(verts,facets) in frames.items():
                        if not label.startswith(n+'_'):continue
                        mat=label.split('_')[-1]
                        obj=n if mat=='base' else n+' trim '+mat
                        shell(obj,dict(W=W,A=A,M=M,N=N,K=K,G=G,E=E,base=W)[mat],verts,facets,k)
                        parts[obj]['Storage']='Spherical sector'
                    shell_data[k]=(angle,sign,j,leg)
                    if alice:continue
                    lo=86.4
                    n=n+' pole'
                patch(n,k,sign*lo,sign*hi,angle-29.86,angle+29.86,r-.55,r,W if j!=4 else A,23 if zone=="mantle" else 13,16)
                patch(n+" seam",k,sign*lo,sign*hi,angle-29.78,angle-28.55,r+.01,r+.18,G if j in (1,4) else M,23 if zone=="mantle" else 13,1)
                for nn in (n,n+" seam"):
                    if not alice:
                        parts[nn].data.transform(rot('Y',-90))
                    # Blend adjacent normals inside each curved surface only.
                    for face in parts[nn].data.polygons:face.use_smooth=False
                shell_data[k]=(angle,sign,j,leg)
def blade_pose(k,f):
    angle,sign,j,leg=shell_data[k]
    delta=(angle-180+180)%360-180
    if leg:
        a,b=V(legs[leg]["ankle"]),V(legs[leg]["knee"])
        side=1 if a.x>=0 else -1
        # A lower petal swings onto the rear of a calf. The hinge first
        # clears the underside, then turns and advances with the leg.
        u=smooth(f,34,74)
        v=smooth(f,45,75)
        theta=math.radians(delta)*smooth(f,4,31)
        # Rotate each segment towards +Y and tip its -Z normal towards +Y.
        r=rot('X',51*v)@Matrix.Rotation(theta,4,'Z')
        angle0=math.radians(angle)
        center=V((-58*sin(angle0),-58*cos(angle0),-158))
        pos=a.lerp(b,.56)+V((0,(cfg["shin_w"]*.54),-Z))
        pos.x+=side*4
        return shift((pos-r.to_3x3()@center)*u)@r
    u=smooth(f,4,33)
    phase=min(f,206-f)
    if j==0:
        # Release the lowest leaves before the lip of the wrist plate advances.
        u=smooth(phase+min(6,(phase-1)*1.4,max(0,20-phase)),4,33)
    angle=delta*u
    # Retract with the back shell as the shoulders extend.
    v=smooth(f,31,61)
    if alice:
        lift=2.8*smooth(f,1,4)*(1-smooth(f,12,15)) if j==1 else 0
        return shift((0,-28*v-lift,0))@rot("X",angle)
    v=smooth(f,38,65) if sign>0 else smooth(f,31,55)
    a,y,z=(-53,55,81) if sign>0 else (9,22,-94)
    return shift((0,y*v,z*v))@rot('X',a*v)@rot('Z',angle)
blades()
# Match the v2 outline via the union skin. Eliminate buried faces before
# cutting the larger panels. Coordinates remain in deployed source space.
from mathutils.bvhtree import BVHTree
import os, subprocess
skin=base.parent/'Skins'/ident
skin_meta=json.loads(skin.with_suffix('.json').read_text())
stock=np.load(skin.with_suffix('.npz'))
raw=original
def indexed(tris):
    keep=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)>1e-5
    points,faces=np.unique(tris[keep].reshape(-1,3),return_inverse=True,axis=0)
    return points,faces.reshape(-1,3)
original={n:(*indexed(stock[n]),raw[ref][2]) for n,ref in skin_meta["names"].items()}
from source_parts import fit_brand
fit_brand(number,original)
assert alice and base.name=='ArmStudy'
original={k:v for k,v in original.items() if not re.match('^[LR] (shoulder axle|cap|number plate|no|upper arm|conductor|elbow|forearm|connector|pin)',k)}
def priority(n):
    if n in ports:return 87 if not ports[n][2] else 90
    if re.match(r"^[LR] (tyre|wheel cap|carry ring|wheel disc|hub|bit lamp)",n) and alice:return 100
    if re.search(r"no |motif|pin|eye|lamp|number|visor|breast|optic|badge",n):return 8
    return {"ivory":6,"white":6,"navy":2,"joint":0,"black":1}.get(original[n][2]["name"],4)
def machine():
    names=sorted(source_tracks,key=priority)
    trees=[];tri=[];hits=[];labels=[];offsets=[]
    for i,n in enumerate(names):
        t=source_tracks[n]; v,f,_=original[n]
        d=np.array(pathspec[t][-1]);pts=v+d
        tree=BVHTree.FromPolygons(pts.tolist(),f.tolist(),all_triangles=True)
        for b,start,old in trees:
            if t==old:continue
            hits.extend((a+start,k+len(tri)) for a,k in b.overlap(tree))
        trees.append((tree,len(tri),t))
        tri.extend(pts[f]);labels.extend([i]*len(f));offsets.append(d)
    # Run the same receiving cuts for the two guide shafts in their parked positions.
    for n,o in parts.items():
        t=bind[n]
        if not t.startswith("Carrier") and not n.startswith("Seat "):continue
        p=np.array([v.co[:] for v in o.data.vertices])*1000+np.array(pathspec[t][-1])
        f=np.array([face.vertices[:] for face in o.data.polygons])
        tree=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True)
        for b,start,old in trees:
            if old!=t:hits.extend((a+start,k+len(tri)) for a,k in b.overlap(tree))
        tri.extend(p[f]);labels.extend([-1]*len(f))
    np.savez(out/'stock.npz',names=names,labels=labels,offsets=offsets,triangles=tri,hits=hits)
    subprocess.run([os.environ.get('PANEL_PYTHON','python'),str(base.parent/'slot.py'),str(out)],check=True)
    plates=np.load(out/'panels.npz')
    for name in plates:
        v,f=indexed(plates[name])
        if not len(f):continue
        t=source_tracks[name]
        mesh("V2_"+name,v,f,original[name][2],t)
        if pathspec[t][0].endswith("_rim"):parts["V2_"+name]["Storage"]="Spherical sector"
    print("TRIM",len(names),len(plates),len(hits),flush=True)

# Preserve full connected accessory sets whenever possible. A separate guide
# is used only where the assembled subframe exceeds the radius allowance.
def group(n):
    if n in ports:return n
    parent=region(n)
    if alice and re.match(r"^[LR] (tyre|wheel cap|carry ring|wheel disc|hub|bit lamp)",n):return n[0]+"_rim"
    if n.startswith("stay"):return n.split(" ")[0]
    if n.startswith("dock port"):return n.removesuffix(" key")
    if re.fullmatch(r"F[0-3]",n):return "ALU"
    if parent=="head" and not n.startswith(("ear fin","open frame")):return "Head"
    if parent in ("leftHand","rightHand"):return parent
    if parent.endswith("Shoulder") and not "axle" in n:return parent
    if n.startswith(("motif","breast display","state lamp")) or n.startswith("no ") and n.endswith(" 2"):return "Panel"
    if parent==C and re.match(r"^(breast (base|edge|face)|number window|no 182|term|C[012])",n):return "Carry"
    if parent.endswith("Foot") or parent=="ThirdPad":
        if "tyre" in n or "rim" in n or "cap" in n:return re.sub(r" (tyre|rim|cap)$","",n)+" wheel"
    return n
def bins(items):
    buckets={}
    for n in items:buckets.setdefault((group(n),region(n)),[]).append(n)
    for (name,bone),names in buckets.items():
        points=np.vstack([original[n][0] for n in names])
        if np.linalg.norm(points-np.array(mid(points)),axis=1).max()>=166 and len(names)>1 and not name.endswith("_rim"):
            for n in names:yield n,bone,[n]
        else:yield name,bone,names
def fit(v,limit=166.6):
    x=v-np.array(mid(v))
    return float(np.linalg.norm(x,axis=1).max())
def solve(labels,orig):
    v=np.vstack([original[n][0] for n in labels])
    c=np.array(mid(v)); vv=v-c
    limit=min(174.0,max(144.0 if alice else 165.0,fit(v)+.03))
    # Linear displacement of a whole rigid group along its closing guide.
    q=c-[0,0,Z]
    q*=np.array([.52,.81,.24])
    if any(n.startswith("rail ") for n in labels):q[2]=np.sign(q[2])*40
    if "core frame" in labels:q[:]=0
    if alice:q[0]*=.65
    sq=np.dot(q,q)
    if sq>1e-8:
        h=vv@q
        rr=(vv*vv).sum(axis=1)
        edge=np.min((np.sqrt(np.maximum(h*h+sq*(limit**2-rr),0))-h)/sq)
        q*=min(1.,max(0.,edge))
    # Independently offset adjacent linear guides to avoid stacked coplanar contacts.
    phase=int.from_bytes(hashlib.sha256(labels[0].encode()).digest()[:3],'little')
    q+=.38*np.array([sin(phase),cos(phase),sin(phase*1.1)])
    return V(q)-V(c)
source_tracks={}
pathspec={}
for i,(title,parent,names) in enumerate(bins(original)):
    a=np.vstack([original[n][0] for n in names])
    c=mid(a)
    t="Guide%03d"%i
    neutral=bones[parent][-1]
    up(t,parent,c,c+V((0,0,16)),neutral)
    off=solve(names,c)
    if title in ports:off=V(ports[title][0])
    if title.endswith("_rim"):
        off=V((67.5 if title[0]=="R" else -67.5,-8,-150))
    for name in names:
        source_tracks[name]=t
    pathspec[t]=title,parent,c,off
for name,(delta,center,material) in ports.items():
    if not material:continue
    x,y,z,w,d,h=center
    guide=source_tracks[name]
    add=5 if name.startswith('no ') else 1.3 if ' pin' in name else 3
    pos=V((x,y+d/2+.35,z))-V(delta)
    rect('Seat '+name,dict(W=W,K=K,N=N)[material],pos,(w+add,.60,h+add),guide,0)
(out/'face-guides.json').write_text(json.dumps({n:dict(guide=source_tracks[n],closed_center_mm=v[1][:3],travel_mm=v[0]) for n,v in ports.items()},indent=2))
# Twin telescoping carriers between backplate and retracted mantles.
for index,(y1,y2,z) in enumerate([(58,138,0)] if alice else [(83,218,81),(76,186,-86)]):
    n='Carrier'+str(index)
    up(n,C,(0,y1,Z+z),(0,y2,Z+z))
    c=V((0,(y1+y2)/2,Z+z))
    pathspec[n]=n,C,c,V((0,-c.y,-Z-z+(129 if index==0 else -125.8 if number=='30' else -129)))
    for s in [-1,1]:
        link(n+str(s)+" rail",M,(s*26,y1,Z+z),(s*26,y2,Z+z),8,n,16)
        link(n+str(s)+" sleeve",N,(s*26,y1,Z+z),(s*26,(y1+y2)*.5,Z+z),12,n,16)
        link(n+str(s)+" collar",G,(s*26,y2-14,Z+z),(s*26,y2-9,Z+z),10,n,16)
machine()
def local(t,f):
    title,p,c,d=pathspec[t]
    final=V((0,0,-Z))
    if title.endswith("_rim"):
        return shift(d+travel(f,6,30,x=-d.x)+travel(f,33,74,y=8,z=150-Z))
    if title in ports:
        # Remain readable while the back leaves are moving. Translate on a
        # two-axis shuttle outside the deployed body, then seat axially.
        pin=' pin' in title or ' connector' in title
        target=final-d
        relief=(-34 if ' pin' in title else -48) if pin else -51
        return shift(d+travel(f,34,45,y=relief)+travel(f,39,65,x=target.x,z=target.z)
                      +travel(f,65,83 if pin else 79,y=target.y-relief))
    if p=="head" or p=="neck":
        return shift(d.lerp(final,smooth(f,31,57)))
    if 'Arm' in p or 'Hand' in p or 'Shoulder' in p:
        # Slide out along the shoulder axle, then lower the wrist cassette.
        a=38 if alice else 34
        return shift(d+travel(f,a,a+18,x=-d.x,y=-d.y)+travel(f,a+6,84,z=-d.z-Z))
    if "Leg" in p or "Foot" in p or p.startswith("Third") or title.startswith("output"):
        return shift(d+travel(f,34,77,z=-Z-d.z)+travel(f,46,80,x=-d.x,y=-d.y))
    return shift(d.lerp(final,smooth(f,50,76)))
# Apply the final shell positions once. Subsequent movement uses bones only.
end={}
for n,o in parts.items():
    t=bind[n]
    if t in shell_data:
        end[t]=shift((0,0,Z))@blade_pose(t,88)
        o.data.transform(end[t])
    else:end[t]=I
poses={}
for f in range(1,206):
    z=174.7+(Z-174.7)*smooth(f,26,72)
    motion={}
    for n in bones:
        if n in shell_data:motion[n]=blade_pose(n,f)@end[n].inverted()
        elif n in pathspec:motion[n]=local(n,f)
        else:motion[n]=shift((0,0,-Z))
    poses[f]={n:shift((0,0,z))@m for n,m in motion.items()}
exec(compile(Path(__file__).with_name('arm_module.py').read_bytes(),'arm_module.py','exec'))
limits={}
for n,o in parts.items():
    r=poses[1][bind[n]]
    limits[n]=max((r@v.co-mm(0,0,174.7)).length*1000 for v in o.data.vertices)
largest=sorted(limits.items(),key=lambda i:-i[1])[:8]
print("RADIUS",largest,flush=True)
assert largest[0][1]<175,largest
for f,n in [(1,"CORE"),(33,"OPEN"),(88,"STANDARD"),(205,"CORE")]:scene.timeline_markers.new(n,frame=f)
(out/"audit.json").write_text(json.dumps(dict(height_mm=H-floor,top_mm=H,diameter_mm=2*largest[0][1],parts=len(parts),bones=len(bones),
    source_sha256=digest,source_parts=len(raw),union_l=skin_meta["union_l"],source_tracks=source_tracks,supports=item["legs"]),indent=2)+"\n")
bpy.ops.object.select_all(action='DESELECT')
data=bpy.data.armatures.new(model)
arm=bpy.data.objects.new(model,data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for n,(parent,h,t,_,_) in bones.items():
    b=data.edit_bones.new(n)
    b.head,b.tail=h,t
    if parent:
        b.parent=data.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")
rest={b.name:b.matrix_local.copy() for b in data.bones}
# Mesh bind positions are computed from the same link as the pose, including pin offsets.
for n,o in parts.items():
    if ("belt" in n or "mantle" in n or "guard" in n or ("wheel cap" in n and alice)):
        for poly in o.data.polygons:poly.use_smooth=True
        o.data.set_sharp_from_angle(angle=math.radians(23))
    o.name=n.replace("/","_")
    name=bind[n]
    _,_,_,track,neutral=bones[name]
    o.data.transform(neutral)
    o.parent=arm
    o.vertex_groups.new(name=name).add(range(len(o.data.vertices)),1.0,"REPLACE")
    o.modifiers.new("Rigid","ARMATURE").object=arm
    o.select_set(True)
    o.data.update()
ext=data.vrm_addon_extension
ext.spec_version="1.0"
hum=ext.vrm1.humanoid
hum.pose="restPositionPose"
hum.human_bones.initial_automatic_bone_assignment=False
for key,bone in hum.human_bones.human_bone_name_to_human_bone().items():
    if key.value in bones:
        bone.node.bone_name=key.value
meta=ext.vrm1.meta
meta.vrm_name=f"{model} / rigid mechanism study"
meta.version="WIP-10-arm"
meta.authors.add().value="RadianN_kswg / 100BeautiesLab."
meta.copyright_information="100BeautiesLab. Primary Works/Creations © 2021-2026 RadianN_kswg"
meta.other_license_url="https://creativecommons.org/licenses/by-nc/4.0/"
meta.avatar_permission="onlyAuthor"
meta.allow_redistribution=False
meta.modification="allowModification"
bpy.context.view_layer.update()
assert bpy.ops.export_scene.vrm(filepath=str(out/f"{model}-WIP.vrm"),use_addon_preferences=False,
    export_only_selections=True,armature_object_name=arm.name,export_gltf_animations=False,
    ignore_warning=True)=={"FINISHED"}

# Store poses on bones only. The neutral T-pose is separate from both deployment endpoints.
previous={}
for f,snapshot in poses.items():
    world={}
    for n,(parent,_,_,track,neutral) in bones.items():
        world[n]=origin @ snapshot[track] @ neutral.inverted() @ origin.inverted() @ rest[n]
        local=rest[n].inverted()
        if parent:
            local=local @ rest[parent] @ world[parent].inverted()
        local=local @ world[n]
        pb=arm.pose.bones[n]
        q=local.to_quaternion()
        if n in previous:
            q.make_compatible(previous[n])
        previous[n]=q
        pb.rotation_quaternion=q
        pb.location=local.translation
        pb.keyframe_insert("location",frame=f,group=n)
        pb.keyframe_insert("rotation_quaternion",frame=f,group=n)
act=arm.animation_data.action
act.name="CoreDeploy"
for fc in act.layers[0].strips[0].channelbag(arm.animation_data.action_slot).fcurves:
    for k in fc.keyframe_points:
        k.interpolation="LINEAR"
scene.frame_set(88)
scene["Scope"]="Rigid motion study. Guide clearances provisional. VRM rest pose and mechanical action are separate."
arm.show_in_front=False
arm.hide_render=False
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.region_3d.view_location=Vector((0,0,ground))
            view.region_3d.view_distance=1.3
            view.region_3d.view_rotation=Vector((.55,-2.4,.44)).to_track_quat("Z","Y")
            view.region_3d.view_perspective="ORTHO"
            view.shading.color_type="MATERIAL"
            view.shading.light="STUDIO"
            view.shading.show_cavity=True
            view.shading.show_object_outline=False
bpy.ops.wm.save_as_mainfile(filepath=str(out/f"{model}-WIP.blend"))
assert bpy.ops.export_scene.gltf(filepath=str(out/f"{model}-motion.glb"),export_format="GLB",
    export_animations=True, export_animation_mode="SCENE", export_force_sampling=True,
    export_frame_range=True,export_optimize_animation_size=True)=={"FINISHED"}
(out/"bindings.json").write_text(json.dumps(dict(source_sha256=digest,bindings={parts[n].name:b for n,b in bind.items()},ground=ground),indent=2)+"\n")
