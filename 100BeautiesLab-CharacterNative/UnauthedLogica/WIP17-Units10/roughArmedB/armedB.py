# Blender --background --factory-startup --python armedB.py [-- check | 20 27 ...]
# Studio, primitive helpers, core walls and intersection test adapted from ../roughArmed/armed.py.
# Dimensions in mm. Front = -Y. Logic purple from ../rough/rough.py.

import sys, math
from math import sin, cos, radians, pi
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V

out = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = .001
sc.unit_settings.length_unit = 'MILLIMETERS'
gpu = bpy.context.preferences.addons['cycles'].preferences
gpu.compute_device_type = 'OPTIX'
gpu.refresh_devices()
for d in gpu.devices:
    d.use = d.type == 'OPTIX' and '5060 Ti' in d.name
assert any(d.use for d in gpu.devices), 'RTX 5060 Ti OptiX required'
print('OPTIX', [d.name for d in gpu.devices if d.use])
r = sc.render
r.engine = 'CYCLES'
sc.cycles.device = 'GPU'
sc.cycles.samples = 6
sc.cycles.max_bounces = 2
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPTIX'
r.film_transparent = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
r.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.world = bpy.data.worlds.new('Studio')
sc.world.color = (.47,.51,.60)
def group(name, parent=sc.collection):
    g=bpy.data.collections.new(name)
    parent.children.link(g)
    return g

studio=group('Studio')
for label, direction, power, tint in [
        ('Key',(-.55,-.8,1),3.1,(1,.94,.85)),
        ('Fill',(.85,-1,.3),1.45,(.8,.88,1)),
        ('Rim',(.45,.6,.9),3.9,(.86,.95,1))]:
    light=bpy.data.lights.new(label,'SUN')
    light.energy,light.angle,light.color=power,.32,tint
    ob=bpy.data.objects.new(label,light)
    ob.rotation_euler=V(direction).to_track_quat('Z','Y').to_euler()
    studio.objects.link(ob)
cam=bpy.data.objects.new('Ortho',bpy.data.cameras.new('Ortho'))
studio.objects.link(cam)
sc.camera=cam
cam.data.type='ORTHO'
cam.data.clip_end=12000
studio.hide_select=True

def material(name,color,metal=.18,glow=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF').inputs
    bs['Base Color'].default_value=m.diffuse_color
    bs['Metallic'].default_value=metal
    bs['Roughness'].default_value=.38
    bs['Emission Color'].default_value=m.diffuse_color
    bs['Emission Strength'].default_value=glow
    return m

A=material('Armor',(.83,.805,.735))
D=material('Frame',(.031,.048,.078),.37)
B=material('Input',(.85,.43,.067),.55)
S=material('Steel',(.28,.38,.45),.5)
T=material('Output',(.016,.64,.72),.22,.25)

def place(data,label,pos,mat,bevel=0):
    o=bpy.data.objects.new(str(n)+' '+label,data)
    col.objects.link(o)
    o.location=offset+V(pos)
    data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new('Chamfer','BEVEL')
        mod.width=bevel
        mod.segments=5 if bevel>=25 else 2
        mod.harden_normals=True
    return o

def solid(bm,label,p,m,b=0):
    mesh=bpy.data.meshes.new(label)
    bm.to_mesh(mesh)
    bm.free()
    return place(mesh,label,p,m,b)

def box(label,p,size,m=A,b=10):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bmesh.ops.scale(bm,vec=size,verts=list(bm.verts))
    return solid(bm,label,p,m,min(b,min(size)*.38))

X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def cyl(label,p,rad,length,m=D,axis=Z,b=3):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=rad,radius2=rad,depth=length)
    o=solid(bm,label,p,m,min(b,length*.32))
    o.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
    return o

def bar(label,a,b,width,m=D,depth=None):
    a,b=V(a),V(b)
    o=box(label,(a+b)/2,(width,depth or width,(a-b).length+16),m,width*.18)
    o.rotation_euler=V(Z).rotation_difference(b-a).to_euler()
    return o

