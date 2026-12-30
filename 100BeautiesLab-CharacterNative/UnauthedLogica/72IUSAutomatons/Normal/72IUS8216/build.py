"""72IUS8216. Adapted from approved rough.py; millimetres, -Y front."""
import bpy,bmesh,sys,math,json
from math import sin,cos,pi,radians as rad,sqrt
from mathutils import Vector as V,Matrix as M
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from studio import setup
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.001; sc.unit_settings.length_unit='MILLIMETERS'
sc.frame_start=1; sc.frame_end=205; sc.render.fps=24
bpy.context.preferences.filepaths.save_version=0
T=lambda *p:M.Translation(V(p))
R=lambda a,u:M.Rotation(rad(a),4,u)
Z=V((0,0,1)); X=V((1,0,0)); ID=M.Identity(4)
def polar(a,r=1,z=0): return V((r*cos(rad(a)),r*sin(rad(a)),z))
def sphere(a,t,r): return polar(a,r*sin(rad(t)),r*cos(rad(t)))
def ease(f,l,h):
    x=max(0,min(1,(f-l)/(h-l)))
    return x*x*(3-2*x)
def mat(name,c,metal=0,rough=.26,glow=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.diffuse_color=(*c,1)
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    for key,v in [('Base Color',(*c,1)),('Roughness',rough),('Metallic',metal),('Coat Weight',.24 if metal<.5 else .08),('Coat Roughness',.18),('Emission Color',(*c,1)),('Emission Strength',glow)]: p[key].default_value=v
    return m
A=mat('Porcelain',(.81,.84,.88),.085,.245)
U=mat('Indigo enamel',(.014,.042,.146),.25,.25)
S=mat('Silver',(.62,.69,.78),.84,.245)
L=mat('Polished edge',(.83,.88,.94),.78,.17)
B=mat('Tempered steel',(.077,.115,.18),.76,.29)
N=mat('Midnight glass',(.006,.012,.031),.28,.175)
C=mat('Input',(.19,.52,.88),.19,.205,.22)
E=mat('Through',(.79,.933,1),.06,.18,2.1)
G=mat('Selection',(.67,.007,.018),.22,.21,.24)
F=bpy.data.fonts.load(str(D.parents[2]/'DesignSystem/fonts/PenchantManufacture-zero-numeral.otf'))
parts={}; data={}; motion={}
def group(n,move=lambda f:ID):
    global name,collection
    name=n; collection=bpy.data.collections.new(n); sc.collection.children.link(collection)
    ob=bpy.data.objects.new(n,None); collection.objects.link(ob); ob.rotation_mode='QUATERNION'; ob.empty_display_size=4
    parts[n]=ob; data[n]=[]; motion[n]=move
def mesh(label,vs,fs,m,b=0,smooth=False,xf=ID):
    me=bpy.data.meshes.new(label); me.from_pydata([xf@V(p) for p in vs],[],fs); me.update()
    bm=bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00015)
    bmesh.ops.delete(bm,geom=[e for e in bm.edges if e.is_wire],context='EDGES')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    if b:
        edges=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>.73]
        if edges: bmesh.ops.bevel(bm,geom=edges,offset=b,segments=2,profile=.5,affect='EDGES',clamp_overlap=True)
    bm.normal_update()
    for f in bm.faces: f.smooth=bool(smooth or (b and f.calc_area()<b*b*8))
    for e in bm.edges: e.smooth=e.is_manifold and e.calc_face_angle(0)<.69
    bm.to_mesh(me); bm.free(); me.update()
    o=bpy.data.objects.new(name+' • '+label,me); collection.objects.link(o); o.parent=parts[name]; me.materials.append(m)
    data[name].append(o); return o
def grid(rows,loop=False,close=False,caps=False):
    n=len(rows[0]); h=len(rows); faces=[]
    for j in range(h if close else h-1):
        for i in range(n if loop else n-1):
            a=j*n; b=((j+1)%h)*n; k=(i+1)%n
            faces.append((a+i,a+k,b+k,b+i))
    if caps: faces.extend([tuple(range(n)),tuple(range((h-1)*n,h*n))])
    return sum(rows,[]),faces
def lat(label,profile,m,p=(0,0,0),n=24,be=0,axis=Z,ring=False,xy=(1,1),phase=0):
    rows=[[(r*xy[0]*cos(2*pi*i/n+rad(phase)),r*xy[1]*sin(2*pi*i/n+rad(phase)),z) for i in range(n)] for r,z in profile]
    return mesh(label,*grid(rows,True,ring,not ring),m,be,n>10,T(*p)@Z.rotation_difference(V(axis)).to_matrix().to_4x4())
