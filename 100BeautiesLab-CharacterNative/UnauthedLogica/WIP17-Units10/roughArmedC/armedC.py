# Blender --background --factory-startup --python armedC.py [-- check | 82 89 ...]
# Studio, primitive helpers, core walls and intersection test adapted from ../roughArmed/armed.py and ../roughArmedB/armedB.py.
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

def transform(start,p,angle,axis='Z'):
    rot=Matrix.Rotation(radians(angle),3,axis)
    for ob in list(col.objects)[start:]:
        ob.location=offset+V(p)+rot@(ob.location-offset)
        ob.rotation_euler=(rot@ob.rotation_euler.to_matrix()).to_euler()

def wheel(x,y,r,w):
    for label,dr,dw,m in [('Tyre',1,0,K),('Wall',.87,7,D),('Rim',.71,15,W),
                          ('Hub',.46,21,S),('Cap',.24,28,B)]:
        cyl(label,(x,y,r),dr*r,w+dw,m,X,10 if dr==1 else 3)
    bolt((x+math.copysign(w/2+14,x),y,r),X,13)

def shoe(x,y,w,l):
    box('Sole',(x,y,24),(w,l,48),D,12)
    plate('Foot',(x,y,0),[(-l/2,39),(-l/2,84),(-l*.29,157),
          (l*.32,157),(l/2,110),(l/2,39)],w-8,A,12,True)

def port(x,y,z,r):
    # y = front of the supporting plate
    cyl('Mouth',(x,y-13,z),r,36,S,Y,5)
    cyl('Well',(x,y-31,z),.83*r,12,K,Y)
    ring('Lip',(x,y-37,z),r*.77,r*.07,B)
    cyl('Bore',(x,y-37,z),.57*r,6,D,Y,1)

def blade(x,y,z,i,length,lean):
    start=len(col.objects)
    hull=[(-76,0),(72,0),(108,length*.73),(0,length),(-79,length*.8)]
    plate('Edge',(0,0,0),hull,64,S,0)
    plate('Blade',(0,0,0),[(a*.81,b*.925) for a,b in hull],86,A,6)
    for j in sides:
        heater([(-37,j*44,78),(-39,j*44,length*.70),(0,j*44,length*.84),
                (54,j*44,length*.64),(34,j*44,78)],(0,-j,0))
    box('Cuff',(0,0,38),(189,131,75),D,10)
    transform(start,(x,y,z),i*lean,'Y')

def adder():
    shell(985)
    for i in sides:
        x=i*191
        shoe(x,-22,326,550)
        cyl('Lift',(x,0,426),122,597,D)
        cyl('Shin',(x,0,300),143,295,W,Z,14)
        cyl('Collar',(x,0,444),150,47,S)
        cyl('Seal',(x,0,493),127,24,B)
        box('Slide',(x,0,670),(306,326,236),A,27)
        vent(x,-164,661,174)
        box('Blank nameplate',(i*247,0,1065),(48,374,211),A,18)
    for z in (867,1117):
        box('Sum',(0,-249,z),(455,125,226),A,17)
        box('Register',(0,-311,z),(316,28,94),D,8)
        for i in sides:
            box('Pair',(i*83,-325,z),(99,14,44),B,6)
        lens((0,-328,z),19)
        box('Arm',(-416,-14,z),(323,444,241),W,22)
        cyl('Stage',(-416,-351,z),119,307,D,Y,9)
        cyl('Collar',(-416,-387,z),124,93,A,Y,8)
        port(-416,-500,z,102)
        vent(-416,208,z)
    box('Bridge',(-294,0,983),(168,304,325),D,14)
    line('Carry',[(-515,-185,867),(-623,-185,867),(-656,-185,902),
                  (-656,-185,1082),(-623,-185,1117),(-515,-185,1117)],20,B)
    box('Crown',(0,12,1295),(476,430,226),W,24)
    face(1444,-123,405)
    vent(0,227,1310,273)
    hinge(340,0,918,106,265)
    bar('Left arm',(378,0,924),(508,-238,649),144,D)
    hinge(509,-237,650,89,219)
    blade(511,-242,680,1,860,14)
    wedge(1,383,0,1162)