def line(label,points,rad,m):
    data=bpy.data.curves.new(label,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=rad
    data.bevel_resolution=3
    data.use_fill_caps=True
    s=data.splines.new('POLY')
    s.points.add(len(points)-1)
    for pt,v in zip(s.points,points):
        pt.co=(*v,1)
    return place(data,label,(0,0,0),m)

def ring(label,p,rad,width,m,axis=Y,arc=360):
    steps=48
    points=[(rad*cos(radians(i*arc/steps)),rad*sin(radians(i*arc/steps)),0) for i in range(steps+1)]
    o=line(label,points,width,m)
    o.location+=V(p)
    o.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
    return o


from mathutils import Matrix
from mathutils.bvhtree import BVHTree
H=material('Heat',(.85,.43,.067),.12,1.4)
W=material('Plate',(.61,.655,.66),.34)
K=material('Rubber',(.009,.014,.022),.06)
sides=(-1,1)
models={}

def plate(name,p,outline,depth,m=A,b=6,side=False):
    # Extrude in Y (or X for side profiles).
    bm=bmesh.new()
    rows=[[bm.verts.new((y,x,z) if side else (x,y,z)) for x,z in outline]
          for y in (-depth/2,depth/2)]
    for row in rows: bm.faces.new(row)
    for i in range(len(outline)):
        bm.faces.new([rows[j][k] for j,k in ((0,i-1),(0,i),(1,i),(1,i-1))])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    return solid(bm,name,p,m,b)

def rod(name,a,b,r,m):
    a,b=V(a),V(b)
    return cyl(name,(a+b)/2,r,(b-a).length,m,b-a,2)

def bolt(p,axis=Y,r=14):
    cyl('Seat',p,r*1.3,6,D,axis,1)
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=r,radius2=r,depth=15)
    ob=solid(bm,'Bolt',p,S,1.5)
    ob.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()

def lens(p,r,axis=Y,m=T):
    cyl('Bezel',p,r+9,18,D,axis)
    cyl('Glass',p,r,24,m,axis,5)

def heater(points,axis=Y):
    line('Recess',points,11,D)
    line('Heater', [V(p)-V(axis)*6 for p in points],6,H)
    for p in (points[0],points[-1]):
        cyl('Terminal',p,15,30,B,axis)
        cyl('Insulator',p,8,34,D,axis)

def shell(z):
    # Six independent walls. Sphere of radius 175 around (0,0,z) stays clear.
    for i in sides:
        box('Side',(i*213,0,z),(48,420,394),A,22)
        box('Panel',(0,i*199,z),(400,30,394),D,12)
        box('Cap',(0,0,z+i*196),(464,410,30),S,12)
        box('Rear plate',(i*102,225,z),(196,42,355),A,15)
        for dz in (-145,145): bolt((i*165,246,z+dz))
        for j in range(4):
            box('Cooling slot',(i*104,246,z-104+j*25),(114,10,12),S,4)
    box('Rear crossbar',(0,252,z+59),(355,28,90),D,10)

def head(z,y,w,h,depth):
    box('Rounded head',(0,y,z),(w,depth,h),A,51)
    f=y-depth/2
    box('Chin split',(0,f,z-h*.21),(8,8,h*.38),D,2)
    box('Visor',(0,f-3,z),(w*.88,30,43),K,13)
    box('Brow',(0,f,z+42),(w*.83,12,8),S,3)
    lens((0,f-19,z),13 if alice else 23)
    for i in sides:
        box('Ear',(i*w/2,y+20,z),(26,depth*.56,h*.54),W,10)
        for j in sides:
            box('Slot',(i*(w/2+13),y+20,z+j*17),(8,depth*.35,10),D,3)


P=material('Logic',(.32,.103,.66),.23)
alice=False

def vent(x,y,z,span=130):
    for j in (-1,0,1):
        box('Vent',(x,y,z+27*j),(span,12,12),D,3)

def hinge(x,y,z,r=64,width=148):
    cyl('Joint',(x,y,z),r,width,D,X,6)
    cyl('Axle',(x,y,z),r*.74,width+12,S,X)
    bolt((x+math.copysign(width/2+6,x),y,z),X,r*.34)

