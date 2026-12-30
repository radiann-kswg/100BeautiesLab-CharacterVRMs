"""72IUS8214. Adapted from approved rough.py; millimetres, -Y front."""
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
def number(size,xf,m,base,text='8214'):
    c=bpy.data.curves.new('8214','FONT'); c.body=text; c.font=F; c.size=size; c.align_x=c.align_y='CENTER'; c.extrude=.63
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
    stamp('8214',171.54,1)
    bm.free(); bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(me); bpy.data.curves.remove(c)
def jewel(d,m,base):
    pocket(base,rod('Punch',d*170.68,d*176,6.08,S,be=0,n=32))
    rod('Register bezel',d*170.56,d*171.82,5.95,S,be=.42,n=24)
    lat('Register',[(4.1,171.1),(4.1,171.86),(3.6,172.02),(1.7,172.12),(.1,172.16)],m,n=24,axis=d)
# Octagonal hollow drum
group('Drum')
def octagon(label,profile,m,b=.5):
    lat(label,profile,m,n=8,be=b,ring=True,phase=22.5)
octagon('Gallery',[(88,-75),(100,-66),(100,70),(94,76),(86,75),(86,-68),(78,-74)],A,1)
octagon('Lower moulding',[(90,-74),(104,-68),(104,-62),(101,-60),(97,-60),(86,-69)],S)
octagon('Plinth',[(100,-59),(101,-58),(101,-55),(99,-55)],U,.3)
octagon('Cornice',[(98,67),(104,71),(104,76),(100,80),(94,78),(93,68)],S,.7)
octagon('Canopy',[(99,75),(89,91),(68,117),(59,133),(56,133),(56,126),(64,113),(84,88),(94,74)],U,.8)
octagon('Crown',[(60,128),(61,131),(61,135),(56,135),(56,128)],S)
for i in range(8):
    a=22.5+45*i
    for (r,z),(s,h) in zip([(98,77),(89,91),(68,117)],[(89,91),(68,117),(59,132)]):
        rod('Rib',polar(a,r,z),polar(a,s,h),2.1,L,n=10)
    rod('Flute',polar(a,99,-55),polar(a,99,67),2.4,S,n=12)
rod('Floor',(0,0,-74),(0,0,-66),87,B,n=32)
pri={270:7,225:5,315:6,180:4,0:3,135:2,45:1,90:0}
for a,k in pri.items():
    for w,h,r,m in [(24,102,94,S),(20.8,96,95.4,B),(17.6,90,96.3,G if k==5 else N)]:
        outline=[(-w,-h*.47),(w,-h*.47)]+[(w*(2*cos(rad(i*6))-1),h*.53-w*1.732+2*w*sin(rad(i*6))) for i in range(11)]
        outline+=[(-x,z) for x,z in outline[-2:1:-1]]
        mesh('Tracery',*grid([[(x,y,z) for x,z in outline] for y in (-r,-r+2.5)],True,False,True),m,.62,False,R(a+90,'Z'))
    if a%90:
        for z in [-36,36]: box('Pier seat',polar(a,100.5,z),(15.4,17,13),S,1.8,a)
    else:
        box('Arch cantilever',polar(a,122,13),(55,13,13),B,1.8,a)
        box('Arch facing',polar(a,121,17),(55,14,6),S,1.2,a)
    box('Slide rail',polar(a,148,12),(8,13,57),B,1.1,a)
    for t in [-1,1]:
        box('Slide lip',polar(a,152,11)+polar(a+90,t*15.25),(15,2.8,61),S,.7,a)
