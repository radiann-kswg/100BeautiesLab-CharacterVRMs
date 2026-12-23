"""Build an armored study from one specific standard WIP's fully packed pose.
Usage in Blender with the VRM Add-on: --python build_armored.py -- 182 SERIES_ROOT
"""
import hashlib,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
number,base=sys.argv[sys.argv.index("--")+1:]
base=Path(base)
ident="7274IS"+number
model=ident+"-Armored"
dest=base/"Armored"
spec=json.loads((dest/"7274-armored-wip.json").read_text(encoding="utf-8-sig"))
item,=[r for r in spec["models"] if r["id"]==ident]
source=base/ident/(ident+"-WIP.blend")
digest=hashlib.sha256(source.read_bytes()).hexdigest()
out=dest/model
out.mkdir(exist_ok=True)
alice,looka=number=="181",number=="182"
tripod=item["legs"]==3
H=item["height_mm"]
# Visual gauge only. The two DB mass fields describe different units.
# Leave the core cradle, latch axes and stroke invariant.
main=item["main_kg"]
equipment=item["armament_kg"]
gauge=max(0,min(1,(equipment-225)/72))
hip_r=round(45+15*gauge+(main-17))
waist_w=round(156+31*gauge+5*(main-17))
shoe_margin=round(20*gauge)
thigh=round(37+29*gauge)
style={"hip_radius_mm":hip_r,"waist_halfwidth_mm":waist_w,
       "main_kg":main,"armament_kg":equipment,
       "shoe_margin_mm":0 if number in ("181","182","27","30") else shoe_margin,
       "thigh_radius_mm":thigh if number not in ("181","182","05","14","11") else None}
Z=H-(525 if looka else 515)
ground=Z/1000
def mm(x,y,z):
    return Vector((x,y,z))*.001

# Each source mesh is evaluated with its rigid weight. Preserve its own name,
# vertices, face order and material, including small parts inside the ball.
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
s=bpy.context.scene
s.frame_set(spec["core_frame"])
dg=bpy.context.evaluated_depsgraph_get()
offset=Vector((0,0,json.loads((source.parent/"bindings.json").read_text())["ground"]))
core={}
palette={}
for o in s.objects:
    if o.type!="MESH":continue
    ob=o.evaluated_get(dg)
    m=ob.to_mesh()
    index,={f.material_index for f in m.polygons}
    mat=m.materials[index]
    palette[mat.name]=(tuple(mat.diffuse_color)[:3],mat.metallic)
    core[o.name]=([ob.matrix_world@v.co-offset for v in m.vertices],[tuple(f.vertices) for f in m.polygons],mat.name)
    ob.to_mesh_clear()
radius=max(v.length*1000 for verts,_,_ in core.values() for v in verts)
assert 2*radius<spec["core_limit_mm"]+.01, radius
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
C="chest"
joint("hips",None,(0,0,Z-285),(0,0,Z-230))
joint("spine","hips",(0,0,Z-230),(0,0,Z-125))
joint(C,"spine",(0,0,Z-125),(0,0,Z+150))
joint("neck",C,(0,0,Z+200),(0,0,Z+270))
joint("head","neck",(0,0,Z+270),(0,0,H))
for k,(col,metal) in palette.items():finish(k,col,metal)
joint("CoreTray",C,(0,0,Z),(0,0,Z+82))
for name,(verts,faces,key) in core.items():
    m=bpy.data.meshes.new("Core")
    m.from_pydata([v+mm(0,0,Z) for v in verts],[],faces)
    m.update()
    obj=bpy.data.objects.new("Core",m)
    scene.collection.objects.link(obj)
    insert("Core_"+name,obj,key,"CoreTray","CoreTray")
W,M,N,K,G,E,A="Ceramic","Steel","Charcoal","Glass","Brass","Cyan","Accent"
# 181 standard PBR factors. Match the white family without tinting the housed core.
finish(W,(.91,.875,.793),0.08)
finish(A,(.58,.65,.68),.19)
finish(M,(0.194617838,0.296138257,0.346704066),0.36)
finish(N,(0.020288562,0.033104766,0.049706567),0.08)
finish(K,(0.008023193,0.014443844,0.020288562),0.08)
finish(G,(0.806952238,0.450785786,0.097587347),0.36)
finish(E,(0.064803265,0.617206573,0.651405632),0.08)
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
    sys.path.insert(0,str(Path(__file__).parent))
    from source_parts import hallmark
    v,f=hallmark(number)
    v=v*[2*scale,1.8,2*scale]+[x,y-3.8,z]
    shell(tag+' Penchant',W,v.tolist(),f.tolist(),t)