def hydraulic(a,b,r):
    a,b=V(a),V(b)
    rod('Piston',a,b,r*.61,S)
    rod('Sleeve',a,a.lerp(b,.57),r,A)
    rod('Seal',a.lerp(b,.51),a.lerp(b,.59),r*1.04,B)

def face(z,y,w=320):
    head(z,y,w,192,190)
    box('Logic seat',(0,y-94,z-60),(94,16,24),D,5)
    box('Logic',(0,y-103,z-60),(68,8,14),P,3)

def wedge(i,x,y,z):
    profile=[(-135,-85),(-135,-14),(42,99),(135,99),(135,-85)]
    plate('Shoulder',(i*x,y,z),[(i*u,v) for u,v in profile],236,W,10)
    plate('Blank nameplate',(i*x,y-123,z),[(i*u*.94,v*.91) for u,v in profile],24,A,6)
    for j in sides: bolt((i*(x+135),y+78*j,z+8),X)

def twin():
    shell(940)
    face(966,-282)
    # Bridge leaves a split both above and below the center.
    for i in sides:
        x=i*426
        for z in (840,1050):
            cyl('Bridge',(i*276,0,z),77,140,D,X)
            cyl('Clamp',(i*264,0,z),82,27,B,X)
        box('Hull',(x,0,1004),(282,443,736),D,38)
        plate('Tower',(x,0,0),[(-238,997),(-238,1370),(-120,1500),(185,1500),
              (253,1432),(253,886),(130,828)],300,A,20,True)
        wedge(i,426,-152,1266)
        vent(x,254,1310,180)
        box('Rear cover',(x,226,807),(256,62,349),W,18)
        for j in range(4):
            box('Input',(x+i*(j-1.5)*45,259,843),(18,12,120),B,4)
        cyl('Leg',(x,22,482),98,416,D)
        cyl('Cuff',(x,22,520),121,154,W)
        hinge(x,22,331,92,270)
        plate('Shoe',(x,0,0),[(-405,40),(-376,181),(-99,313),(212,313),
              (316,167),(316,40)],312,A,18,True)
        box('Sole',(x,-46,34),(324,720,68),D,14)
        vent(x,315,110)
        # Flanking kite shield with a thick, stepped rim.
        cyl('Shield pivot',(i*596,0,865),107,156,S,X)
        outline=[(-331,1135),(-197,1279),(178,1154),(273,909),(188,445),(-108,235),(-331,517)]
        for u,k,m in [(666,1,D),(699,.955,W),(729,.87,A)]:
            plate('Shield',(i*u,0,0),[(a*k,804+(b-804)*k) for a,b in outline],58,m,12,True)
        for y,z in ((-225,1060),(118,1005),(-103,413)): bolt((i*758,y,z),X,19)
        for j in range(3):
            box('Slot',(i*758,4,740+j*38),(10,210,17),S,3)
        cyl('Wrist',(x,-264,804),126,212,S,Y,12)
        cyl('Palm',(x,-376,804),153,88,A,Y,12)
        cyl('Inverter',(x,-426,804),84,25,D,Y)
        ring('Contact',(x,-441,804),62,8,B)
        lens((x,-446,804),30)
        for j in range(4):
            # One hooked talon per input; rotate around the wrist.
            start=len(col.objects)
            plate('Claw',(0,0,0),[(-348,99),(-408,100),(-600,185),(-734,97),
                  (-697,184),(-596,257),(-386,174)],75,W,6,True)
            for side in sides:
                heater([(side*37,y,z) for y,z in [(-414,145),(-599,218),(-682,169)]],(-side,0,0))
            hinge(0,-387,137,46,93)
            transform(start,(x,0,804),j*90+33,'Y')

def transform(start,p,angle,axis='Z'):
    rot=Matrix.Rotation(radians(angle),3,axis)
    for ob in list(col.objects)[start:]:
        ob.location=offset+V(p)+rot@(ob.location-offset)
        ob.rotation_euler=(rot@ob.rotation_euler.to_matrix()).to_euler()