def rod(label,p,q,r,m,ri=0,be=.32,n=16):
    v=V(q)-V(p); h=v.length
    return lat(label,[(r,0),(r,h)]+([(ri,h),(ri,0)] if ri else []),m,p,n,be,v.normalized(),bool(ri))
def ball(label,p,r,m):
    return lat(label,[(max(.02,r*sin(pi*i/12)),-r*cos(pi*i/12)) for i in range(13)],m,p)
def box(label,p,size,m,b=1,a=0):
    x,y,z=(k/2 for k in size)
    rows=[[(i*x,j*y,h) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))] for h in (-z,z)]
    return mesh(label,*grid(rows,True,False,True),m,b,False,T(*p)@R(a,'Z'))
def plate(label,rows,m,th,b=.32):
    periodic=(rows[0][0]-rows[0][-1]).length<.001 and (rows[-1][0]-rows[-1][-1]).length<.001
    if periodic: rows=[row[:-1] for row in rows]
    vs,fs=grid(rows,periodic); n=len(vs); edges=set()
    for face in fs:
        for i,j in zip(face,face[1:]+face[:1]):
            if (j,i) in edges: edges.remove((j,i))
            else: edges.add((i,j))
    fs=fs+[tuple(i+n for i in face[::-1]) for face in fs]+[(i,j,j+n,i+n) for i,j in edges]
    return mesh(label,vs+[v-v.normalized()*th for v in vs],fs,m,b,True)
def arch(label,a,hw,lo,sho,tip,r,m,th,lower=False):
    rows=[]
    for k in range(21):
        t=lo+(sho-lo)*k/10 if k<=10 else sho+(tip-sho)*(k-10)/10
        w=hw*(1 if k<=10 else 2*sqrt(1-.75*((k-10)/10)**2)-1)
        rows.append([sphere(a+w*i/7,180-t if lower else t,r) for i in range(-7,8)])
    return plate(label,rows,m,th,min(.38,th*.28))
def band(label,a,w,t1,t2,r,m,th,n=16,h=2):
    return plate(label,[[sphere(a+w*i/n,t1+(t2-t1)*j/h,r) for i in range(-n,n+1)] for j in range(h+1)],m,th,min(.34,th*.26))
def pocket(obj,tool):
    bpy.context.view_layer.update()
    mod=obj.modifiers.new('Recess','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=tool
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    data[name].remove(tool)
    bpy.data.objects.remove(tool,do_unlink=True)
    # Keep the curved enamel smooth and the walls of the recess sharp.
    obj.data.set_sharp_from_angle(angle=rad(40))
def number(size,xf,m,base,text='8216'):
    c=bpy.data.curves.new('8216','FONT'); c.body=text; c.font=F; c.size=size; c.align_x=c.align_y='CENTER'; c.extrude=.63
    o=bpy.data.objects.new('type',c); collection.objects.link(o); bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>6],cuts=3)
    bm.verts.index_update()
    fs=[[a.index for a in f.verts] for f in bm.faces]
    def stamp(label,r,t):
        v=[(x,y-size*.1,sqrt((r+t*z)**2-x*x-(y-size*.1)**2)) for x,y,z in [a.co[:] for a in bm.verts]]
        return mesh(label,v,fs,m,0,True,xf)
    pocket(base,stamp('Punch',174,3.8))
    stamp('8216',171.28,1)
    bm.free(); bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(me); bpy.data.curves.remove(c)

# Cabin and the lower cap share a fixed spine. Open bore for the helmet.
group('Drum')
for j in (-1,1):
    box('Cabin', (j*69,0,21),(12,110,102),A,2.8)
    box('Wall',(0,j*52,21),(132,6,102),A,1.5)
    for z,h,m in ((66,7,S),(-24,9,U)):
        box('Band',(j*71,0,z),(12,114,h),m,1.4)
        box('Band',(0,j*54,z),(132,6,h),m,1.4)
    for y in (-34,0,34):
        for w,r,h,m in [(13,77,69,S),(10,78,63,B),(8,79,59,N)]:
            line=[(-w,-12),(w,-12)]+[(w*(2*cos(rad(i*6))-1),h-12-w*1.732+2*w*sin(rad(i*6))) for i in range(11)]
            line+=[(-x,z) for x,z in line[-2:1:-1]]
            mesh('Tracery',*grid([[(j*x,y+t,z) for t,z in line] for x in (r-3,r)],True,False,True),m,.56)
