"""Blender --background --factory-startup --python armedA.py [-- check | 00 05 ...]
Studio, primitives, shell, head and connectivity check adapted from ../roughArmed/armed.py.
Coordinates in mm. Front is -Y.
"""
import sys, math
from math import sin, cos, radians, pi
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V

out = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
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
    lens((0,f-19,z),23)
    for i in sides:
        box('Ear',(i*w/2,y+20,z),(26,depth*.56,h*.54),W,10)
        for j in sides:
            box('Slot',(i*(w/2+13),y+20,z+j*17),(8,depth*.35,10),D,3)

P=material('Logic',(.32,.103,.66),.23)
heights={'00':1450,'05':1500,'06':1460,'07':1470,'11':1430,'14':1450}
cores={'00':974,'05':955,'06':815,'07':862,'11':976,'14':952}

def turn(start,origin,angle,axis='Z'):
    rot=Matrix.Rotation(radians(angle),3,axis)
    for obj in list(col.objects)[start:]:
        obj.location=offset+V(origin)+rot@(obj.location-offset)
        obj.rotation_euler=(rot@obj.rotation_euler.to_matrix()).to_euler()

def pivot(p,r,w,i):
    cyl('Joint',p,r,w,D,X)
    cyl('Bearing',p,r*.76,w+12,S,X)
    bolt(V(p)+V((i*(w/2+6),0,0)),X,r*.32)

def piston(a,b,r):
    a,b=V(a),V(b)
    rod('Rod',a,b,r,S)
    rod('Housing',a,a.lerp(b,.58),r*1.52,A)
    rod('Seal',a.lerp(b,.53),a.lerp(b,.61),r*1.62,B)

def badge(y,z,w,h):
    box('Plate seat',(0,y,z),(w+20,32,h+20),S,9)
    box('Blank nameplate',(0,y-19,z),(w,16,h),A,6)

def grille(x,y,z,width,count=4):
    box('Vent well',(x,y,z),(width,22,count*29+15),D,8)
    for j in range(count):
        box('Louvre',(x,y+12,z+29*(j-(count-1)*.5)),(width-26,20,13),S,4)

def mouth(x,y,z,r):
    cyl('Outer sleeve',(x,y,z),r,84,S,Y)
    cyl('Lip',(x,y-40,z),r*.91,22,W,Y)
    cyl('Socket',(x,y-53,z),r*.72,14,D,Y)
    cyl('Bore',(x,y-60,z),r*.54,6,K,Y,1)
    ring('Rim',(x,y-59,z),r*.63,3,S)

def shoe(x,y,w,l,h):
    box('Sole',(x,y,30),(w,l,60),D,18)
    plate('Foot',(x,y,0),[(-l*.5,49),(-l*.5,h*.59),(-l*.27,h),
          (l*.36,h),(l*.5,h*.66),(l*.5,49)],w-8,A,12,True)
    for i in sides:
        box('Toe split',(x+i*w*.27,y-l*.5,min(72,h*.5)),(12,10,min(46,h*.18)),S,3)

def four():
    shell(974)
    box('Skirt',(0,0,733),(605,650,116),D,32)
    box('Deck',(0,0,1206),(735,786,100),W,25)
    head(1325,-47,616,250,577)
    box('Apron',(0,-292,966),(460,187,347),A,30)
    badge(-389,996,344,138)
    grille(0,340,1308,402,3)
    box('Rear bank',(0,278,1300),(470,126,142),A,18)
    for i in sides:
        for t in sides:
            x,y=i*421,t*361
            box('Root',(i*321,t*226,911),(290,305,336),W,21)
            pivot((x,y,821),100,256,i)
            knee=(i*649,t*511,526)
            bar('Thigh',(x,y,821),knee,139)
            piston((x+i*86,y,835),V(knee)+V((i*78,0,0)),32)
            pivot(knee,103,252,i)
            shoe(i*686,t*571,305,396,159)
            plate('Shin',(i*678,0,0),[(t*u,v) for u,v in
                  [(378,108),(374,409),(455,535),(570,535),(691,154),(648,106)]],222,A,19,True)
            for j in range(3):
                box('Shin slot',(i*789,t*501,226+j*42),(12,143,17),S,4)
            start=len(col.objects)
            cyl('Swivel',(0,0,0),131,147,D)
            cyl('Inverter',(0,0,5),141,32,P)
            ring('Inversion ring',(0,0,9),139,9,B,Z)
            box('Twin housing',(0,-42,167),(357,423,218),A,28)
            box('Mantlet',(0,-259,168),(326,48,185),D,15)
            for s in sides:
                cyl('Pair',(s*79,-329,168),69,153,W,Y)
                mouth(s*79,-404,168,69)
                line('Feed',[(s*79,172,169),(s*79,188,72),(0,140,4)],10,B)
            grille(0,170,171,240,3)
            box('Sight',(0,-123,289),(118,155,59),D)
            lens((0,-200,289),18)
            turn(start,(x,y,958),i*(19 if t<0 else 161))