def hover():
    shell(848)
    cyl('Deck',(0,0,1084),323,93,D,Z,13)
    cyl('Upper deck',(0,0,1139),299,74,A,Z,18)
    cyl('Keel',(0,0,600),322,109,W,Z,16)
    face(918,-305,354)
    box('Blank nameplate',(0,-243,728),(343,78,148),A,12)
    for angle in (-60,60,180):
        start=len(col.objects)
        bar('Spoke',(0,-231,718),(0,-499,479),167,D,210)
        cyl('Leaf',(0,-505,531),291,354,A,Z,44)
        cyl('Belt',(0,-505,557),294,72,D,Z,9)
        box('Indicator',(0,-800,557),(133,21,28),T,8)
        cyl('Shoulder',(0,-505,731),255,91,W,Z,19)
        cyl('Coil housing',(0,-505,313),250,123,S,Z,15)
        cyl('Throat',(0,-505,228),214,92,D,Z,8)
        cyl('Heat shield',(0,-505,161),257,85,A,Z,14)
        cyl('Base',(0,-505,115),235,60,K,Z,6)
        ring('Downward heater',(0,-505,88),216,28,H,Z).data.bevel_resolution=4
        for j in (-1,0,1):
            top=(1480 if angle==180 else 1130)-abs(j)*138
            x,y=151*j,-619+abs(j)*68
            cyl('Intake',(x,y,(top+716)/2),65,top-780,S,Z,6)
            cyl('Casing',(x,y,(top+753)/2),71,top-843,A,Z,7)
            cyl('Band',(x,y,top-79),69,23,B)
            cyl('Lip',(x,y,top-35),78,54,D,Z,7)
            cyl('Opening',(x,y,top-10),60,10,K,Z,2)
            ring('Rim',(x,y,top-5),61,5,W,Z).data.bevel_resolution=4
            for h in sides:
                box('Vane',(x,y+h*19,top-4),(96,9,5),S,1)
        transform(start,(0,0,0),angle)

def wheel(x,y,r,w):
    for label,dr,dw,m in [('Tyre',1,0,K),('Wall',.87,7,D),('Rim',.71,15,W),
                          ('Hub',.46,21,S),('Cap',.24,28,B)]:
        cyl(label,(x,y,r),dr*r,w+dw,m,X,10 if dr==1 else 3)
    bolt((x+math.copysign(w/2+14,x),y,r),X,13)

def disc():
    shell(450)
    cyl('Mount',(0,0,695),215,99,S)
    box('Floor',(0,0,245),(721,1110,48),D,26)
    box('Nose',(0,-393,454),(733,363,252),A,36)
    face(464,-574)
    box('Rear',(0,391,441),(730,331,211),A,24)
    for i in sides:
        for j in range(4):
            y=-435+286*j
            wheel(i*408,y,138,141)
            cyl('Suspension',(i*319,y,185),70,182,S,X)
        box('Fender',(i*399,0,344),(209,1194,92),W,20)
        vent(i*188,557,449,205)
    wheel(0,599,138,159)
    cyl('Fork',(0,599,138),45,325,S,X)
    for i in sides:
        bar('Fork',(i*132,599,138),(i*132,467,296),61,D)
    cyl('Turntable',(0,0,769),374,68,D,Z,9)
    cyl('Bearing',(0,0,810),363,29,B)
    cyl('Cradle',(0,0,851),386,73,W,Z,12)
    # Vertical disc and eight radial feeds around a single central bore.
    for y,r,d,m in [(66,430,340,A),(-105,406,46,S),(-131,353,21,D),(239,367,42,W)]:
        cyl('Disc',(0,y,1070),r,d,m,Y,18)
    cyl('Hub',(0,264,1070),226,43,D,Y)
    cyl('Access',(0,290,1070),201,24,A,Y)
    box('Blank nameplate',(0,304,1070),(284,20,163),W,10)
    for j in range(8):
        start=len(col.objects)
        box('Feeder',(0,-146,339),(119,100,126),A,14)
        bolt((0,-197,356),Y,17)
        line('Feed',[(0,-172,318),(0,-224,276),(0,-224,214),(0,-294,132)],32,W)
        cyl('Collar',(0,-224,246),37,29,B)
        box('Slot',(0,261,299),(33,11,72),D,4)
        transform(start,(0,0,1070),j*45+22.5,'Y')
    for y,r,d,m in [(-234,175,212,S),(-337,191,67,A),(-410,151,95,D),
                     (-467,167,39,B),(-512,186,78,W),(-549,143,12,K)]:
        cyl('Central port',(0,y,1070),r,d,m,Y,7)
    ring('Liner',(0,-554,1070),121,7,S)
    ring('Gate',(0,-557,1070),86,5,P)