def memory():
    shut=n==189
    shell(1000)
    box('Chest',(0,-263,1000),(626,158,620),A,28)
    box('Matrix',(0,-334,1000),(569,41,568),D,14)
    box('Crown',(0,0,1280),(534,421,172),W,16)
    face(1444,-111,402)
    for j in range(4):
        z=790+j*140
        for k in range(4):
            x=140*k-210
            if shut:
                port(x,-353,z,47)
                # Static samples of the three shutter positions.
                lift=(0,35,75,35)[j]
                box('Shutter',(x,-404,z+lift),(112,25,82),W,7)
                box('Brass edge',(x,-416,z+lift-29),(108,9,13),B,3)
            else:
                cyl('Open socket',(x,-366,z),57,36,S,Y,4)
                cyl('Well',(x,-385,z),43,12,K,Y)
                ring('Open contact',(x,-386,z),49,8,H,Y,275)
        if shut:
            box('Shutter rail',(0,-392,z+39),(572,20,13),S,3)
    box('Keel',(0,0,716),(570,431,179),D,22)
    for i in sides:
        x=i*(408 if shut else 446)
        hinge(i*332,11,1128,89,245)
        wedge(i,406,0,1211 if not shut else 1350)
        box('Upper arm',(x,0,1138),(158,167,328),D,14)
        u=i*(407 if shut else 563)
        bar('Arm',(x,0,1065),(u,-159,884),121,S)
        plate('Guard',(u,0,0),[(-281,795),(-281,1117),(-65,1162),(3,884),(-132,758)],167,A,11,True)
        cyl('Contact',(u,-280,947),74,34,D,Y)
        if shut:
            for k in (-1,0,1): box('Gate',(u,-302,947+36*k),(113,18,25),B if k==0 else W,4)
        else: ring('Open',(u,-301,947),56,11,B,Y,275)
        for t in sides:
            a=(i*238,t*135,708)
            x=i*((427 if t<0 else 530) if shut else (458 if t<0 else 559))
            y=t*(398 if shut else 362)
            b=(x,y,435)
            hinge(*a,75,166)
            bar('Strut',a,b,109)
            hydraulic((a[0]+i*65,a[1],715),(x+i*65,y,436),39)
            hinge(*b,77,208)
            box('Lower leg',(x,y,311),(161,167,275),A,15)
            if shut:
                for j in sides: wheel(x+i*j*77,y,151,109)
                cyl('Spindle',(x,y,151),51,232,D,X)
                box('Gate',(x,y+t*86,348),(143,25,68),S)
                box('Latch',(x,y+t*99,348),(95,11,14),B)
            else:
                cyl('Ankle',(x,y,169),72,91,S)
                shoe(x,y,241,341)
                cyl('Insulator',(x,y+t*82,322),66,26,D,Y)
                ring('Open foot',(x,y+t*98,322),48,10,B,Y,275)
                plate('Foot blade',(x,0,0),[(t*(v+362),h) for v,h in
                       [(84,49),(80,160),(164,214),(370,27),(166,42)]],140,S,5,True)
                for edge in sides:
                    heater([(x+edge*39,t*544,200),(x+edge*39,t*701,58)],(0,0,-1))
                for side in sides:
                    heater([(x+side*71,t*475,120),(x+side*71,t*520,165),
                            (x+side*71,t*651,65)],(-side,0,0))