def bird():
    shell(955)
    box('Breast',(0,-266,931),(388,135,312),A,27)
    badge(-333,840,269,96)
    bar('Nape',(0,15,1213),(0,-394,1106),129,W)
    head(1055,-431,301,227,314)
    plate('Beak',(0,0,0),[(-571,1023),(-716,950),(-691,915),(-487,936)],162,A,10,True)
    box('Yoke',(0,251,1036),(648,136,219),D,28)
    grille(0,319,1034,285)
    for i in sides:
        x=i*302
        pivot((x,-35,824),116,218,i)
        a,b,c=(x,-35,824),(x,257,523),(x,-27,164)
        bar('Upper leg',a,b,145,D)
        plate('Haunch',(x,0,0),[(-171,886),(6,935),(275,583),(178,510),(-142,738)],182,A,17,True)
        pivot(b,85,224,i)
        bar('Shank',b,c,84,S)
        piston((x+i*64,251,522),(x+i*64,-19,154),26)
        plate('Gaiter',(x,0,0),[(-150,156),(-88,291),(104,387),(137,314),(20,105)],143,A,11,True)
        pivot(c,71,202,i)
        for s in sides:
            shoe(x+s*70,-115,130,490,121)
        shoe(x,143,145,196,104)
        # Three swept blades, stepped at the roots and open between tips.
        for j,(u,z) in enumerate([(715,1500),(960,1162),(912,770)]):
            a=V((i*295,0,1108-j*80))
            b=V((i*u,0,z))
            along=(b-a).normalized()
            normal=V((-along.z*i,0,along.x*i))
            y=186+105*j
            bar('Spar',(i*214,159,1025),(i*346,y,a.z),94,S)
            pivot((i*317,y,a.z),72,111,i)
            def wingpos(t,w,d=0):
                return a.lerp(b,t)+normal*w+V((0,y+d,0))
            def wing(name,points,thick,m,bev):
                coords=[wingpos(t,w) for t,w in points]
                plate(name,(0,y,0),[(p.x,p.z) for p in coords],thick,m,bev)
            wing('Edge',[(0,-53),(0,53),(.64,73),(1,0),(.79,-67)],75,S,0)
            wing('Vane',[(0,-51),(0,52),(.63,68),(.946,0),(.76,-49)],92,A,7)
            for s in sides:
                heater([wingpos(t,w,46*s) for t,w in
                        [(.23,-24),(.72,-24),(.84,0),(.62,35),(.35,30)]],(0,-s,0))
                cyl('Open contact',wingpos(.13,0,46*s),32,21,D,Y)
                ring('Open loop',wingpos(.13,0,58*s),22,5,P,Y,280)

def wheel(x,y,r,w,i):
    cyl('Tyre',(x,y,r),r,w,K,X,24)
    cyl('Rim',(x,y,r),r*.82,w+12,S,X,12)
    cyl('Wheel',(x,y,r),r*.69,w+24,W,X,9)
    cyl('Hub',(x,y,r),r*.46,w+34,D,X)
    cyl('Hub cap',(x,y,r),r*.29,w+44,A,X)
    bolt((x+i*(w/2+22),y,r),X,r*.12)
    for j in range(8):
        a=pi*j/4
        p=(x+i*(w/2+11),y+r*.58*sin(a),r+r*.58*cos(a))
        cyl('Slot',p,r*.064,12,D,X,2)

def rover():
    shell(815)
    box('Floor',(0,0,514),(761,1675,212),D,38)
    plate('Hull',(0,0,0),[(-958,540),(-958,709),(-643,936),(-208,975),(-208,558)],626,A,28,True)
    box('Engine',(0,560,772),(613,621,367),W,30)
    badge(-957,637,371,109)
    head(986,-387,533,242,399)
    for i in sides:
        grille(i*147,872,760,258,6)
        lens((i*257,-953,636),35)
        for j in range(3):
            y=(j-1)*598
            x=i*490
            cyl('Axle',(i*321,y,285),105,352,D,X)
            wheel(x,y,285,224,i)
            box('Fender',(i*442,y,636),(388,579,119),A,30)
            box('Gimbal',(x,y,739),(234,291,116),S,18)
            start=len(col.objects)
            box('Pod',(0,0,0),(282,417,244),A,25)
            cyl('Cuff',(0,-213,0),106,84,D,Y)
            cyl('Inversion',(0,-250,0),95,36,P,Y)
            mouth(0,-286,0,85)
            grille(0,210,0,201,4)
            box('Fin seat',(i*142,6,0),(25,320,145),D,8)
            for k in range(6):
                box('Stack',(i*157,k*46-109,12),(32,22,84),S,4)
            heater([(i*157,v,-44) for v in (-113,121)],(-i,0,0))
            turn(start,(x,y,896),i*(14+j*56))
    box('Hood',(0,359,1080),(480,871,157),D,20)
    for i in sides:
        plate('Cooling tower',(i*121,0,0),[(-58,1127),(125,1460),(643,1460),(761,1127)],216,A,20,True)
        for j in range(6):
            box('Radiator',(i*231,121+j*81,1252),(34,39,209),S,6)
        start=len(col.objects)
        grille(0,0,0,167,5)
        turn(start,(i*121,709,1270),19.5,'X')