def hub(name,x,y,z,r,t,s):
    for i,(a,b,k,f) in enumerate([(-1,1,N,1),(.92,1.1,M,.83),(1.1,1.14,K,.57),(1.14,1.2,G,.37)]):
        link(name+str(i),k,(x+a*r*s,y,z),(x+b*r*s,y,z),r*f,t)
    if alice:return
    # A two-step keeper sits between the bearing race and the brass centre.
    def point(a,dy=0,dz=0):return (x+s*a*r,y+dy*r,z+dz*r)
    ring_axis(name+' keeper',A,point(1.1005),point(1.136),r*.80,r*.60,t)
    link(name+' recess',K,point(1.2),point(1.226),r*.244,t,12)
    link(name+' lock',M,point(1.226),point(1.235),r*.16,t,6)
    for i in range(4):
        a=pi*(.25+.5*i)
        dy,dz=.70*cos(a),.70*sin(a)
        link(name+' stop '+str(i),N,point(1.136,dy,dz),point(1.167,dy,dz),r*.069,t,6)
    # Alignment index remains fixed to the same bone as the host hub.
    rect(name+' index',E,point(1.152,0,.693),(.03*r,.09*r,.15*r),t,.35)
def gate(tag,x,y,z,r,t):
    for i in range(10):
        a,b=(i-5)*pi/10,(i-4)*pi/10
        link(tag+" arc"+str(i),W,(x+r*cos(a),y,z+r*sin(a)),(x+r*cos(b),y,z+r*sin(b)),3.6,t,8)
    rect(tag+" wall",W,(x,y,z),(7,7,r*2),t,1)
    for i in range(4):
        rect(tag+" line"+str(i),G,(x-r*.52,y,z+r*(i-1.5)/2),(r,8,6),t,1)
    face_ring(tag+" bubble",W,x+r*1.25,y+4,z,r*.25,r*.13,7,t)
# Empty cradle and bypass rails. Inner planes are 185 mm from centre.
rect("Rear firewall",W,(0,205,Z),(439,40,414))
for v in (-1,1):
    rect("Shelf "+str(v),M,(0,0,Z+v*201),(450,410,32))
    rect("Rail "+str(v),N,(0,-210,Z+v*201),(469,39,20))
    rect("Track "+str(v),G,(0,-231,Z+v*201),(444,4,6),C,1)
    rect("Rear rail "+str(v),M,(0,229,Z+v*162),(357,14,33))
link("Dorsal boss",M,(0,222,Z),(0,239,Z),140)
face_ring("Docking collar",N,0,256,Z,119,74,20,C)
face_ring("Seal",G,0,258,Z,98,80,3,C)
if looka:
    link("Plug",M,(0,238,Z),(0,274,Z),70)
elif alice:
    link("Socket",K,(0,237,Z),(0,242,Z),72)
else:
    link("Dorsal gland",A,(0,239,Z),(0,261,Z),69)
profile("Waist",N,[(Z-296,0,0,140,130),(Z-265,0,0,waist_w,128+3*(main-17)),(Z-218,0,0,175,138)],"spine",12,.46,4)
if number=="20":
    for side in (-1,1):
        u=149*side
        profile("Pelvis"+str(side),W,[(Z-385,u,0,68,96),(Z-312,u,0,110,148),(Z-276,u,0,87,121)],"hips",8,.53,4)
elif number=="30":
    profile("Central octagon",W,[(Z-383,0,0,121,106),(Z-330,0,0,153,174),(Z-281,0,0,160,153)],"hips",8,.93,4)
else:
    profile("Pelvis",A,[(Z-384,0,0,128,107),(Z-320,0,0,215,155),(Z-286,0,0,193,142)],"hips",12,.48,4)
    rect("Pelvis key",K,(0,-147,Z-314),(102,25,48),"hips")
# Distinct bearing brackets on the waist. 182 keeps its exposed carrier slots.
if not looka and number!="30":
    for handside in (-1,1):
        center=handside*(149 if number=="20" else waist_w-47)
        rect("Hip plate "+str(handside),A,(center,-151,Z-308),(72+round(35*gauge),27,66),"hips",9)
        for j in (-1,1):
            u=center+handside*j*21
            link("Fastener "+str((handside,j)),M,(u,-164,Z-309),(u,-171,Z-309),9,"hips",12)