floor=box('Floor',(0,0,-27),(140,105,6),B,1.5)
pocket(floor,rod('Bore',(0,0,-36),(0,0,-21),10.05,B,be=0,n=32))
lat('Head socket',[(49.8,70),(61,70),(61,76),(50,80)],B,ring=True,n=64,be=.6)
lat('Direction',[(50,76),(62,76),(62,85),(54,87),(50,87)],G,ring=True,n=64,be=.68)
lat('Piping',[(61,75),(63,76),(63,78),(61,78)],L,ring=True,n=64,be=.35)
band('Belly',0,180,150.6,180,174.7,U,4,36,10)
lat('Foot ring',[(62,-162),(67,-161),(67,-157),(64,-157)],S,ring=True,n=64,be=.45)
lat('Chassis',[(17,-163),(53,-162),(53,-157),(30,-142),(19,-128),(16,-44),(26,-38),(26,-29),(12,-29),(12,-163)],B,n=40,ring=True,be=.8)
for z in [-130,-47]: rod('Collar',(0,0,z),(0,0,z+7),20,S,13)
# A telescoping arm between two moving pin centres. All tubes are rigid.
def strut(key,start,end,n,length,r,step=1.12,offset=0):
    for i in range(n):
        def move(f,i=i):
            p=start(f); delta=end(f)-p; axis=delta.normalized()
            pos=p+axis*(offset+(delta.length-length-2*offset)*i/(n-1))
            return T(*pos)@Z.rotation_difference(axis).to_matrix().to_4x4()
        group(key+str(i),move)
        ro=r-step*i
        rod('Tube',(0,0,0),(0,0,length),ro,[S,U,B,L,U,S,B][i],ro-step*.62 if i<n-1 else 0,.21,16)
# Four nested posts carry the canopy. Their lower barrels are built into the cabin.
def roof(f): return 171.25*ease(f,1,64)
for j in (-1,1):
    for k in (-1,1):
        x,y=55*j,48*k
        name='Drum'; collection=bpy.data.collections[name]
        rod('Post foot',(x,y,66),(x,y,77),8.2,S)
        for i in range(4):
            group('Post%d.%d.%d'%(j,k,i),lambda f,i=i:T(0,0,roof(f)*i/3))
            r=6.5-1.24*i
            rod('Guide',(x,y,76+i*2),(x,y,141+i*2),r,[U,S,U,S][i],r-.77 if i<3 else 0,.24,20)
group('Canopy',lambda f:T(0,0,roof(f)))
def edge(a):
    x=abs((a+22.5)%45-22.5)/22.5
    return 42-20*sqrt(max(0,(1-((x+1)/2)**2)/.75))-1.04
angles=[22.5+i*1.875 for i in range(193)]
lat('Retainer',[(53.5,159.3),(53.5,160.4),(54.5,160.6),(58,159.6),(59,158.3),(59,157.6)],B,n=64,ring=True,be=.2)
plate('Octagram',[[sphere(a,19+(edge(a-22.5)-19)*i/9,173.75) for a in angles] for i in range(10)],U,3.8,.34)
lat('Cartouche',[(57,163),(57,164.9),(59,164.2),(59,162.4)],L,n=80,ring=True,be=.26)
disc=band('Crown disc',0,180,0,18.64,173.75,U,3.8,48,9)
disc.data.materials.append(A)
for face in disc.data.polygons:
    if face.normal.dot(face.center)<-100: face.material_index=1
number(46,ID,A,disc)

for j in (-1,1):
    for k in (-1,1):
        rod('Capital',(55*j,48*k,147.55),(55*j,48*k,154.8),6.3,L,be=.8)
# Lowered lift nested inside the centre chassis.
def head(f): return 152*ease(f,13,79)
for i in range(5):
    group('Lift%d'%i,lambda f,i=i:T(0,0,head(f)*i/4))
    r=11-i*1.9
    rod('Neck sleeve',(0,0,-66+i*.55),(0,0,-18.65+i*.5),r,[B,S,U,S,B][i],r-1.32 if i<4 else 0,be=.25,n=24)
    if i==4: rod('Collar',(0,0,-16.94),(0,0,-16.25),14,S,be=.18)