def rack():
    shell(862)
    box('Beam',(0,0,1075),(1530,463,60),D,20)
    badge(-217,867,349,155)
    for i in sides:
        box('Support',(i*426,0,866),(417,418,335),A,32)
        grille(i*430,214,851,277)
        shoe(i*425,-36,585,874,244)
        box('Pad',(i*425,0,274),(405,469,97),W,22)
        box('Plunger',(i*425,0,511),(266,304,435),D,32)
        for j in sides:
            piston((i*425+j*158,0,713),(i*425+j*158,0,301),49)
        box('Knee plate',(i*425,-179,537),(327,102,346),A,19)
        for j in range(3):
            box('Slot',(i*425,-229,469+j*47),(181,12,19),S)
        for j in range(3):
            x=i*(123+j*246)
            box('Guide',(x,0,1199),(238,552,253),A,21)
            cyl('Long rail',(x,-131,1199),84,1463,S,Y,8)
            for y in [-336,329]:
                cyl('Collar',(x,y,1199),104,128,D,Y)
                cyl('Band',(x,y,1199),107,28,B,Y)
            box('Top rail',(x,-589,1276),(63,388,28),W,5)
            mouth(x,-871,1199,96)
            cyl('Breech',(x,578,1199),92,92,W,Y)
            cyl('Rear contact',(x,625,1199),65,15,D,Y)
            lens((x,635,1199),26)
    head(1391,0,706,158,370)

def tripod():
    shell(976)
    cyl('Waist',(0,0,735),332,119,D,Z,15)
    cyl('Bearing',(0,0,772),343,34,B)
    cyl('Crown',(0,0,1202),354,88,S,Z,15)
    head(1327,0,440,206,415)
    for j in range(3):
        start=len(col.objects)
        # Knees occupy the gaps between the three rotary pods.
        pivot((0,-267,747),91,213,1)
        bar('Link',(0,-267,747),(0,-598,499),103,D)
        for i in sides:
            piston((i*78,-267,747),(i*78,-598,499),23)
        pivot((0,-598,499),91,246,1)
        plate('Stilt',(0,0,0),[(-823,56),(-737,431),(-641,531),(-521,487),
                (-554,332),(-686,54)],196,A,14,True)
        for i in sides:
            plate('Rib',(i*98,0,0),[(-777,158),(-716,408),(-615,466),
                    (-581,400),(-636,283)],21,W,5,True)
            bolt((i*111,-660,366),X,19)
        shoe(0,-755,271,327,128)
        turn(start,(0,0,0),60+120*j)
        start=len(col.objects)
        box('Root',(0,-304,990),(275,234,316),D,24)
        box('Rotary housing',(0,-412,995),(358,295,355),A,34)
        cyl('Rotor',(0,-574,995),172,93,D,Y)
        cyl('Rotor face',(0,-627,995),153,54,S,Y)
        for k in range(3):
            a=2*pi*k/3
            x,z=91*sin(a),995+91*cos(a)
            cyl('Tube',(x,-683,z),60,146,W,Y)
            mouth(x,-756,z,58)
        cyl('Spindle',(0,-704,995),29,162,B,Y)
        for i in sides:
            box('Side seat',(i*180,-409,1000),(21,221,185),S,6)
            box('Blank nameplate',(i*192,-409,1000),(15,204,164),A,5)
        box('Optic',(0,-453,1203),(127,178,98),D,16)
        lens((0,-544,1207),28)
        turn(start,(0,0,0),120*j)