link("Neck bearing",N,(0,0,Z+214),(0,0,Z+282),105,"neck")
link("Neck trim",M,(0,0,Z+225),(0,0,Z+243),116,"neck")
for s,p in [(-1,"right"),(1,"left")]:
    t="Bay_"+p[0].upper()
    joint(t,C,(s*102,-222,Z),(s*102,-222,Z+86))
    rect(p+" bulkhead",W,(s*205,0,Z),(40,390,396))
    for i in range(item["pins"]//2):
        z=Z+(i-(item["pins"]//2-1)/2)*305/(item["pins"]//2-1)
        rect(p+" terminal "+str(i),G,(s*223,162,z),(28,83,14),C,1)
    plate(p+" shutter",N,s*104,-228,Z,205,373,23,28,t)
    plate(p+" glacis",W,s*104,-250,Z,196,359,36,23,t)
    for j in (-1,1):
        rect(p+" shoe"+str(j),M,(s*33,-242,Z+j*189),(56,18,38),t,2)
    if alice:
        prism(p+" chevron",M,[(s*x,Z+z) for x,z in ((5,5),(112,47),(196,137),(165,174),(5,174))],-270,-259,t,4)
        prism(p+" yoke",N,[(s*x,Z+z) for x,z in ((5,36),(85,65),(165,169),(5,169))],-276,-269,t,3)
        prism(p+" bib",A,[(s*x,Z+z) for x,z in ((94,-165),(193,-100),(193,-27),(139,-72))],-270,-258,t,3)
        # Equal-length 4-bit input strips on opposite halves of the ALU.
        for bit in range(4):
            u=bit*27
            link(p+(" A" if s<0 else " B")+str(bit),G,(s*(27+u),-278,Z+132),(s*(27+u),-278,Z+65+u*.6),5,t,12)
            link(p+" input lamp"+str(bit),E,(s*(27+u),-272,Z+65+u*.6),(s*(27+u),-284,Z+65+u*.6),7,t,12)
    elif looka:
        plate(p+" vent",A,s*101,-278,Z-52,166,197,25,48,t)
        for i in range(7):
            rect(p+" grille"+str(i),[M,M,G,W,A,E,M][i],(s*(95+i*2),-305,Z+16-i*23),(110+i*3,12,10),t,1)
        rect(p+" console",K,(s*87,-265,Z+103),(161,12,79),t)
        if s==1:numberplate("Bay ID",90,-273,Z+104,t)
        else:
            for j in range(3):
                rect("C n+"+str(j+1),E,(-132+j*42,-273,Z+103),(28,6,34),t,2)
    elif number=="00":
        for j in (-1,1):
            plate(p+" petal"+str(j),A,s*105,-275,Z+j*83,160,150,42,29,t)
            for h in (-1,1):
                link(p+" pair"+str((j,h)),G,(s*102+h*49,-292,Z+j*84+47),(s*102,-292,Z+j*84-11),7,t,12)
            lens(p+str(j),s*102,-293,Z+j*84-18,26,t)
    elif number=="20":
        plate(p+" well",A,s*104,-270,Z,162,272,43,23,t)
        for j in range(4):
            link(p+" 4-way"+str(j),M,(s*(44+40*j),-286,Z+104),(s*(86+12*j),-286,Z-53),8,t,12)
        lens(p+" NAND",s*104,-285,Z-62,42,t)
    elif number=="30":
        for j in range(4):
            a=(j-1.5)*pi/4
            link(p+" spoke"+str(j),G,(s*38*cos(a),-268,Z+38*sin(a)),(s*157*cos(a),-268,Z+157*sin(a)),10,t)
        prism(p+" half gate",N,[(s*(5+70*cos(i*pi/16)),Z+70*sin(i*pi/16)) for i in range(-8,9)],-288,-273,t,3)
        rect(p+" bar",E,(s*20,-290,Z),(14,8,68),t,1)
    elif number in ("07","14"):
        plate(p+" black field",N,s*97,-268,Z-35,180,239,21,25,t)
        for i in range(6):
            z=Z+52-35*i
            if number=="07":
                link(p+" rib"+str(i),G,(s*8,-288,z),(s*(154 if s>0 else 171),-288,z),6,t)
            else:
                steps=[(9,-9*s),(54,-9*s),(54,8*s),(118,8*s),(118,-9*s),(148,-9*s)]
                for j,((u,h),(u2,h2)) in enumerate(zip(steps,steps[1:])):
                    link(p+" hysteresis"+str((i,j)),G,(s*u,-286,z+h),(s*u2,-286,z+h2),4,t,12)
                if s>0:face_ring(p+" NOT"+str(i),W,163,-298,z,13,8,8,t)
            if s>0 and number=="07":
                rect(p+" open"+str(i),E,(s*174,-289,z),(14,11,14),t,1)
            else:link(p+" contact"+str(i),M,(s*164,-276,z),(s*164,-296,z),9,t)
        if s>0:numberplate("Bay ID",93,-265,Z+123,t)
        else:
            rect("Display",N,(-88,-266,Z+123),(123,14,64),t,3)
            rect("Readout",E,(-88,-276,Z+123),(78,9,25),t,2)
    elif number=="11":
        for j in range(3):
            plate(p+" triple"+str(j),N,s*90,-269,Z+(j-1)*103,164,74,15,20,t)
            zz=Z+(j-1)*103
            if s<0:
                for k in range(3):lens(p+str(j)+str(k),-42-49*k,-280,zz,17,t)
            else:
                rect(p+" AND"+str(j),E,(98,-281,zz),(110,9,16),t,2)
    elif number=="27":
        face_ring(p+" dial",A,s*104,-264,Z-56,85,72,26,t)
        link(p+" gate plate",N,(s*104,-260,Z-56),(s*104,-290,Z-56),73,t,40)
        # Curved input side and pointed output, three input strokes and an inversion circle.
        u=s*104
        for j in (-1,0,1):
            link(p+" NOR in"+str(j),G,(u-58,-294,Z-56+20*j),(u-20,-294,Z-56+20*j),4,t,12)
        for j in (-1,1):
            for i in range(5):
                def curve(h):
                    return (u-37+69*h,-294,Z-56+j*39*(1-h*h))
                link(p+" NOR curve"+str((j,i)),W,curve(i/5),curve((i+1)/5),3.5,t,12)
            link(p+" NOR concave"+str(j),W,(u-37,-294,Z-56+39*j),(u-21,-294,Z-56),4,t,12)
        face_ring(p+" NOR out",W,u+44,-294,Z-56,13,7,8,t)
        prism(p+" half dial",N,[(s*(6+72*cos(i*pi/16)),Z+90+72*sin(i*pi/16)) for i in range(-8,9)],-287,-261,t,3)
        for j in (-1,1):
            rect(p+" status"+str(j),E,(s*27,-291,Z+90+j*14),(42,8,8),t,1)
        # Third NOR output straddles the bay split without bridging it.
        for i in range(6):
            a,b=i*pi/6,(i+1)*pi/6
            link(p+" out"+str(i),W,(s*(9+14*sin(a)),-297,Z+50+14*cos(a)),(s*(9+14*sin(b)),-297,Z+50+14*cos(b)),3,t,8)
    elif number=="112":
        xx=s*103
        plate(p+" JK",N,xx,-273,Z,155,286,30,29,t)
        for j in (-1,1):
            link(p+" Input"+str(j),G,(xx+j*43,-291,Z+105),(xx+j*43,-291,Z+44),10,t,16)
            lens(p+" Q"+str(j),xx+j*34,-289,Z-86,24,t)
            if j>0:
                face_ring(p+" complement",W,xx+j*34,-305,Z-86,31,26,8,t)
        for i,(a,b) in enumerate(zip([(-54,26),(0,26),(0,-25)],[(0,26),(0,-25),(54,-25)])):
            link(p+" fall"+str(i),W,(xx+a[0],-292,Z+a[1]),(xx+b[0],-292,Z+b[1]),7,t,12)
    elif number=="273":
        for j in range(4):
            plate(p+" register"+str(j),N,s*104,-275,Z+(j-1.5)*66,147,54,10,34,t)
            rect(p+" bit"+str(j),E if j%2==0 else G,(s*117,-294,Z+(j-1.5)*66),(81,7,23),t,1)
        rect(p+" clear",M,(s*86,-271,Z-146),(155,25,19),t,2)
        for j,(a,b) in enumerate(zip([(35,141),(102,141),(102,161)],[(102,141),(102,161),(167,161)])):
            link(p+" rise"+str(j),G,(s*a[0],-275,Z+a[1]),(s*b[0],-275,Z+b[1]),5,t,12)
    else:
        for j in range(3):
            x=s*(48+54*j)
            plate(p+" channel"+str(j),A,x,-270,Z,34,279,8,27,t)
            link(p+" collector"+str(j),G,(x,-286,Z+109),(x,-286,Z-47),9 if number=="06" else 5,t,12)
            face_ring(p+" inversion"+str(j),N,x,-288,Z-66,19,12,9,t)
            rect(p+" return"+str(j),M,(x,-286,Z-118),(17,11,33),t,2)
            lens(p+" led"+str(j),x,-283,Z+103,15,t)

T="head"
if looka:
    plate("Head tower",N,0,8,H-126,293,224,34,275,T)
    for s in (-1,1):
        x=s*108
        plate("Twin hood"+str(s),W,x,12,H-80,179,160,35,329,T)
        for i in range(3):
            rect("Twin slot"+str(s)+str(i),N,(x,-81+46*i,H-2),(146,11,4),T,1)
            rect("Cheek slit"+str(s)+str(i),N,(s*(110+i*20),-193,H-214),(7,10,52),T,1)
        rect("Cheek"+str(s),W,(s*123,-95,H-210),(112,193,95),T,12)
        rect("Brow"+str(s),M,(s*55,-152,H-140),(78,58,101),T,7)
    numberplate("Crown",102,-157,H-74,T)
    rect("Snout",W,(0,-212,H-222),(152,165,109),T,13)
    lens("Cyclops",-13,-297,H-220,22,T)
    rect("Reticle",K,(25,-296,H-220),(56,8,6),T,0)
else:
    width={"06":216,"07":188,"14":149,"05":118,"273":208,"11":183,"181":155}.get(number,165)
    top=H-(65 if number=="05" else 0)
    shape=1 if number in ("14","30") else .34
    depth=145 if alice else 126
    if number in ("00","05","06","07","20","27","112","273"):
        # Sloped visor shell from the standard concept, with a flat ID mounting land.
        profile("Helmet",W,[(H-227,0,-8,width*.84,depth*.80),(top-128,0,-15,width,depth),
                (top-70,0,0,width*.97,depth),(top-24,0,18,width*.93,depth*.84),
                (top,0,47,width*.77,depth*.54)],T,16,.38,4)
        rect("ID rim",W,(0,-120,top-51),(105,31,58),T,7)
    else:
        profile("Helmet",W,[(H-239,0,-8,width*.72,depth*.84),(H-182,0,-8,width,depth),
             (top-37,0,-8,width,depth),(top,0,-8,width*.857,depth*.86)],T,8 if number=="30" else 16,shape,5)
    for s in (-1,1):
        rect("Ear"+str(s),A,(s*width,0,top-104),(33,176,132),T,12)
        for i in range(2):
            rect("Ear line"+str(s)+str(i),K,(s*(width+17),-10,top-94-i*22),(4,104,8),T,1)
    if number=="30":
        plate("Octagon",A,0,-109,H-114,326,228,62,73,T)
        plate("Faceplate",W,0,-147,H-114,307,208,59,14,T)
        plate("Eye socket",N,0,-158,H-152,211,57,15,9,T)
        lens("Optics",0,-166,H-152,23,T)
    elif number=="14":
        r=90 if number!="00" else 74
        link("Ocular body",N,(0,-90,H-114),(0,-155,H-114),r+7,T,32)
        face_ring("Orbital rim",A,0,-155,H-114,r,r-12,11,T)
        lens("Optics",0,-161,H-114,r-23,T)
    elif number=="11":
        for s in (-1,1):
            prism("V eye"+str(s),K,[(s*x,H-z) for x,z in ((1,44),(151,132),(151,164),(1,90))],-152,-129,T,3)
            link("Stripe"+str(s),E,(0,-154,H-73),(s*112,-154,H-137),6,T)
    else:
        y=-depth-12
        z=top-(108 if number=="05" else 135 if number in ("00","06","07","20","27","112","273") else 112)
        plate("Visor",K,0,y,z,1.86*width,39 if alice else 66,8,22,T)
        if alice:
            rect("Jaw seam",N,(0,-148,H-180),(6,25,102),T,1)
            rect("Visor rail",M,(0,-157,H-70),(282,8,11),T,1)
        if number=="05":
            for s in (-1,1): rect("Arch"+str(s),N,(s*135,0,H-115),(28,55,207),T)
            rect("Top bar",A,(0,0,H-17),(296,55,34),T)
        count={"06":6,"112":2,"27":3,"273":4}.get(number,1)
        for j in range(count):
            x=(j-(count-1)/2)*width*1.52/count
            link("Eye"+str(j),G if number=="112" and j==0 else E,(x,y-11,z),(x,y-15,z),11 if alice else 16,T)

if number in ("00","05","06","07","20","27","112","273"):
    numberplate("Cranial ID",0,-137,H-(109 if number=="05" else 51),T,.7)
if number in ("11","30"):
    prism("Keel",A,[(-130,H-12),(130,H-12),(91,H-68),(0,H-97),(-91,H-68)],-153,-100,T,3)
    numberplate("Cranial ID",0,-155,H-44,T,.74)

exec(compile(Path(__file__).with_name("drives.py").read_bytes(),"drives.py","exec"))

ring_axis("Core basket",M,(0,0,Z-183),(0,0,Z-175),92,48,"CoreTray")
ring_axis("Index light",E,(0,0,Z-177),(0,0,Z-175),88,86,"CoreTray")
for i in (-1,1):
    joint("Guide"+str(i),C,(i*53,0,Z-180),(i*53,71,Z-180))
    rect("Tray slide"+str(i),N,(i*103,0,Z-180),(12,337,7),"Guide"+str(i),1)
    rect("Tray runner"+str(i),M,(i*91,64,Z-180),(10,186,8),"CoreTray",1)
if alice:
    # Underside thrust socket at z=601, and the dorsal lock centred at z=985.
    ring_axis("Thrust socket",N,(0,0,Z-421),(0,0,Z-385),61,35,"hips")
    ring_axis("Thrust guide",G,(0,0,Z-423),(0,0,Z-417),60,35,"hips")
    for j in range(6):
        a=pi*j/3
        link("Control"+str(j),E,(49*cos(a),49*sin(a),Z-424),(49*cos(a),49*sin(a),Z-420),5,"hips",12)
if looka:
    # The stowed slider and peg travel with the same housing in the docking clip.
    rect("Slide bracket",A,(0,168,Z-308),(145,44,108),"hips",8)
    rect("Slide heel",N,(0,217,Z-337),(96,54,62),"hips",7)
    rect("Waist tongue",M,(0,161,Z-393),(73,199,42),"hips",6)
    rect("Waist slide",N,(0,121,Z-421),(82,258,13),"hips",3)
    link("Waist pin",G,(0,189,Z-377),(0,189,Z-324),31,"hips",24)
    ring_axis("Waist stop",N,(0,189,Z-380),(0,189,Z-367),59,31,"hips")
for s,p in [(-1,"right"),(1,"left")]:
    x=s*(224 if looka else 355 if alice else 327)
    y=-135 if looka else 0
    pivot=Z-308 if looka else Z+88
    a,b,d=(302,pivot-131,133) if looka else (232,431,550)
    # Rotate the neutral arm from the exact deployed geometry around its root.
    center=mm(x,y,pivot)
    neutral=Matrix.Translation(center) @ Matrix.Rotation(-s*pi/2,4,'Y') @ Matrix.Translation(-center)
    joint(p+"Shoulder",C,(s*173,y,pivot),(x,y,pivot))
    prev=p+"Shoulder"
    for key,lo,hi in [("UpperArm",0,a),("LowerArm",a,b),("Hand",b,b+112)]:
        joint(p+key,prev,(x+s*lo,y,pivot),(x+s*hi,y,pivot),neutral)
        prev=p+key
    if looka:
        for h in range(3):
            rect(p+" carry"+str(h),E,(s*314,-171,Z+41+26*h),(50,10,10),C,2)
        rect(p+" leg axle",N,(s*138,0,pivot),(257,363,77),"hips",13)
        rect(p+" mantle",W,(s*293,7,Z+80),(160,345,187),C,27)
        # Mirrored service locks on the outer cheeks. Four feeds and one output per side.
        for radius,inside,x0,x1,mat,label in [(54,40,373,376,M,' rim'),(40,29,373,375,N,' groove'),(29,25,373,377,G,' key')]:
            ring_axis(p+' port'+label,mat,(s*x0,-57,Z+80),(s*x1,-57,Z+80),radius,inside,C)
        link(p+' socket',K,(s*373,-57,Z+80),(s*375,-57,Z+80),24,C,24)
        link(p+' bolt',M,(s*375,-57,Z+80),(s*377,-57,Z+80),16,C,6)
        link(p+' centre',E,(s*377,-57,Z+80),(s*378,-57,Z+80),7,C,16)
        for j in range(4):
            dy,dz=47*cos((j+.5)*pi/2),47*sin((j+.5)*pi/2)
            link(p+' latch'+str(j),K,(s*376,-57+dy,Z+80+dz),(s*377,-57+dy,Z+80+dz),4,C,6)
            rect(p+' feed'+str(j),M,(s*374,22+24*j,Z+80),(2,12,72),C,.8)
            rect(p+' contact'+str(j),G if j==3 else E,(s*376,22+24*j,Z+80),(2,7,42),C,.7)
        rect(p+" carrier",M,(s*288,0,Z-35),(124,236,119),C,12)
        for i in range(3):
            rect(p+" vent"+str(i),N,(s*(252+i*29),-166,Z+66),(11,12,83),C,2)
    else:
        upper,lower,hand=[p+k for k in ("UpperArm","LowerArm","Hand")]
        t=p+"Shoulder"
        sx=s*(389 if number=="07" else 353)
        hub(p+" axle",s*284,0,pivot,85,t,s)
        w={"07":178,"05":78,"00":121,"20":131,"273":146}.get(number,127)
        if number=="00":
            for i in (-1,1):
                profile(p+" shoulder petal"+str(i),W,[(pivot-34,sx,i*74,82,59),(pivot+79,sx+s*38,i*94,103,82),
                     (pivot+168,sx+s*95,i*118,41,41)],t,12,.72,6)
        elif number in ("11","30","112"):
            prism(p+" bevel",W,[(s*u,pivot+v) for u,v in ((242,-35),(252,79),(341,178),(458,104),(486,14),(377,-98))],-141,133,t,12)
            prism(p+" bevel inset",A,[(s*u,pivot+v) for u,v in ((259,-21),(345,144),(301,-48))],-148,-137,t,3)
        elif number=="06":
            for i in range(4):
                rect(p+" cooler"+str(i),W if i%2==0 else A,(sx+s*17*i,0,pivot+50*i-37),(242,305,37),t,8)
        else:
            profile(p+" pauldron",W,[
                (pivot-57,sx,0,w,160),(pivot+39,sx,0,w+10,161),
                (pivot+123,sx-10*s,0,w-10,120),(pivot+157,sx-24*s,0,w-45,88)],t,12,.56,9)
        if number=="112":
            prism(p+" fin",W,[(s*i,Z+j) for i,j in ((171,40),(310,430),(342,464),(317,103))],186,236,t,4)
        if s==1:numberplate("ID",sx,-168,pivot+21,t,.87)
        if number=="14":rect(p+" highlight",G,(sx,-162,pivot-17),(126,10,8),t,2)
        if alice:
            forearm181(x,s,p,pivot,upper,lower,hand)
        else:
            link(p+" drive",N,(x,0,pivot-10),(x,0,pivot-235),69,upper)
            hub(p+" elbow",x,0,pivot-219,67,lower,s)
            w=130 if number=="20" else 86 if number!="05" else 61
            profile(p+" gauntlet",W,[(pivot-427,x,-19,61,73),
                (pivot-353,x,-18,w,117),(pivot-248,x,0,w,107),(pivot-205,x,0,w*.72,77)],lower,12,.60,5)
            face_ring(p+" sleeve",N,x,-121,pivot-303,w*.63,w*.38,16,lower)
            link(p+" drum",M,(x,-108,pivot-303),(x,-135,pivot-303),w*.48,lower)
            if number=="112":link(p+" lever",G,(x,-145,pivot-306),(x+78*s,-145,pivot-186),12,lower)
            if number=="20":
                plate(p+" shield",W,s*375,-137,pivot-353,264,422,63,82,lower)
                plate(p+" shield insert",N,s*375,-180,pivot-353,228,381,56,17,lower)
                gate(p+" shield gate",s*375-10,-193,pivot-324,76,lower)
                for i in range(7):
                    rect(p+" gold"+str(i),G,(s*375+20*(i-3),-192,pivot-502),(10,12,53),lower,1)
            if number=="273":
                plate(p+" strip",N,s*353,-149,pivot-386,132,431,18,69,lower)
                for i in range(10):
                    rect(p+" strip pin"+str(i),G,(s*353+(i%2-.5)*45,-187,pivot-534+i//2*74),(15,14,45),lower,2)
            rect(p+" fist",N,(x,-32,pivot-454),(116,142,100),hand,15)
            for i in (-1,1):
                rect(p+" claw"+str(i),M,(x+i*34,-60,pivot-504),(41,97,59),hand,7)
    # Armored walking gear. The forward pair on 182 uses the arm joints.
    paired=number in ("00","112","273")
    lx=s*(204 if number=="20" else 113 if number=="30" else 206 if paired else 224 if looka else 204 if tripod else 157 if alice else 151)
    ly=124 if paired else 135 if looka else 60 if tripod else 0
    top=Z-308
    ankle=238 if alice else 127 if number=="30" else 130
    knee=405 if alice else ankle+(top-ankle)*.48
    for part,parent,u,v in [("UpperLeg","hips",top,knee),("LowerLeg",p+"UpperLeg",knee,ankle),("Foot",p+"LowerLeg",ankle,45)]:
        joint(p+part,parent,(lx,ly,u),(lx,ly-(98 if part=="Foot" else 0),v))
    for front in ([False,True] if looka or paired else [False]):
        upper,lower,end=[p+k for k in (("UpperArm","LowerArm","Hand") if front else ("UpperLeg","LowerLeg","Foot"))]
        k=p+("Fore" if front else "Aft")
        y=-ly if front else ly
        r=-1 if front else 1
        yy=y+(r*142 if paired else r*145 if looka else -50)
        knee_z=top-a if front and looka else knee
        if paired:
            link(k+" yoke",N,(s*100,r*64,top+38),(lx,y,top),48,"hips")
            if front:
                upper,lower,end=[k+q for q in ("Upper","Lower","Pad")]
                joint(upper,"hips",(lx,y,top),(lx,yy,knee))
                joint(lower,upper,(lx,yy,knee),(lx,yy,ankle))
                joint(end,lower,(lx,yy,ankle),(lx,yy-98,45))
        hub(k+" hip",lx,y,top,hip_r,upper,s)
        if looka:
            hub(k+" knee",lx,yy,knee_z,65,lower,s)
            carry_leg(k,s,lx,y,yy,top,knee_z,upper,lower,end)
        elif alice:
            link(k+" thigh",N,(lx,y,top),(lx,yy,knee_z),59,upper)
            axis=Vector((0,y-yy,top-knee_z)).normalized()
            anchor=Vector((lx,yy,knee_z))
            link(k+" knee seat",M,anchor+axis*90,anchor+axis*150,69,upper,32)
            hub(k+" knee",lx,yy,knee_z,75,lower,s)
            crawler_leg(k,s,lx,yy,knee_z,lower,end)
        else:
            logic_leg(k,s,lx,y,yy,top,knee_z,upper,lower,end)
    if number in ("27","273"):
        for i in range(3):
            x=s*(58+98*i)
            profile(p+" skirt"+str(i),W if i!=1 else A,[
              (Z-493+i*17,x+s*i*34,-195+40*i,61,70),
              (Z-437,x+s*i*24,-180+40*i,72,81),
              (Z-280,x*.77,-133+40*i,43,51)],"hips",12,.65,5)
if tripod:
    joint("Third","hips",(0,-78,Z-315),(0,-78 if number=="27" else -175,131))
    logic_leg("Middle",0,0,-78,-211,Z-315,knee,"Third","Third","Third")

# Preserve the full physical height above the local floor reference. Shift
# the rest rig, entire shell and inner core as one. No offsets on individual feet.
if number=="27":
    rise=mm(0,0,60)
    for o in parts.values():
        o.data.transform(Matrix.Translation(rise))
    for key,(parent,a,b,name,neutral) in list(bones.items()):
        bones[key]=(parent,a+rise,b+rise,name,Matrix.Translation(rise)@neutral@Matrix.Translation(-rise))
    Z+=60
    ground=Z/1000
clearance=min(min((v.co-mm(0,0,Z)).length*1000 for v in o.data.vertices) for n,o in parts.items() if not n.startswith("Core_"))
assert clearance>radius
poses={}
for f in range(1,206):
    u=min(1,max(0,(min(f,206-f)-4)/36))
    v=min(1,max(0,(min(f,206-f)-42)/45))
    stroke=490*v*v*(3-2*v)
    travel=198*u*u*(3-2*u)
    poses[f]={n:origin for n in bones}
    poses[f]["CoreTray"]=Matrix.Translation(mm(0,-stroke,0))
    for sign in (-1,1):poses[f]["Guide"+str(sign)]=Matrix.Translation(mm(0,-stroke/2,0))
    for t,d in [("Bay_R",-1),("Bay_L",1)]:
        poses[f][t]=Matrix.Translation(mm(d*travel,0,0))
for f,n in [(1,"CLOSED"),(88,"INSPECT"),(205,"CLOSED")]:scene.timeline_markers.new(n,frame=f)
(out/"audit.json").write_text(json.dumps(dict(spec=item,proportions=style,source_sha256=digest,
    core_radius_mm=radius,core_objects=len(core),center_mm=[0,0,Z],stroke_mm=198,extraction_mm=490,
    core_frame=1),indent=2,ensure_ascii=False)+"\n",encoding="utf8")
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
meta.version="WIP-10"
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
act.name="CoreBay"
for fc in act.layers[0].strips[0].channelbag(arm.animation_data.action_slot).fcurves:
    for k in fc.keyframe_points:
        k.interpolation="LINEAR"
scene.frame_set(1)
scene["Scope"]="Rigid motion study. Guide clearances provisional. VRM rest pose and mechanical action are separate."
arm.show_in_front=False
arm.hide_render=False
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.region_3d.view_location=Vector((0,0,ground))
            view.region_3d.view_distance=2.98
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