def scorpion():
    shell(650)
    face(653,-289,308)
    box('Abdomen',(0,344,656),(409,240,296),D,44)
    for j in range(3):
        box('Back plate',(0,268+100*j,700+j*48),(451-52*j,128,280-j*22),A,28)
    vent(0,532,809)
    for i in sides:
        wedge(i,312,-76,798)
        for t in sides:
            x,y=i*(455+48*t),t*314
            a=V((i*212,t*117,601))
            b=V((x,y,425))
            rod('Femur',a,b,60,D)
            hydraulic(a+V((0,0,53)),b+V((0,0,47)),41)
            hinge(x,y,425,78,182)
            profile=[(-86,430),(65,419),(184,92),(157,0),(106,0),(-56,153)]
            plate('Foot',(x,0,0),[(y+t*d,z) for d,z in profile],136,A,6,True)
            plate('Heel',(x+i*68,0,0),[(y+t*d,z) for d,z in
                  [(-43,355),(41,355),(119,127),(53,145),(-17,208)]],20,S,5,True)
            bolt((x+i*80,y+t*25,275),X)
        x=377*i
        a,b,c=V((x,0,826)),V((x,251,1334)),V((i*477,-455,1196))
        bar('Upper arm',a,b,126,D)
        hydraulic(a+V((0,-47,0)),b+V((0,-54,0)),44)
        hinge(x,251,1334,86,178)
        bar('Long arm',b,c,145,A,127)
        hydraulic(b+V((i*70,0,-43)),c+V((i*70,0,-43)),34)
        hinge(c.x,c.y,c.z,91,191)
        profile=[(-397,1190),(-480,1282),(-682,1122),(-780,582),
                 (-625,749),(-530,995)]
        plate('Sickle',(c.x,0,0),profile,92,S,6,True)
        for j in sides:
            plate('Blade',(c.x+j*45,0,0),[(-420,1185),(-484,1257),(-656,1101),
                  (-753,641),(-636,790),(-551,1011)],23,A,5,True)
            heater([(c.x+j*56,y,z) for y,z in
                    [(-552,1157),(-623,1087),(-718,730),(-651,823)]],(-j,0,0))

def rack():
    shell(845)
    face(869,-301,365)
    box('Beam',(0,66,1076),(700,273,96),D,17)
    for i in sides:
        wedge(i,336,-55,939)
        for t in sides:
            x,y=i*425,t*361
            a=V((i*237,t*136,774))
            b=V((x,y,635))
            c=V((i*516,t*474,139))
            rod('Hip',a,b,71,D)
            hydraulic(a+V((0,0,59)),b+V((0,0,61)),37)
            bar('Strut',b,c,104,D)
            bar('Greave',b,b.lerp(c,.65),149,A)
            hydraulic(b+V((0,-t*76,0)),c+V((0,-t*60,0)),36)
            hinge(x,y,635,84,192)
            hinge(c.x,c.y,139,64,269)
            for j in sides: wheel(c.x+j*99,c.y,139,86)
            box('Mudguard',(c.x,c.y,300),(302,237,52),W,14)
    # Continuous sliding bar spans all eight tubes; shown raised/open.
    box('Support',(0,109,1156),(1208,309,144),S,15)
    for i in sides:
        bar('Brace',(i*240,206,840),(i*533,206,1149),85,D)
        box('Guide',(i*601,43,1345),(55,172,370),A,13)
        bolt((i*601,-43,1445),Y,17)
    for j in range(8):
        x=(j-3.5)*145
        box('Cell',(x,155,1266),(139,367,237),A,15)
        cyl('Tube',(x,-70,1288),64,148,D,Y,6)
        cyl('Lip',(x,-152,1288),67,29,W,Y)
        cyl('Bore',(x,-168,1288),51,8,K,Y)
        ring('Liner',(x,-172,1288),40,4,B)
        cyl('Cap',(x,345,1288),56,28,S,Y)
        bolt((x,360,1288),Y,20)
        box('Latch',(x,-137,1411),(97,66,53),D,7)
    box('Clear bar',(0,-146,1452),(1252,76,80),B,12)
    box('Strip',(0,-186,1452),(1108,14,29),D,4)
    box('Clear',(0,-195,1452),(112,14,19),P,4)
    for i in sides:
        box('Slide',(i*597,-76,1452),(55,180,80),S,7)