rod('Bell stem',(0,0,-98),(0,0,-72),13.5,B)
group('Bell',lambda f:T(0,0,-8*ease(f,24,62)))
lat('Chime',[(18,-80),(24,-84),(31,-91),(35,-102),(39,-112),(45,-122),(53,-130),(64,-136),(72,-139),(72,-143),(68,-145),(57,-142),(38,-137),(16,-119),(14,-81)],S,ring=True,n=56,be=.7)
lat('INT',[(66,-140),(74,-142),(72,-148),(60,-150),(59,-143)],G,ring=True,n=56,be=.65)
band('Belly',0,180,150.6,180,174.7,U,4,36,10)
lat('Foot ring',[(62,-162),(67,-161),(67,-157),(64,-157)],S,ring=True,n=64,be=.45)
lat('Seat',[(55,-162),(57,-157),(58,-147),(54,-147),(51,-162)],B,ring=True,n=40,be=.6)
# Eight independently raised shutters and captive trunnions
for a,k in pri.items():
    u=polar(a); v=polar(a+90); pivot=polar(a,161,9)
    def slide(f,k=k,u=u):
        return T(*(u*(5*ease(f,3,24))+Z*((5*k-20)*ease(f,31,70))))
    group('Slide%d'%k,slide)
    box('Carriage',polar(a,154.3,9),(2.3,26.8,15),S,1,a)
    for j in [-1,1]:
        rod('Cheek',pivot+v*(8.35*j),pivot+v*(11.6*j),5.9,B,3.1,n=20)
        box('Heel support',pivot-u*5.8+v*j*9.2,(3.9,2.5,7.2),S,.65,a)
        rod('Cap',pivot+v*(11.6*j),pivot+v*(13*j),4.3,L,n=16)
    def swing(f,k=k,p=pivot,v=v,slide=slide):
        return slide(f)@T(*p)@R((43 if k==5 else 34)*ease(f,3,36),v)@T(*-p)
    group('Arch%d'%k,swing)
    rod('Pivot',pivot-v*11.52,pivot+v*11.52,2.7,S,n=16)
    rod('Knuckle',pivot-v*7.8,pivot+v*7.8,5.3,U,3.2,n=20)
    box('Heel',pivot+u*6,(8.5,13,8),S,1.3,a)
    panel=arch('Vault',a,22.08,89.6,42,22,173.65,A,3.8)
    lo=60 if k==7 else 82
    arch('Reveal',a,12.85,lo-.3,44,29.5,174.24,S,1.85)
    arch('Rebate',a,11.42,lo-1.65,45,31.3,174.52,B,1.45)
    arch('Pane',a,10.5,lo-3,46,32.5,174.81,G if k==5 else N,1.45)
    band('Sill',a,22.01,88.3,89.56,174.45,S,1.95,10)
    if k==7:
        number(40,R(a,'Z')@R(73,'Y')@R(90,'Z'),U,panel)
        for deg,m in zip([-14,-9,-4,4,9,14],[G,C,G,C,C,E]): jewel(sphere(a+deg,84,1),m,panel)
# Four-stage transverse guides on the sliding inner pillars.
def drop(f): return ease(f,2,49)
def extend(f): return 76*ease(f,1,28)-11*ease(f,65,87)
def turn(f): return 180*ease(f,30,75)
for a in (45,135,225,315):
    u=polar(a); v=polar(a+90)
    def pier(w,h,t,m):
        def loop(w,z):
            d=w/2; c=2 if w>=20 else 1.25
            return [(x+126,y,z) for x,y in [(d,d-c),(d-c,d),(-d+c,d),(-d,d-c),(-d,-d+c),(-d+c,-d),(d-c,-d),(d,-d+c)]]
        mesh('Sleeve',*grid([loop(w,-h/2),loop(w,h/2),loop(w-2*t,h/2),loop(w-2*t,-h/2)],True,True),m,.44,False,R(a,'Z'))
    group('Pier%d'%a)
    pier(30,116,2.2,A)
    for z in [-55,55]:
        for i in [-1,1]:
            box('Cuff',polar(a,126+i*14.9,z),(3.8,33,6),S,.65,a)
            box('Cuff',polar(a,126,z)+v*i*14.9,(26,3.8,6),S,.65,a)
    for j in [-1,1]:
        for i in [-1,0,1]:
            p=u*(126+j*15)+v*i*9.5
            rod('Lead',p-Z*52,p+Z*52,2.25,L,n=14)
    group('Pier%d.Mid'%a,lambda f:T(0,0,-70*drop(f)))
    pier(23,112,2,U)
    group('Pier%d.Shoe'%a,lambda f:T(0,0,-120*drop(f)))
    box('Ram',u*126,(16,16,108),S,1.65,a)
    box('Yoke',polar(a,126,-57.0),(15.8,15.8,6),B,.65,a)
    p=polar(a,0,-69)
    for i in range(4):
        if i: group('Stay%d.%d'%(a,i),lambda f,i=i,u=u:T(*(u*(extend(f)*i/3)-Z*(120*drop(f)))))
        r=9-i*1.95
        rod('Telescope',p+u*(109+2*i),p+u*(142+2*i),r,[B,S,U,L][i],r-1.22 if i!=3 else 0,.24,20)
    def shoe(f,u=u):
        p=u*150-Z*69
        return T(*(p+u*extend(f)-Z*(120*drop(f))))@R(turn(f),u)@T(*-p)
    group('Base%d'%a,shoe)
    rod('Bearing',p+u*149,p+u*156,5.6,S,be=.8)
    rod('Bearing seat',p+u*152,p+u*155,8.4,U,be=.6)
    rod('Axle',p+u*148.4,p+u*153,2.3,B)
    band('Buttress',a,44.6,90.5,149.4,173.85,U,4,18,18)
    for lo,hi in [(90.5,93),(147.4,149.4)]: band('Skirting',a,44.55,lo,hi,174.73,S,2.2,18)
    for da in [-15,15]:
        arch('Niche',a+da,9.65,81,62,39,174.45,S,1.55,True)
        arch('Inlay',a+da,7.85,79,61,43,174.82,A,1.37,True)
