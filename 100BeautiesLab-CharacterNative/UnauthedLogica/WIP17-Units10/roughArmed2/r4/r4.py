"""7274 r4. Blender --background --factory-startup --python r4.py [-- sil | proof | check]
Millimetres, front -Y. Studio, palette, primitives and BVH check from roughArmedA/armedA.py.
Studio helpers adapted from roughArmed2/r2. Joint envelopes from Armored/tools-a2/geometry.py.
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
    if not m.use_nodes: m.use_nodes=True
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
    o['assembly']=section
    o.location=offset+V(pos)
    data.materials.append(black if sil else mat)
    if bevel:
        mod=o.modifiers.new('Chamfer','BEVEL')
        mod.width=min(5,bevel)
        mod.segments=1
        mod.harden_normals=True
    return o

def solid(bm,label,p,m,b=0):
    mesh=bpy.data.meshes.new(label)
    bm.to_mesh(mesh)
    bm.free()
    return place(mesh,label,p,m,b)

def box(label,p,size,m=A,b=4):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bmesh.ops.scale(bm,vec=size,verts=list(bm.verts))
    return solid(bm,label,p,m,min(b,min(size)*.38))

X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def cyl(label,p,rad,length,m=D,axis=Z,b=3):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=6 if rad<=7 else (20 if rad<60 else 48 if rad>160 else 32),radius1=rad,radius2=rad,depth=length)
    o=solid(bm,label,p,m,min(b,length*.32))
    o.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
    return o

def bar(label,a,b,width,m=D,depth=None):
    a,b=V(a),V(b)
    o=box(label,(a+b)/2,(width,depth or width,(a-b).length+16),m,width*.18)
    o.rotation_euler=V(Z).rotation_difference(b-a).to_euler()
    return o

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

def turn(start,origin,angle,axis='Z'):
    rot=Matrix.Rotation(radians(angle),3,axis)
    for obj in list(col.objects)[start:]:
        obj.location=offset+V(origin)+rot@(obj.location-offset)
        obj.rotation_euler=(rot@obj.rotation_euler.to_matrix()).to_euler()


from mathutils import Matrix
from mathutils.bvhtree import BVHTree
W=material('Plate',(.61,.655,.66),.34)
K=material('Rubber',(.009,.014,.022),.06)
P=material('Logic',(.32,.103,.66),.23)
H=material('Heat',(.85,.43,.067),.12,1.4)
sides=(-1,1)
models={}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
cache=next(p for p in out.parents if (p/'100BeautiesLab-CharacterNative').is_dir())/'.cache/units10/rough2-r4'
sil='sil' in args
if sil:
    black=material('Silhouette',(0,0,0),0)
    black.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value=1
for m,rough,metal in [(A,.41,0),(W,.48,0),(B,.32,1),(S,.34,1),(K,.72,0),(D,.42,0)]:
    bs=m.node_tree.nodes.get('Principled BSDF').inputs
    bs['Roughness'].default_value=rough
    bs['Metallic'].default_value=metal

def start():
    return len(col.objects)

def cut(w,h,c):
    x,z=w/2,h/2
    return [(-x+c,-z),(x-c,-z),(x,-z+c),(x,z-c),(x-c,z),(-x+c,z),(-x,z-c),(-x,-z+c)]

def panel(label,p,w,d,h,c,m=A,b=4):
    return plate(label,p,cut(w,h,c),d,m,b)

def deck(label,p,w,d,h,c,m=A,b=4):
    ob=plate(label,p,cut(w,d,c),h,m,b)
    ob.rotation_euler.x=pi/2
    return ob


def bolt(p,axis=Y,m=S):
    cyl('Hex pin',p,7,10,m,axis,0)

def pinrow(x,y,z,step,count=2,axis=Y):
    for j in range(count):
        bolt(V((x,y,z))+V(step)*j,axis)

def socket(x,y,z,r):
    cyl('Bezel',(x,y,z),r+9,21,K,Y)
    cyl('Glass rim',(x,y-10,z),r+4,10,S,Y,2)
    cyl('Lens',(x,y-16,z),r,9,T,Y,2)

def link(name,p,q,r,m):
    a,b=V(p),V(q)
    cyl(name,(a+b)/2,r,(a-b).length+4,m,b-a,2 if r>6 else 0)

def piston(a,b,r=19):
    a,b=V(a),V(b)
    link('Ram',a,b,r,S)
    link('Cylinder',a,a.lerp(b,.54),1.48*r,W)
    link('Gland',a.lerp(b,.48),a.lerp(b,.56),1.56*r,B)
    link('Foot collar',a.lerp(b,.81),a.lerp(b,.94),1.37*r,D)

def vent(x,y,z,w,num=3,sign=1):
    panel('Intake',(x,y,z),w,13,num*21+12,8,D,2)
    for j in range(num):
        box('Vane',(x,y+sign*7,z+(j-(num-1)/2)*21),(w-21,13,10),S,2)

def plaque(x,y,z,w,h,f=-1):
    # Unmarked wedge, leave the whole front free.
    panel('Nameplate bed',(x,y,z),w+12,24,h+12,12,D,3)
    plate('Blank wedge',(x,y,z),[(f*10,-h*.5),(f*34,-h*.5),
          (f*34,h*.2),(f*17,h*.5),(f*10,h*.5)],w,A,3,True)

def eyelet(x,y,z):
    # Forged rectangular lift eye, with an open centre.
    panel('Lug foot',(x,y,z),87,41,14,5,W,2)
    for i in sides:
        box('Lug end',(x+i*26,y,z+20),(14,21,39),D,3)
    panel('Lift handle',(x,y,z+40),66,21,14,5,S,2)

def detail_door(z):
    for i in sides:
        box('Door jamb',(i*221,210,z),(25,39,327),D)
        x=i*102
        vent(x,248,z-86,144)
        box('Latch half',(x,250,z+52),(181,18,65),D)
        box('Lock tab',(i*29,261,z+52),(35,13,27),B,2)
        for j in sides:
            box('Hinge seat',(i*219,227,z+j*114),(22,23,51),S)
            cyl('Door hinge',(i*200,240,z+j*114),14,73,S,Z)
            box('Leaf',(i*183,248,z+j*114),(43,13,34),W,2)
            bolt((i*170,256,z+j*114),Y,D)
        pinrow(i*50,247,z+135,(i*70,0,0))
        box('Door reveal',(i*102,247,z+104),(155,3,3),D,0)

def detail_joint(p,r,w):
    for i in sides:
        x,y,z=V(p)+V((i*(w/2+10),0,0))
        cyl('Hub',(x,y,z),r*.53,16,W,X)
        cyl('Spindle',(x+i*9,y,z),r*.273,14,D,X)
        cyl('Key',(x+i*17,y,z),r*.17,9,B,X,2)
        for j in range(3):
            a=j*2*pi/3
            bolt((x+i*8,y+.406*r*cos(a),z+.406*r*sin(a)),X,D)

spec={'05':(955,1500),'06':(815,1460),'14':(952,1450)}
def zone(name='Frame'):
    global section
    section=name

def side(label,x,pts,thick,m=A,b=4):
    return plate(label,(x,0,0),pts,thick,m,b,True)

def joint(p,r,w):
    cyl('Axle',p,r,w,D,X)
    cyl('Bush',p,r*.78,w+18,S,X)
    if not sil: detail_joint(p,r,w)

def shell(z):
    zone()
    for i in sides:
        box('Side sill',(i*213,0,z),(48,400,394),W)
        if i<0 or n!='06':
            box('Cross sill',(0,0,z+i*198),(464,381,30),S)
        panel('Rear door',(i*102,225,z),196,42,355,18,A)
    box('Back seal',(0,192,z),(399,17,373),D)
    if not sil: detail_door(z)
    if n!='06':
        # Front service break, separate from the paired rear doors.
        box('Front jamb',(0,-194,z),(402,21,382),D)
        zone('Hatch')
        panel('Front lid',(0,-225,z),379,19,352,20,D)
        if not sil: service_hinge(z)
    else:
        box('Front bulkhead',(0,-200,z),(402,32,390),D)
        box('Ceiling seal',(0,0,1007),(460,380,17),S)

def helmet(y,z,w,h,d):
    t=start()
    face=-d/2
    plate('Helmet',(0,0,0),[(-w*.394,0),(w*.394,0),(w/2,h*.31),
          (w/2,h*.79),(-w/2,h*.79),(-w/2,h*.31)],d,W,5)
    side('Raked canopy',0,[(-d*.64,h*.726),(-d*.64,h*.87),(-d*.17,h),
         (d*.33,h),(d*.52,h*.86),(d*.52,h*.714)],w+15,A,5)
    for i in sides:
        side('Ear shield',i*(w/2+18),[(-d*.3,h*.2),(d*.27,h*.2),
            (d*.38,h*.36),(d*.38,h*.81),(-d*.22,h*.81),(-d*.34,h*.64)],52,A)
        if n=='05':
            side('Aerial foot',i*112,[(-88,h-18),(-70,h+16),(-18,h+16),(-5,h-14)],54,D)
            plate('Open aerial',(0,-43,h),[(i*101,0),(i*122,0),(i*154,153),
                  (i*18,133),(i*18,99),(i*126,112)],22,S,3)
    if n=='14':
        cyl('Optic drum',(0,face-19,h*.454),134,87,D,Y)
    if not sil: face_detail(w,h,d)
    turn(t,(0,y,z),0)

def bird():
    shell(955)
    panel('Breast',(0,-285,932),375,123,308,45)
    side('Neck forward',0,[(-461,1026),(-393,1165),(-222,1174),(-222,1060)],146,W)
    helmet(-465,928,367,273,354)
    side('Bill',0,[(-633,1032),(-824,941),(-796,896),(-564,925)],190,A)
    zone()
    side('Nape socket',0,[(-206,1141),(-206,1190),(-87,1241),(45,1233),(98,1141)],160,W)
    panel('Wing bridge',(0,145,1190),632,114,91,30,D)
    for i in sides:
        x=i*302
        a,b,c=(x,-35,824),(x,257,523),(x,-27,164)
        joint(a,113,218)
        bar('Femur',a,b,132,D)
        side('Haunch',x,[(-171,886),(6,935),(275,583),(178,510),(-142,738)],182)
        joint(b,85,224)
        bar('Shank',b,c,88,S)
        piston((x+i*64,251,522),(x+i*64,-19,154),26)
        side('Gaiter',x,[(-150,156),(-88,291),(104,387),(137,314),(20,105)],143)
        joint(c,71,202)
        for q in sides:
            u=x+q*70
            deck('Talon sole',(u,-115,23),130,490,46,22,D)
            side('Toe cap',u,[(-360,41),(-360,74),(-248,121),(54,121),(130,76),(130,41)],124)
        deck('Spur',(x,149,22),145,184,44,30,D)
        side('Heel',x,[(57,37),(90,104),(190,104),(241,68),(241,37)],133,W)
        box('Wing rail',(i*277,280,1028),(82,298,110),D)
        for j,(u,v) in enumerate([(715,1501),(960,1162),(912,770)]):
            y,z=186+105*j,1108-80*j
            p=V((i*377,y,z))
            box('Wing pedestal',(i*277,y,z),(91,95,168),W)
            box('Wing fork',(i*331,y+47,z),(165,10,59),S,3)
            cyl('Wing axle',p+V((0,45,0)),24,14,D,Y)
            zone(f'Wing {i} {j}')
            cyl('Journal',p,48,78,W,Y)
            a=V((i*295,y,z))
            b=V((i*u,y,v))
            d=(b-a).normalized()
            h=V((-i*d.z,0,i*d.x))
            def pt(t,s,dep=0):
                return a.lerp(b,t)+s*h+V((0,dep,0))
            def wing(name,pts,depth,m,bevel):
                poly=[pt(t,s) for t,s in pts]
                poly=[(i*max(363,i*r.x),r.z) for r in poly]
                plate(name,(0,y,0),poly,depth,m,bevel)
            wing('Cut edge',[(.1,-47),(.1,49),(.64,76),(1,0),(.79,-71)],48,S,2)
            wing('Heat shield',[(.1,-43),(.1,44),(.63,66),(.934,0),(.76,-48)],71,A,4)
            if not sil: wing_detail(i,p,pt)
            zone()
        if not sil: bird_detail(i,x)

def wheel(i,x,y,r,w,j):
    zone(f'Wheel {i} {j}')
    cyl('Tyre',(x,y,r),r-5,w,K,X,5)
    for radius,ext,m in [(.821,8,S),(.715,17,W),(.466,24,D),(.302,31,A)]:
        cyl('Wheel rim',(x,y,r),r*radius,w+ext,m,X)
    if not sil: wheel_detail(i,x,y,r,w)
    zone()

def rover():
    shell(815)
    deck('Underpan',(0,0,510),700,1675,209,94,D)
    side('Glacis',0,[(-958,540),(-958,709),(-643,936),(-208,975),(-208,558)],626,A,5)
    for i in sides:
        box('Rear rail',(i*278,526,771),(63,645,362),W)
    panel('Engine',(0,582,772),613,577,367,44,W)
    helmet(-431,915,525,283,396)
    for i in sides:
        for j in range(3):
            y=(j-1)*598
            x=i*490
            cyl('Axle',(i*287,y,285),67,156,D,X)
            box('Axle carrier',(i*250,y,380),(116,189,138),S)
            wheel(i,x,y,285,224,j)
            deck('Fender',(i*442,y,636),388,579,119,53)
            cyl('Base',(x,y,734),120,89,D,Z)
            t=start()
            panel('Case',(0,0,0),282,417,244,44,A)
            if sil: cyl('Barrel silhouette',(0,-265,0),91,170,S,Y)
            box('Fin seat',(i*142,6,0),(25,320,145),D)
            for k in range(6):
                box('Stack',(i*157,k*46-109,12),(32,22,85),S)
            if not sil: pod_detail(i,j)
            turn(t,(x,y,896),i*(14+j*56))
    zone('Hatch')
    deck('Deck lid',(0,312,1071),480,990,100,43,D)
    for i in sides:
        side('Cooling tower',i*121,[(-58,1110),(125,1460),(643,1460),(761,1110)],216)
        for j in range(6):
            side('Radiator',i*231,[(96+j*81,1145),(146+j*81,1145),
                 (182+j*81,1376),(132+j*81,1376)],38,S)
    if not sil: rover_detail()
    zone()

def beast():
    shell(952)
    side('Chest',0,[(-218,1114),(-597,862),(-503,655),(-218,771)],403,A)
    helmet(-650,756,414,304,360)
    side('Jaw',0,[(-775,835),(-1041,775),(-1009,694),(-694,693)],247,W)
    zone()
    for i in sides:
        x=i*310
        side('Spine',i*114,[(-190,1132),(75,1289),(418,1450),
              (542,1450),(370,1159),(199,1159),(72,1140)],209)
        joint((x+17*i,72,864),125,237)
        side('Thigh',x,[(131,988),(-54,982),(-323,562),(-156,443),(147,747)],211)
        joint((x,-209,518),102,261)
        bar('Tendon',(x,-209,518),(x,94,335),109,D)
        piston((i*409,-186,515),(i*435,214,222),29)
        wheel(i,x,286,174,137.41,0)
        for q in sides:
            cyl('Split cheek',(x+q*102,204,212),86,14,D,X)
            cyl('Ankle bearing',(x+q*110,204,212),65,11,S,X)
            side('Yoke arm',x+q*101,[(11,154),(-25,271),(114,361),(306,207),(306,138),(218,137)],26,D)
            cyl('Heel axle',(x+q*98,286,174),38,32,D,X)
        side('Ankle',x,[(96,267),(71,294),(-252,123),(-177,35),(59,99)],136,W)
        for s in sides:
            side('Toe',x+s*62,[(-423,0),(-385,88),(-211,164),
                    (-87,86),(-106,0)],111)
        for j in range(3):
            u=i*(384+j*111)
            y,z=134+j*88,988-j*104
            bar('Blade rack',(i*239,86,z),(u-i*30,y-12,z-8),82,D)
            cyl('Clevis',(u,y,z),68,98,D,X)
            ey,ez=547+j*71,1242-j*164
            ty,tz=893-j*36,637-j*114
            for k,(a,b) in enumerate([((y,z),(ey,ez)),((ey,ez),(ty,tz))]):
                zone(f'Fold {i} {j} {k}')
                d=V((0,b[0]-a[0],b[1]-a[1])).normalized()
                h=V((0,-d.z,d.y))
                def pt(t,w,dx=0):
                    return V((u+dx,*a)).lerp(V((u+dx,*b)),t)+h*w
                contour=[(76/(V(b)-V(a)).length,-39),(76/(V(b)-V(a)).length,43),(.48,76),(.79,51),
                         (1,0),(.91,-33),(.32,-46)] if k else [
                         (77/(V(b)-V(a)).length,-41),(77/(V(b)-V(a)).length,43),(.48,76),(1-74/(V(b)-V(a)).length,48),(1-74/(V(b)-V(a)).length,-36),(.32,-46)]
                for label,thick,mat,f in [('Edge',52,S,1.14),('Blade',76,A,1)]:
                    side(label,u,[tuple(pt(t,w*f))[1:] for t,w in contour],thick,mat)
                if not sil: blade_detail(i,k,pt)
            zone()
            cyl('Elbow',(u,ey,ez),62,94,D,X)
        if not sil: beast_detail(i,x)



# Secondary and tertiary parts. Each cluster stays on its carrier.
def service_hinge(z):
    for i in sides:
        x=i*163
        box('Hatch arm',(x,-229,z+174),(19,14,76),W)
        zone()
        box('Hinge mount',(i*123,-188,z+203),(40,49,53),D)
        cyl('Hinge shaft',(i*132,-217,z+224),11,44,S,X)
        zone('Hatch')
        cyl('Hatch eye',(x,-217,z+224),21,27,W,X)
        bolt((i*179,-217,z+224),X,D)

def face_detail(w,h,d):
    y=-d/2
    mid=h*.515
    for i in sides:
        x=i*(w/2+44)
        side('Ear insert',x,[(-d*.25,h*.32),(d*.26,h*.32),
             (d*.26,h*.705),(-d*.2,h*.705),(-d*.25,h*.60)],13,W,3)
        for s in sides:
            box('Ear slot',(x+7*i,d*.015,h*(.51+.071*s)),(8,d*.34,11),D,2)
            bolt((x+7*i,d*.219,h*(.51+.103*s)),X,D)
        box('Canopy joint',(i*w*.336,d*.078,h-.5),(3,d*.47,3),S,0)
        if n=='05':
            box('Aerial brace',(i*112,-43,h+13),(42,52,14),W,2)
            bolt((i*112,-70,h+12),Y,D)
    if n=='14':
        for r,dist,m in [(126,67,W),(114,77,K),(94,88,S),(82,92,D),
                         (71,97,T),(62,102,K),(47,112,S),(39,117,T)]:
            cyl('Monocular',(0,y-dist+7,h*.454),r,21,m,Y,2)
        for i in sides:
            plate('Orbital cheek',(0,y-12,0),[(i*92,13),(i*161,13),(i*201,109),
                 (i*201,228),(i*100,228)],37,A)
            bolt((i*164,y-31,200),Y,D)
        return
    panel('Face recess',(0,y,h*.5),w*.965,36,h*.42,24,D)
    panel('Visor',(0,y-19,mid),w*.92,16,63,11,K,2)
    panel('Brow',(0,y-19,.717*h),w*.959,51,h*.167,11,A,3)
    for i in sides:
        plate('Jaw',(0,y-13,0),[(i*3,6),(i*w*.39,6),
              (i*w*.474,mid-36),(i*3,mid-36)],48,A,3)
        bolt((i*w*.405,y-46,h*.715),Y,D)
    if n=='05':
        socket(0,y-31,mid,23)
    else:
        for j in range(6): socket(71*(j-2.5),y-30,mid,19)
        box('Chin recess',(0,y-37,mid-55),(257,6,11),D,2)
        for i in sides: box('Contact',(i*104,y-40,mid-55),(24,6,8),B,1)

def tag(i,x,y,z,w,h):
    t=start()
    plaque(0,0,0,w,h)
    turn(t,(i*x,y,z),90*i)

def arc(p,r,axis,angle):
    # Open logic mark. A closed solid with a deliberate sector omitted.
    q=V(Z).rotation_difference(V(axis))
    pts=[(rr*cos(radians(j*angle/24+38)),rr*sin(radians(j*angle/24+38)))
         for rr,k in [(r,range(25)),(r-10,range(24,-1,-1))] for j in k]
    ob=plate('Open loop',p,pts,6,P,1)
    ob.rotation_euler=(q@V(Y).rotation_difference(V(Z))).to_euler()

def filament(coords,axis):
    axis=V(axis)
    for a,b in zip(coords,coords[1:]):
        link('Channel',a,b,9,D)
        link('Heat line',a+axis*5,b+axis*5,5,H)
    for p in [coords[0],coords[-1]]:
        cyl('Terminal',p,13,19,B,axis,2)
        cyl('Insulator',p+axis*8,7,7,D,axis,0)

def wing_detail(i,p,pt):
    for s in sides:
        # Both faces clear the 105 mm pitch between wings.
        filament([pt(t,w,s*35) for t,w in
             [(.337,-21),(.713,-23),(.83,0),(.615,36),(.415,29)]],(0,s,0))
        mark=pt(.237,3,s*36)
        cyl('Open contact',mark,33,9,D,Y,2)
        arc(mark+V((0,s*5,0)),26,(0,s,0),275)
        bolt(mark+V((0,s*5,0)),Y,B)
    cyl('Wing lock',p-V((0,39,0)),35,9,D,Y,2)
    cyl('Wing cap',p-V((0,44,0)),26,9,S,Y,2)
    for k in sides: bolt(p+V((0,-49,15*k)),Y,D)

def bird_detail(i,x):
    shin_and_rack(i,x)
    tag(i,237,-56,1051,240,138)
    eyelet(i*171,34,1167)
    vent(i*132,201,1188,177,3)
    box('Latch support',(i*270,313,1020),(47,212,73),S)
    side('Thigh inset',i*394,[(-60,718),(38,832),(194,641),(148,593)],13,W,3)
    for j in range(3):
        bar('Louvre',(i*401,13+21*j,691-12*j),(i*401,65+21*j,753-12*j),10,D,7)
    for y,z in [(12,745),(139,626),(-47,177),(90,323)]:
        bolt((i*(401 if z>400 else 374),y,z),X,D)
    side('Shin ridge',i*373,[(-85,239),(-57,281),(94,360),(96,323)],13,W,2)
    for s in sides:
        u=x+s*70
        panel('Toe bumper',(u,-360,57),97,16,36,8,W,3)
        pinrow(u-29,-368,57,(58,0,0))
    zone('Hatch')
    if i==1:
        vent(0,-347,827,223,3,-1)
        side('Lower bill',0,[(-798,906),(-774,881),(-610,905),(-589,926)],159,D,3)
        for j in sides:
            bolt((j*95,-671,945),X,D)
    zone()


def wheel_detail(i,x,y,r,w):
    face=x+i*(w/2+9)
    if n=='06':
        cyl('Cap',(face+i*9,y,r),r*.19,12,S,X)
        cyl('Drive dog',(face+i*16,y,r),r*.092,9,B,X,2)
    for j in range(8):
        a=pi*j/4
        p=V((face,y+r*.574*sin(a),r+r*.574*cos(a)))
        cyl('Wheel port',p,r*.069,9,D,X,2)
        bolt(p+V((i*3,0,0)),X,W)
    # Tread shoes inset at the crown so the nominal rolling radius is unchanged.
    for j in range(32):
        t=start()
        for q in sides:
            box('Tread block',(q*w*.233,0,r-4),(w*.448,r*.118,8),K,2)
        turn(t,(x,y,r),j*11.25,'X')

def sleeve(name,y,length,r1,r2,m):
    bm=bmesh.new()
    rows=[]
    for r,v in [(r1,y),(r2-2,y),(r2,y+2),(r2,y+length-2),
                (r2-2,y+length),(r1,y+length)]:
        rows.append([bm.verts.new((r*cos(k*pi/20),v,r*sin(k*pi/20))) for k in range(40)])
    for a,b in zip(rows,rows[1:]+rows[:1]):
        for k in range(40): bm.faces.new((a[k-1],a[k],b[k],b[k-1]))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    return solid(bm,name,(0,0,0),m)

def pod_detail(i,j):
    sleeve('Collar',-254,54,89,106,D)
    sleeve('Inverter',-269,35,89,97,P)
    cyl('Seat',(0,-234,0),36,70,D,Y)
    zone(f'Sleeve {i} {j}')
    sleeve('Sleeve',-329,87,46,85,S)
    sleeve('Lip',-337,22,46,77,W)
    sleeve('Socket',-346,14,46,61,D)
    sleeve('Inset',-349,6,49,57,S)
    cyl('Dark well',(0,-262,0),52,6,K,Y,2)
    # The seat belongs to the case. Its end is inside the dark well.
    zone()
    deck('Top shield',(0,3,124),191,362,20,31,W,3)
    panel('Back cover',(0,210,0),241,27,188,35,A)
    vent(0,224,6,169,4)
    for s in sides:
        bolt((s*105,-209,77),Y,D)
        bolt((s*105,-209,-77),Y,D)
        box('Panel seam',(s*141,180,0),(4,3,129),S,0)
        bolt((i*155,6+s*141,43),X,W)
    filament([V((i*155,v,-44)) for v in (-111,119)],(i,0,0))
    cyl('Pivot rim',(0,0,-128),119,31,S,Z)
    cyl('Index',(0,0,-151),123,14,B,Z,2)

def rover_detail():
    for i in sides:
        t=start()
        vent(0,0,0,167,5)
        turn(t,(i*121,705,1276),18.65,'X')
        tower_face(i)
        deck('Top inset',(i*121,361,1451),145,382,18,18,W,3)
        for j in range(4):
            box('Top vent',(i*121,212+j*32,1457.8),(107,15,5),D,2)
        box('Lid bearing',(i*164,791,1037),(29,44,83),S)
        cyl('Lid hinge',(i*162,812,988),27,46,W,X)
        zone()
        box('Rear mount',(i*111,811,957),(45,73,79),D)
        cyl('Hinge shaft',(i*125,812,988),14,42,S,X)
        tag(i,636,-598,635,307,98)
        for j in range(3):
            y=(j-1)*598
            box('Mudguard lip',(i*637,y,597),(18,458,28),W)
            for s in sides:
                bolt((i*637,y+s*206,655),X,D)
                box('Fender reveal',(i*636,y+s*179,643),(5,3,60),S,0)
            if j: 
                t=start()
                vent(0,0,0,241,2)
                turn(t,(i*636,y,647),-90*i)
        panel('Engine cover',(i*148,873,779),284,35,289,31,A)
        vent(i*148,891,771,237,6)
        for s in sides: bolt((i*148+96*s,892,891),Y,D)
        socket(i*254,-969,637,33)
        panel('Lamp base',(i*254,-958,637),110,28,116,21,D)
        side('Slope rail',i*259,[(-901,745),(-882,779),(-643,952),(-620,929)],32,W)
        bolt((i*258,-962,566),Y,D)
        eyelet(i*141,679,954)
        zone('Hatch')
    zone()
    panel('Front frame',(0,-959,637),370,37,121,17,D)
    panel('Inspection cover',(0,-981,637),343,19,93,14,A,3)
    for i in sides: pinrow(i*145,-992,615,(0,0,46))
    t=start()
    panel('Hood insert',(0,0,0),390,21,236,35,W)
    vent(0,-11,48,254,3,-1)
    for i in sides: bolt((i*154,-13,-85),Y,D)
    turn(t,(0,-797,826),-54,'X')

def blade_detail(i,k,pt):
    a,b=pt(0,0),pt(1,0)
    d=(b-a).normalized()
    # Short tongues: bearings remain between the two hinged blade sections.
    link('Root tongue',a+48*d,a+111*d,27,S)
    if not k: link('Tip tongue',b-48*d,b-118*d,26,S)
    for s in sides:
        path=[(.23,13),(.46,37),(.74,17)] if k else [(.27,15),(.47,36),(.72,19)]
        filament([pt(t,w,s*38) for t,w in path],(s,0,0))
        poly=[(.26,-31),(.29,-16),(.62,-12),(.7,-24)]
        side('Edge doubler',a.x+s*38,[tuple(pt(t,w))[1:] for t,w in poly],8,W,2)
    zone()
    cyl('Pivot ring',a+V((i*47,0,0)),52,9,W,X,2)
    cyl('Switch seat',a+V((i*52,0,0)),43,8,D,X,2)
    if k: arc(a+V((i*57,0,0)),36,X,244)
    cyl('Switch pin',a+V((i*57,0,0)),21,8,S,X,2)
    bolt(a+V((i*61,0,0)),X,B)

def beast_detail(i,x):
    zone('Hatch')
    tag(i,201,-350,891,201,135)
    if i==1:
        side('Lower jaw',0,[(-1030,726),(-1008,681),(-780,685),(-732,712)],225,D)
        panel('Snout',(0,-1025,736),226,32,69,15,A)
        box('Jaw split',(0,-1041,734),(169,7,14),D,2)
    zone()
    ridge(i)
    side('Cooling panel',i*220,[(94,1192),(218,1319),(426,1419),(325,1187)],18,W)
    for j in range(4):
        bar('Dorsal grille',(i*230,152+j*52,1212),(i*230,196+j*52,1275+j*21),16,D,11)
    side('Hip plate',i*417,[(-260,631),(-104,867),(7,759),(-149,595)],17,W)
    for j in range(3):
        bar('Intake',(i*426,-181+j*27,682+j*22),(i*426,-136+j*27,639+j*22),10,D,7)
    side('Hock plate',i*415,[(28,240),(95,315),(224,248),(187,160)],21,W)
    cyl('Ankle cap',(i*431,204,212),49,17,W,X)
    cyl('Ankle spindle',(i*441,204,212),28,13,D,X)
    bolt((i*447,204,212),X,B)
    for s in sides:
        u=x+s*62
        side('Claw sole',u,[(-423,0),(-415,22),(-99,22),(-106,0)],116,D,3)
        panel('Toe guard',(u,-398,47),91,21,37,8,W,3)
        pinrow(u-26,-409,48,(52,0,0))
    for j in range(3): box('Toe slot',(i*428,-325+j*25,66),(5,9,47),D,2)


def shin_and_rack(i,x):
    # Separate toe shield and knee band. The fork cap sits behind the blade sweep.
    t=start()
    panel('Shin pad',(0,0,0),121,24,128,21,W,3)
    vent(0,-11,0,91,2,-1)
    for s in sides: bolt((s*40,-13,43),Y,D)
    turn(t,(x,-119,221),-24.7,'X')
    cyl('Knee band',(x,257,523),88,105,W,X,3)
    for s in sides: cyl('Knee seal',(x+54*s,257,523),87,9,S,X,2)
    panel('Rack shield',(i*271,424,1000),93,21,149,16,W)
    for j in (-1,1): bolt((i*271,436,1000+49*j),Y,D)
    for j in range(3):
        p=(i*377,186+105*j+52,1108-80*j)
        cyl('Journal plug',p,24,10,S,Y,2)
        bolt(V(p)+V((0,6,0)),Y,B)

def ridge(i):
    t=start()
    panel('Dorsal hatch',(0,0,0),165,15,244,25,W,3)
    panel('Spine overlay',(0,-9,0),138,10,209,18,A,3)
    for s in sides:
        pinrow(s*47,-15,79,(0,0,-158),2)
    turn(t,(i*114,238,1364),-64.85,'X')
    t=start()
    vent(0,0,0,151,4)
    turn(t,(i*114,461,1312),-30.6,'X')
    t=start()
    panel('Femur guard',(0,0,0),166,18,242,22,W)
    panel('Femur cover',(0,-9,0),144,12,214,21,A)
    pinrow(-46,-17,-77,(92,0,0))
    turn(t,(i*310,-194,766),-32.65,'X')
    cyl('Axle cover',(i*427,286,174),34,19,W,X)
    bolt((i*437,286,174),X,D)

def tower_face(i):
    t=start()
    panel('Intake frame',(0,0,0),161,19,175,22,W)
    vent(0,-11,12,140,4,-1)
    for s in sides: bolt((s*52,-11,-59),Y,D)
    turn(t,(i*121,35,1288),-27.6,'X')


for idx,(n,build) in enumerate(zip(spec,(bird,rover,beast))):
    offset=V(((idx-1)*2550,0,0))
    col=group(n)
    models[n]=(col,offset)
    build()

def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    import numpy as np
    bounds=[]
    assemblies=[]
    shapes=[]
    vertices=[]
    trees=[]
    names=[]
    center=origin+V((0,0,spec[n][0]))
    tris=0
    closest=999
    for ob in g.objects:
        ev=ob.evaluated_get(graph)
        me=ev.to_mesh()
        pts=[ev.matrix_world@v.co for v in me.vertices]
        bm=bmesh.new()
        bm.from_mesh(me)
        if not all(e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True)<=0:
            print('Check shell',ob.name)
            failures.append(ob.name)
        bm.free()
        vertices.extend(pts)
        assemblies.append(ob['assembly'])
        xyz=np.array(pts)
        edges=np.array([e.vertices[:] for e in me.edges])
        unit=xyz[edges[:,0]]-xyz[edges[:,1]]
        unit/=np.maximum(np.linalg.norm(unit,axis=1,keepdims=True),1e-9)
        normals=np.array([ev.matrix_world.to_3x3()@f.normal for f in me.polygons])
        shapes.append((xyz,normals,np.unique(unit.round(5),axis=0)))
        tree=BVHTree.FromPolygons(pts,[list(f.vertices) for f in me.polygons],epsilon=.05)
        tris+=len(me.loop_triangles)
        ev.to_mesh_clear()
        bounds.append([(min(v[j] for v in pts),max(v[j] for v in pts)) for j in range(3)])
        dist=tree.find_nearest(center)[3]
        if dist<180.999: print(ob.name,dist)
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
    # A projected gap on any unit axis bounds the true surface distance from below.
    gaps=set()
    for j,u in enumerate(bounds):
        for k,v in enumerate(bounds[:j]):
            if assemblies[j]==assemblies[k]: continue
            if any(a>d+2 or b<c-2 for (a,b),(c,d) in zip(u,v)): continue
            a,na,ea=shapes[j]
            b,nb,eb=shapes[k]
            def separated(axis):
                axis=axis/np.maximum(np.linalg.norm(axis,axis=1,keepdims=True),1e-9)
                x,y=a@axis.T,b@axis.T
                return (x.min(0)-y.max(0)).max()>=2 or (y.min(0)-x.max(0)).max()>=2
            if separated(np.vstack([na,nb])): continue
            pair=tuple(sorted([names[q][3:].split('.')[0] for q in (j,k)]))
            # Non-convex concentric rings. Use inscribed bore radius, not convex hull.
            if pair==('Seat','Sleeve'):
                assert 46*cos(pi/40)-36>2 and not trees[j].overlap(trees[k])
                continue
            if pair in {('Collar','Sleeve'),('Inverter','Sleeve'),('Dark well','Inverter')}:
                assert 89*cos(pi/40)-85>2 and not trees[j].overlap(trees[k])
                continue
            if not trees[j].overlap(trees[k]) and separated(np.cross(ea[:,None,:],eb).reshape(-1,3)): continue
            gaps.add(pair)
    # Only the bearing and attachment surfaces should meet.
    seats={('Hatch eye','Hinge shaft'),('Journal','Wing axle'),('Axle','Wheel rim'),
           ('Dark well','Seat'),('Hinge shaft','Lid hinge'),('Clevis','Root tongue'),
           ('Elbow','Root tongue'),('Elbow','Tip tongue'),('Heel axle','Wheel rim')}
    print('Joint interfaces',n,sorted(gaps & seats),'review',sorted(gaps-seats),flush=True)
    if gaps-seats: failures.append(n)
    groups={}
    for j,name in enumerate(names): groups.setdefault(root(j),[]).append(name)
    assert tris<=120000
    print('triangles',tris,'components',len(groups),flush=True)
    for members in groups.values():
        if len(members)<len(names)/2: print('Detached',members[:9])
    if len(groups)!=1 or abs(low)>.1 or abs(high-spec[n][1])>2 or closest<180.999:
        failures.append(n)
    points[n]=vertices

points={}
failures=[]
bpy.context.view_layer.update()
for key,(g,origin) in models.items(): verify(key,g,origin)
r.resolution_x,r.resolution_y=1000,1200
views={}
for key,vertices in points.items():
    g,pos=models[key]

    for view in ('stand','back'):
        rear=view=='back'
        yaw,pitch=radians(148 if rear else 32),radians(16)
        look=V((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
        q=look.to_track_quat('Z','Y')
        inv=q.inverted()
        vv=[inv@v for v in vertices]
        bounds=vv
        center=V([(min(v[i] for v in bounds)+max(v[i] for v in bounds))*.5 for i in range(3)])
        scale=2934
        fill=max(max(abs(v[0]-center.x)*1.2,abs(v[1]-center.y)) for v in vv)*2/scale
        print(key,view,'fill',round(fill,3))
        assert fill<1
        views[key,view]=(q,q@center+look*4000,scale)

def frame(key,view):
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    q,cam.location,cam.data.ortho_scale=views[key,view]
    cam.rotation_euler=q.to_euler()
    r.filepath=f'//{key}-{view}.png'

frame('05','stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=40000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=6600
        space.region_3d.view_location=(0,0,750)
        space.region_3d.view_rotation=V((.09,-1,.18)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
test=sil or 'proof' in args
if test:
    cache.mkdir(exist_ok=True,parents=True)
    r.resolution_percentage=42 if sil else 80
    sc.cycles.samples=1 if sil else 5
    sc.cycles.use_denoising=not sil
else:
    assert not failures,failures
    sc.cycles.samples=24
    if 'check' not in args:
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'r4.blend'),compress=True)
if 'check' not in args:
    for key,view in views:
        if sil and view=='back': continue
        if any(k in args for k in models) and key not in args: continue
        frame(key,view)
        if test: r.filepath=str(cache/f'{args[0]}-{key}-{view}.png')
        bpy.ops.render.render(write_still=True)