spec={20:(twin,940,1500),27:(hover,848,1480),30:(disc,450,1500),
      112:(scorpion,650,1420),273:(rack,845,1530)}
for idx,(n,(build,zc,height)) in enumerate(spec.items()):
    offset=V(((idx-2)*2200,0,0))
    col=group(str(n))
    models[n]=(col,offset)
    col['Core center mm']=[0,0,zc]
    build()


def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    bounds=[]
    trees=[]
    names=[]
    center=origin+V((0,0,spec[n][1]))
    closest=999
    for ob in g.objects:
        ev=ob.evaluated_get(graph)
        me=ev.to_mesh()
        pts=[ev.matrix_world@v.co for v in me.vertices]
        tree=BVHTree.FromPolygons(pts,[list(f.vertices) for f in me.polygons],epsilon=.05)
        ev.to_mesh_clear()
        bounds.append([(min(v[j] for v in pts),max(v[j] for v in pts)) for j in range(3)])
        dist=tree.find_nearest(center)[3]
        if dist<175: print(ob.name,dist)
        closest=min(closest,dist)
        trees.append(tree)
        names.append(ob.name)
    low=min(b[2][0] for b in bounds)
    high=max(b[2][1] for b in bounds)
    print(n,'Z',low,high,'core clearance radius',closest,flush=True)

    parent=list(range(len(names)))
    def root(j):
        while j!=parent[j]: j=parent[j]
        return j
    for j,u in enumerate(bounds):
        for k,v in enumerate(bounds[:j]):
            if root(j)==root(k): continue
            if any(a>d+.1 or b<c-.1 for (a,b),(c,d) in zip(u,v)): continue
            if trees[j].overlap(trees[k]): parent[root(j)]=root(k)
    groups={}
    for j,name in enumerate(names): groups.setdefault(root(j),[]).append(name)
    print('components',len(groups),flush=True)


    for part in groups.values():
        if len(part)<len(names)/2: print('Detached',part[:10])
    return (abs(low-(60 if n==27 else 0))<.1 and abs(high-spec[n][2])<.1
            and closest>=175 and len(groups)==1)

bpy.context.view_layer.update()
assert all([verify(key,g,origin) for key,(g,origin) in models.items()])

def frame(key,view):
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    r.resolution_x,r.resolution_y=1000,1200
    yaw,pitch=(28,15) if view=='stand' else (146,16)
    if key in (20,30) and view=='stand': yaw,pitch=17,10
    if key==27: yaw,pitch=(18,30) if view=='stand' else (163,19)
    if key==112: yaw=36 if view=='stand' else 148
    yaw,pitch=radians(yaw),radians(pitch)
    look=V((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
    q=look.to_track_quat('Z','Y')
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=2250
    g,pos=models[key]
    pts=[q.inverted()@(o.matrix_world@V(p)-pos) for o in g.objects for p in o.bound_box]
    center=V([(min(p[j] for p in pts)+max(p[j] for p in pts))/2 for j in range(3)])
    cam.location=pos+q@center+look*3600
    r.filepath=f'//{key}-{view}.png'

frame(20,'stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=30000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=6200
        space.region_3d.view_location=(0,0,750)
        space.region_3d.view_rotation=V((.15,-1,.16)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'check' not in wanted:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'armedB.blend'),compress=True)
    for key in models:
        if wanted and str(key) not in wanted: continue
        for view in ('stand','back'):
            frame(key,view)
            bpy.ops.render.render(write_still=True)