def beast():
    shell(952)
    plate('Chest',(0,0,0),[(-205,1114),(-597,862),(-503,655),(-205,771)],403,A,25,True)
    for i in sides:
        box('Plate seat',(i*201,-350,890),(23,195,151),S,7)
        box('Blank nameplate',(i*215,-350,890),(14,176,133),A,6)
    head(875,-632,369,262,347)
    plate('Jaw',(0,0,0),[(-743,869),(-957,794),(-929,708),(-678,699)],248,W,15,True)
    box('Jaw slit',(0,-932,744),(193,33,23),D,6)
    for i in sides:
        x=i*310
        plate('Spine',(i*114,0,0),[(-190,1132),(75,1289),(418,1450),
              (542,1450),(370,1008),(207,1020),(72,1140)],209,A,15,True)
        for j in range(3):
            bar('Spine vent',(i*219,155+j*62,1158+j*17),(i*219,218+j*62,1284+j*17),19,D)
        pivot((x,72,864),133,237,i)
        plate('Thigh',(x,0,0),[(131,988),(-54,982),(-323,562),(-156,443),(147,747)],211,A,22,True)
        pivot((x,-209,518),102,261,i)
        bar('Tendon',(x,-209,518),(x,235,242),108,D)
        piston((x+i*87,-186,515),(x+i*87,224,213),37)
        pivot((x,204,212),86,201,i)
        wheel(x,286,174,182,i)
        plate('Ankle',(x,0,0),[(258,264),(95,278),(-252,123),(-177,35),(228,133)],136,W,15,True)
        for s in sides:
            plate('Toe',(x+s*62,0,0),[(-423,0),(-385,88),(-211,164),
                    (-87,86),(-106,0)],111,A,11,True)
        for j in range(3):
            # Two distinct hinge angles per blade in a static open pose.
            u=i*(384+j*111)
            y=134+j*88
            z=988-j*104
            bar('Blade rack',(i*210,78,z),(u,y,z),95,D)
            pivot((u,y,z),69,106,i)
            ey,ez=547+j*71,1242-j*164
            ty,tz=893-j*36,637-j*114
            for a,b in [((y,z),(ey,ez)),((ey,ez),(ty,tz))]:
                d=V((0,b[0]-a[0],b[1]-a[1])).normalized()
                normal=V((0,-d.z,d.y))
                def point(t,w,dx=0):
                    return V((u+dx,a[0],a[1])).lerp(V((u+dx,b[0],b[1])),t)+normal*w
                tip=b[0]==ty
                contour=[(0,-43),(0,43),(.48,76),(.83,51),(1,0 if tip else 39),(.91,-33),(.32,-46)]
                for label,thick,mat,f in [('Cutting edge',59,S,1.12),('Blade',78,A,1)]:
                    plate(label,(u,0,0),[tuple(point(t,w*f))[1:] for t,w in contour],thick,mat,5,True)
                heater([point(t,w,i*39) for t,w in [(.17,20),(.47,43),(.81,22)]],(-i,0,0))
            pivot((u,ey,ez),62,97,i)
            ring('Switch',(u+i*55,ey,ez),36,7,P,X,240)

for idx,(n,build) in enumerate(zip(heights,(four,bird,rover,rack,tripod,beast))):
    offset=V(((idx-2.5)*2380,0,0))
    col=group(n)
    models[n]=(col,offset)
    build()

def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    bounds=[]
    vertices=[]
    trees=[]
    names=[]
    center=origin+V((0,0,cores[n]))
    closest=999
    for ob in g.objects:
        ev=ob.evaluated_get(graph)
        me=ev.to_mesh()
        pts=[ev.matrix_world@v.co for v in me.vertices]
        vertices.extend(pts)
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
    for members in groups.values():
        if len(members)<len(names)/2: print('Detached',members[:9])
    if len(groups)!=1 or abs(low)>.1 or abs(high-heights[n])>.1 or closest<175:
        failures.append(n)
    points[n]=vertices

points={}
failures=[]
bpy.context.view_layer.update()
for key,(g,origin) in models.items(): verify(key,g,origin)
assert not failures,failures

r.resolution_x,r.resolution_y=1000,1200
views={}
width=0
for key,vertices in points.items():
    for view in ('stand','back'):
        yaw=radians((32 if view=='stand' else 148) if key!='11' else (19 if view=='stand' else 164))
        pitch=radians(16)
        look=V((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
        q=look.to_track_quat('Z','Y')
        inv=q.inverted()
        vv=[inv@v for v in vertices]
        lower=V([min(v[i] for v in vv) for i in range(3)])
        upper=V([max(v[i] for v in vv) for i in range(3)])
        extent=upper-lower
        width=max(width,extent.x,extent.y/1.2)
        views[key,view]=(q,q@((upper+lower)*.5)+look*4000)
cam.data.ortho_scale=math.ceil(width*1.2*1.10)
print('Scale',cam.data.ortho_scale,flush=True)
def frame(key,view):
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    q,cam.location=views[key,view]
    cam.rotation_euler=q.to_euler()
    r.filepath=f'//{key}-{view}.png'

frame('00','stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=40000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=10000
        space.region_3d.view_location=(0,0,750)
        space.region_3d.view_rotation=V((.09,-1,.18)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'check' not in wanted:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'armedA.blend'),compress=True)
    for key,view in views:
        if wanted and key not in wanted: continue
        frame(key,view)
        bpy.ops.render.render(write_still=True)