group('Helm',lambda f:T(0,0,head(f)))
lat('Gorget',[(47.5,-16),(48,-13),(43,-9),(35,3),(28,16),(27,25)],U,n=48,be=.8)
lat('Gorget piping',[(47.8,-15.8),(48.7,-14.8),(48.4,-13),(46,-13)],L,n=48,ring=True,be=.3)
lat('Helmet',[(22,21.5),(28,25),(33,30),(37,37),(39.7,46),(40.4,56),(40.3,66),(38.7,78),(34,89),(28,98),(20,105),(11,110),(.1,113)],A,n=56,xy=(.94,1.08))
for m,z0,z1,r,w in [(U,53,72,41.4,85),(B,56,69,41.95,62),(E,60,64.4,42.35,48)]:
    rows=[[polar(270+w*i/20,r1,z) for i in range(-20,21)] for r1,z in [(r-3,z0),(r-.9,z0),(r,z0+.9),(r,z1-.9),(r-.9,z1),(r-3,z1)]]
    vs,fs=grid(rows,False,True)
    for j in [0,40]: fs.append(tuple(range(j,len(vs),41)))
    mesh('Visor',[(x*.96,y*1.10,z) for x,y,z in vs],fs,m,.16,True)
for j in [-1,1]:
    lat('Ear pivot',[(12,0),(13,3),(12,6),(9,8),(6,9)],S,(j*36,3,60),24,.65,V((j,0,0)))
    rod('Boss',(j*44,3,60),(j*46,3,60),5,U)
points=[(-43,76,1.4),(-37,90,3.6),(-26,103,4.5),(-13,112,5.4),(0,115,5.7),(16,111.5,5.1),(30,101,4.6),(41,85,3.8),(45,66,3.1),(43,43,1.5)]
rows=[]
for i,(y,z,r) in enumerate(points):
    t=V((0,*points[min(len(points)-1,i+1)][:2]))-V((0,*points[max(0,i-1)][:2]))
    n=t.normalized().cross(X)
    rows.append([V((r*cos(j*pi/8),y,z))+n*(r*sin(j*pi/8)) for j in range(16)])
mesh('Crest',*grid(rows,True,False,True),U,0,True)
rod('Pin',(0,0,115),(0,0,129),3,S)
ball('Finial',(0,0,129),6.05,G)

# Gate pairs. Opening clears the equator before the wings straighten.
for side in (-1,1):
    for i in range(4):
        q=i-1.5; sx=-side*(1 if q>0 else -1); far=abs(q)>1
        a=(270 if side<0 else 90)+45*q
        v=polar(a+90); u=polar(a); pin=polar(a,157,17)
        home=V((sx*(83 if far else 42),side*(30 if far else 62),17))
        dest=V((-side*q*134,side*(112-7*q*q),17))
        key=('DB' if side<0 else 'IO')+str(i)
        def target(f,p=pin,end=dest,u=u,far=far,sx=sx):
            opened=p+u*(22 if far else 12)
            t=ease(f,22 if far else 40,65 if far else 82)
            clearance=0 if far else 1.8*(ease(f,29,47)-ease(f,53,73))
            return X*sx*clearance+p+u*((22 if far else 12)*ease(f,2,22))+(end-opened)*t
        def gate(f,p=pin,t=target,q=q,v=v):
            return T(*t(f))@R(-33*q*ease(f,24,65),'Z')@R(34*ease(f,2,32),v)@T(*-p)
        name='Drum'; collection=bpy.data.collections[name]
        ball('Gate foot',home,5.8,B)
        strut('Arm'+key+'.',lambda f,p=home:p,target,4,45 if far else 37,5.5,1.06,6.6)
        group(key,gate)
        ball('Pivot',pin,5.8,S)
        rod('Heel',pin+u*3,pin+u*14,5.5,U,be=.55)
        panel=arch('Vault',a,22.08,89.6,42,22,173.65,A,3.8)
        band('Sill',a,22.01,88.3,89.56,174.45,S,1.95,10)
        if side<0:
            layers=[panel]
            for label,w,bottom,shoulder,tip,r,m in [('Reveal',15.2,64,44,27,174.24,S),('Rebate',13.55,62.6,45,28.7,174.52,B),('Pane',12.4,61.5,46,30,174.81,N)]:
                layers.append(arch(label,a,w,bottom,shoulder,tip,r,m,1.8))
            d=sphere(a,52,1)
            for obj in layers:
                pocket(obj,rod('Punch',d*170.25,d*177,16.38,S,be=0,n=40))
            rod('Signal rim',d*170.17,d*171.32,16.26,S,be=.32,n=40)
            lat('Signal',[(14,171),(14,171.41),(13,171.43),(7,171.72),(.1,171.84)],E if i in (0,2) else N,n=40,axis=d)
            pocket(panel,band('Punch',a,21.75,64.46,66.13,176,S,5.2,18))
            band('Selection bar',a,21.62,64.56,66.04,171.84,G,1.54,18)
            number(46,R(a,'Z')@R(76.5,'Y')@R(90,'Z'),U,panel,'8216'[i])
        else:
            layer=arch('Reveal',a,17,84,44,27,174.29,S,1.9)
            for sign in (-1,1):
                az=a+7*sign
                for obj in [panel,layer]:
                    pocket(obj,arch('Punch',az,5.8,81.25,50,37.6,176,B,5.2))
                arch('Twin light',az,5.6,81,50,38,171.84,C if sign<0 else (G if 3-i in (0,2) else N),1.55)