def counter():
    shell(820)
    cyl('Table',(0,0,565),280,116,D,Z,15)
    cyl('Race',(0,0,548),287,27,B)
    for angle in (-56,56,180):
        start=len(col.objects)
        hinge(0,-240,540,82,171)
        bar('Upper',(0,-235,548),(0,-522,329),132)
        hydraulic((77,-238,555),(77,-529,322),37)
        hinge(0,-522,329,71,200)
        bar('Calf',(0,-522,330),(0,-596,105),161,A)
        shoe(0,-599,235,315)
        transform(start,(0,0,0),angle)
    box('Rotary mount',(0,-267,824),(512,148,463),A,28)
    cyl('Drum',(0,-405,824),213,166,D,Y,15)
    cyl('Rotor',(0,-494,824),188,59,W,Y)
    for j in range(3):
        a=2*pi*j/3
        x,z=106*sin(a),824+106*cos(a)
        cyl('Cluster',(x,-572,z),74,134,S,Y,8)
        port(x,-636,z,68)
    lens((0,-527,824),26)
    box('Yoke',(0,0,1100),(574,422,169),W,22)
    box('Blank nameplate',(0,216,1109),(449,23,130),A)
    face(1230,-186,278)
    hinge(270,0,1240,133,244)
    cyl('Solo',(399,-64,1280),180,498,A,Y,20)
    cyl('Rotor',(399,-355,1280),153,132,D,Y,10)
    ring('Divider',(399,-402,1280),151,11,P)
    port(399,-418,1280,127)
    vent(399,185,1280)
    for j in range(3):
        box('Steps',(-250,0,807+67*j),(50,78*2**j,39),B,6)

def oscillator():
    shell(720)
    for i in sides:
        x=i*236
        hinge(x,42,531,78,184)
        bar('Link',(x,42,552),(x,213,215),121)
        hydraulic((x+i*72,46,553),(x+i*72,216,211),36)
        wheel(x,226,190,179)
        bar('Arch',(x,226,192),(x,-199,100),134,W)
        hinge(x,-122,126,82,184)
        for j in sides:
            plate('Toe',(x+j*57,0,0),[(-395,0),(-395,55),(-193,163),(-82,161),(-124,0)],104,A,8,True)
        hinge(i*332,0,759,139,237)
        box('Blank nameplate',(i*354,0,888),(208,332,185),A,20)
        cyl('Dial',(i*157,-251,754),141,125,D,Y,8)
        cyl('Scale',(i*157,-317,754),120,19,A,Y)
        ring('Trim',(i*157,-328,754),101,7,B)
        rod('Needle',(i*157,-333,754),(i*157+65,-333,754+i*57),10,P)
        bolt((i*157,-335,754),Y,17)
        for k in (0,1): box('Parallel',(i*134,-233,539+k*39),(221,94,26),S)
        hinge(i*472,-53,639,108,204)
        blade(i*492,-62,639,i,821/cos(radians(20)),20)
        for j in range(2 if i<0 else 5):
            box('Pulse',(i*358,-168,838+22*j),(119,14,10),B,2)
    face(955,-244,350)
    box('Spine',(0,0,976),(368,398,133),W,14)

def fifo():
    shell(959)
    box('Hips',(0,0,702),(477,386,146),W,17)
    for i in sides:
        x=i*139
        hinge(x,0,643,95,205)
        bar('Thigh',(x,0,642),(x,-225,374),135,D)
        hydraulic((x+i*90,0,633),(x+i*90,-225,374),38)
        hinge(x,-225,374,82,231)
        box('Leg',(x,-218,252),(178,188,235),A,14)
        shoe(x,-278,253,426)
        bar('Fork',(x,104,668),(x,443,218),86,S)
        hinge(x,443,218,66,96)
        bar('Arm',(i*234,0,868),(i*325,-377,780),145,D)
        hinge(i*319,-376,788,99,165)
        wedge(i,378,-17,1047)
        box('Shoulder',(i*320,12,927),(182,217,288),W)
    wheel(0,443,218,204)
    cyl('Axle',(0,443,218),73,310,D,X)
    box('Cassette',(0,353,1055),(497,239,624),A,23)
    box('Entrance',(0,468,1065),(439,50,399),D,12)
    box('Upper housing',(0,0,1290),(463,395,266),W,25)
    box('Feed',(0,-305,1086),(466,210,483),D,15)
    box('Arm outlet',(0,-506,775),(574,492,217),A,22)
    box('Outlet',(0,-750,775),(536,28,177),D,11)
    path=[(488,923),(488,1290),(294,1513),(-159,1513),(-435,1290),(-435,885),(-668,875)]
    for k in range(-2,3):
        x=k*82
        for j,((y,z),(v,h)) in enumerate(zip(path,path[1:])):
            a,b=V((x,y,z)),V((x,v,h))
            bar('Lane',a,b,70,D)
            count=round((a-b).length/78)
            for l in range(count):
                p=a.lerp(b,(l+.5)/count)
                link=box('Belt link',p,(59,74,(a-b).length/count-10),B,7)
                link.rotation_euler.x=-math.atan2(v-y,h-z)
        port(x,-761,775,39)
    lens((0,491,858),29)
    lens((0,-755,684),23)
    box('Side mount',(347,0,1175),(255,169,133),D)
    box('Cab',(411,0,1257),(302,315,206),A,23)
    start=len(col.objects)
    head(1255,0,268,175,158)
    transform(start,(411,-150,0),0)