# Nested lift under the helmet
for i in range(5):
    group('Lift%d'%i,lambda f,i=i:T(0,0,185*ease(f,43,85)*i/4))
    r=35-i*6
    rod('Neck sleeve',(0,0,-66+i*.55),(0,0,-18.65+i*.5),r,[B,S,U,S,B][i],r-3.2 if i<4 else 0,be=.5,n=32)
    if i==3:
        lat('Lift collar',[(16,-17.3),(49,-17.3),(49,-16.4),(16,-16.4)],B,n=48,ring=True,be=.23)
group('Helm',lambda f:T(0,0,185*ease(f,43,85)))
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
# Star pivots around two horizontal trunnions
def crown(f): return ease(f,1,25)
def halo(f):
    p=V((0,82,125))
    return T(*(p+Z*(rise*crown(f))))@R(-90*ease(f,25,53),'X')@T(*-p)
group('Halo',halo)
def edge(a):
    x=abs((a+22.5)%45-22.5)/22.5
    return 42-20*sqrt(max(0,(1-((x+1)/2)**2)/.75))-1.04
angles=[i*1.875 for i in range(193)]
lat('Retainer',[(53.5,159.3),(53.5,160.4),(54.5,160.6),(58,159.6),(59,158.3),(59,157.6)],B,n=64,ring=True,be=.2)
plate('Octagram',[[sphere(a,19+(edge(a)-19)*i/9,173.75) for a in angles] for i in range(10)],U,3.8,.34)
lat('Cartouche',[(57,163),(57,164.9),(59,164.2),(59,162.4)],L,n=80,ring=True,be=.26)
group('Medallion',lambda f:halo(f)@R(180*ease(f,23,53),'Z'))
disc=band('Crown disc',0,180,0,18.64,173.75,U,3.8,48,9)
disc.data.materials.append(A)
for face in disc.data.polygons:
    if face.normal.dot(face.center)<-100: face.material_index=1
number(46,ID,A,disc)
name='Halo'; collection=bpy.data.collections[name]
for k,a in enumerate([247.5,292.5,202.5,337.5,157.5,22.5,112.5,67.5]):
    d=sphere(a+180,27,1)
    rod('Socket',d*163.8,d*171.1,9.3,S,n=24)
    rod('Request',d*162.9,d*165,6.85,{5:G,2:E,0:E}.get(k,C),n=24)
for j in [-1,1]:
    p=V((34*j,82,125))
    rod('Pivot barrel',p-X*4,p+X*4,5.4,S,2.9)
    rod('Saddle',p+Z*3.65,p+V((j*1.5,5,20)),3.6,U)
    group('Mast%d'%j)
    rod('Shoe',(34*j,82,78),(34*j,82,93.6),9.2,B)
    for i in range(3):
        if i: group('Mast%d.%d'%(j,i),lambda f,i=i:T(0,0,rise*crown(f)*i/3))
        rod('Guide',(34*j,82,94+i*2.25),(34*j,82,111+i*1.6),8-i*1.8,[S,B,S][i],6.85-i*1.8,be=.22,n=24)
    group('Fork%d'%j,lambda f:T(0,0,rise*crown(f)))
    rod('Piston',(34*j,82,100),(34*j,82,118.5),2.55,U)
    rod('Hinge',p-X*9,p+X*9,2.25,L)
    for s in [-1,1]:
        box('Ear',p+V((s*6.3,0,-2.6)),(2.9,6,11),B,1)
        rod('Crosspiece',p+V((0,0,-7.5)),p+V((s*7,0,-7.5)),1.85,S,n=16)
    name='Halo'; collection=bpy.data.collections[name]
# Machine two vertical sockets in the canopy before keying. Only the static
# lower flange is seated into the drum, moving tubes stay clear of the ribs.
group('Tooling')
for j in [-1,1]:
    tool=rod('Bore',(34*j,82,92.8),(34*j,82,144),8.85,S,be=0,n=36)
    bpy.context.view_layer.update()
    for obj in data['Drum']:
        if obj.data.name.split('.')[0] not in ('Canopy','Rib'): continue
        if not any((v.co-V((34*j,82,v.co.z))).length<16 for v in obj.data.vertices) and 'Canopy' not in obj.name: continue
        mod=obj.modifiers.new('Mast socket','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=tool
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)
bpy.data.objects.remove(parts.pop('Tooling'),do_unlink=True); bpy.data.collections.remove(collection)
data.pop('Tooling'); motion.pop('Tooling')
exec((D/'animate.py').read_text(encoding='utf8'))