# Lower quadrants, transverse slides and wheel suspension.
def drop(f): return 41*ease(f,14,34)-9*ease(f,59,77)
def extend(f): return 88*ease(f,1,26)-23*ease(f,66,87)
def turn(f): return 180*ease(f,28,65)
for a in (45,135,225,315):
    u=polar(a); v=polar(a+90); p=-Z*69
    j=1 if u.x>0 else -1; k=1 if u.y>0 else -1
    name='Drum'; collection=bpy.data.collections[name]
    rod('Outrigger',polar(a,71,-11),polar(a,134,-11),5.2,B,be=.5)
    rod('Strut',polar(a,134,-60),polar(a,134,-8),7.6,S,6,.35,20)
    group('Runner%d'%a,lambda f:T(0,0,-drop(f)))
    rod('Ram',polar(a,134,-62),polar(a,134,-17.6),5.4,U)
    for i in range(5):
        if i: group('Stay%d.%d'%(a,i),lambda f,i=i,u=u:T(*(u*(extend(f)*i/4)-Z*drop(f))))
        r=6.8-i*1.12
        rod('Telescope',p+u*(119+i*.72),p+u*(145+i*.72),r,[B,S,U,L,B][i],r-.73 if i!=4 else 0,.18,16)
    def shoe(f,u=u):
        p=u*150-Z*69
        return T(*(p+u*extend(f)-Z*drop(f)))@R(turn(f),u)@T(*-p)
    group('Base%d'%a,shoe)
    rod('Bearing',p+u*149,p+u*156,5.6,S,be=.8)
    rod('Bearing seat',p+u*152,p+u*155,8.4,U,be=.6)
    rod('Axle',p+u*148.4,p+u*153,2.3,B)
    band('Buttress',a,44.6,90.5,149.4,173.85,U,4,18,18)
    for lo,hi in [(90.5,93),(147.4,149.4)]: band('Skirting',a,44.55,lo,hi,174.73,S,2.2,18)
    for da in [-15,15]:
        arch('Niche',a+da,9.65,81,62,39,174.45,S,1.55,True)
        arch('Inlay',a+da,7.85,79,61,43,174.82,A,1.37,True)

    name='Drum'; collection=bpy.data.collections[name]
    root=V((j*32,k*27,-36))
    ball('Suspension foot',root,6.8,S)
    def travel(f,j=j,k=k):
        t=ease(f,35,62)
        return V((57*j*ease(f,59,85),k*(60*ease(f,15,36)-16*ease(f,59,83)),-98*t))
    hub=V((j*67,k*51,-75)); joint=hub-X*j*20
    strut('Suspension%d.'%a,lambda f,p=root:p,lambda f,p=joint,tr=travel:p+tr(f),6,33,7,1,7.3)
    group('Wheel%d'%a,lambda f,tr=travel:T(*tr(f)))
    ball('Knuckle',joint,6.5,B)
    rod('Axle',joint,hub,5.1,L,be=.5)
    lat('Tyre',[(34,-6),(38,-6),(41,-4),(42,-2),(42,2),(41,4),(38,6),(34,6)],N,hub,48,.42,X,True)
    lat('Felloe',[(26,-4),(34,-5),(36,-4),(36,4),(34,5),(26,4)],U,hub,48,.55,X,True)
    rod('Rim',hub-X*j*5,hub+X*j*5,33,S,31,.32,40)
    lat('Nave',[(14,-14),(17,-6),(17,3),(12,6),(6,7)],S,hub,32,.7,X*j)
    rod('Nave cap',hub+X*j*6,hub+X*j*10,6,G,be=1,n=20)
    for i in range(10):
        e=V((0,cos(i*pi/5),sin(i*pi/5)))
        rod('Spoke',hub+e*14,hub+e*27,3.1,A,be=.5,n=10)
exec((D/'animate.py').read_text(encoding='utf8'))