def parity():
    shell(816)
    box('Matrix',(0,-277,817),(479,173,476),A,25)
    box('Front',(0,-364,817),(419,24,420),D,10)
    for j in range(-1,2):
        for k in range(-1,2): port(j*134,-375,817+k*134,59)
    face(1122,-165,344)
    box('Blank nameplate',(0,22,1087),(430,322,155),A,20)
    cyl('Keel',(0,0,545),275,139,D,Z,16)
    for i in sides:
        hinge(i*322,0,892,108,243)
        wedge(i,392,-11,995)
        lens((i*438,-153,1007),25,Y,T if i<0 else P)
        for j in range(4):
            x=i*(317+j*98)
            top=1470-103*j
            bar('Rail',(i*287,42,870),(x,42,803),96,D)
            plate('Radiator',(x,0,0),[(-98,776),(-98,top-111),(33,top),
                  (244,top),(244,902),(138,776)],66,A,9,True)
            box('Fin',(x,247,(top+925)/2),(51,21,top-940),S,5)
            box('Heat',(x,259,(top+925)/2),(17,11,top-961),H,4)
            box('Heat',(x,-99,(top+686)/2),(29,11,top-935),H,4)
    for angle in (-61,61,180):
        start=len(col.objects)
        bar('Spoke',(0,-155,546),(0,-479,362),145,W)
        for z,radius,h,m in [(104,185,88,S),(169,204,65,D),(284,217,182,A),(388,189,52,W)]:
            cyl('Hover',(0,-475,z),radius,h,m,Z,13)
        ring('Lift',(0,-475,130),190,13,T,Z)
        for k in range(-1,2):
            cyl('Intake',(k*103,-576,436),48,115,D,Z,5)
            cyl('Well',(k*103,-576,492),37,8,K)
            ring('Rim',(k*103,-576,495),37,5,B,Z)
        transform(start,(0,0,0),angle)

spec={82:(adder,985,1540),89:(memory,1000,1540),93:(counter,820,1460),
      124:(oscillator,720,1460),189:(memory,1000,1540),225:(fifo,959,1550),
      280:(parity,816,1470)}

for idx,(n,(build,zc,height)) in enumerate(spec.items()):
    offset=V(((idx-3)*2200,0,0))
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
    return (abs(low-(60 if n==280 else 0))<.1 and abs(high-spec[n][2])<.1
            and closest>=175 and len(groups)==1)

bpy.context.view_layer.update()
assert all([verify(key,g,origin) for key,(g,origin) in models.items()])

def frame(key,view):
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    r.resolution_x,r.resolution_y=1000,1200
    yaw,pitch=(28,15) if view=='stand' else (146,16)
    if key in (89,189,225) and view=='stand': yaw,pitch=19,12
    if key==82 and view=='stand': yaw=-26
    if key==89 and view=='stand': yaw,pitch=26,16
    if key==93: yaw=14 if view=='stand' else 166
    if key==280: yaw,pitch=(13,21) if view=='stand' else (162,20)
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

frame(82,'stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=30000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=8800
        space.region_3d.view_location=(0,0,750)
        space.region_3d.view_rotation=V((.15,-1,.16)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'check' not in wanted:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'armedC.blend'),compress=True)
    for key in models:
        if wanted and str(key) not in wanted: continue
        for view in ('stand','back'):
            frame(key,view)
            bpy.ops.render.render(write_still=True)
