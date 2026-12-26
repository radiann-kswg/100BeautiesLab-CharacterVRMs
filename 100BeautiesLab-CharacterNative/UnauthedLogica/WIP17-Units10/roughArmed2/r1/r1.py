"""7274 armed rough 2 / r1. Dimensions in mm, forward -Y.
Blender --background --factory-startup --python r1.py [-- check | silhouette | preview]
Reuses roughArmedC/armedC.py studio, palette, camera, geometry helpers & BVH check.
"""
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
sc.cycles.samples = 32
sc.cycles.max_bounces = 4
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

def material(name,color,metal=0,glow=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if not m.node_tree: m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF').inputs
    bs['Base Color'].default_value=m.diffuse_color
    bs['Metallic'].default_value=metal
    bs['Roughness'].default_value={'Armor':.40,'Rubber':.67,'Frame':.48,'Input':.29,'Steel':.33}.get(name,.37)
    bs['Emission Color'].default_value=m.diffuse_color
    bs['Emission Strength'].default_value=glow
    return m

A=material('Armor',(.83,.805,.735))
D=material('Frame',(.031,.048,.078))
B=material('Input',(.85,.43,.067),0,.13)
S=material('Steel',(.28,.38,.45),1)
T=material('Output',(.016,.64,.72),0,.46)

def place(data,label,pos,mat,bevel=0):
    o=bpy.data.objects.new(str(n)+' '+label,data)
    col.objects.link(o)
    o.location=offset+V(pos)
    data.materials.append(mat)
    if bevel and mode!='silhouette':
        mod=o.modifiers.new('Chamfer','BEVEL')
        mod.width=bevel
        mod.segments=2 if bevel>=3.5 else 1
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
def cyl(label,p,rad,length,m=D,axis=Z,b=2,segments=28):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=segments,radius1=rad,radius2=rad,depth=length)
    o=solid(bm,label,p,m,min(b,length*.32))
    o.rotation_euler=V(axis).to_track_quat('Z','Y').to_euler()
    return o

def bar(label,a,b,width,m=D,depth=None):
    a,b=V(a),V(b)
    o=box(label,(a+b)/2,(width,depth or width,(a-b).length+16),m,4)
    o.rotation_euler=V(Z).rotation_difference(b-a).to_euler()
    return o

from mathutils import Matrix
from mathutils.bvhtree import BVHTree
H=material('Heat',(.85,.43,.067),0,1.15)
W=material('Plate',(.61,.655,.66))
K=material('Rubber',(.009,.014,.022))
sides=(-1,1)
models={}

def plate(name,p,outline,depth,m=A,b=4,side=False):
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

P=material('Logic',(.32,.103,.66),0,.22)
def transform(start,p,angle,axis='Z'):
    rot=Matrix.Rotation(radians(angle),3,axis)
    for ob in list(col.objects)[start:]:
        ob.location=offset+V(p)+rot@(ob.location-offset)
        ob.rotation_euler=(rot@ob.rotation_euler.to_matrix()).to_euler()



args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=args[0] if args else 'final'
assert mode in ('final','silhouette','preview','check')
cache=out.parents[4]/'.cache/units10/rough2-r1'
if mode in ('silhouette','preview'):
    cache.mkdir(exist_ok=True,parents=True)

def slab(label,p,size,m=A,c=24,b=4):
    x,y,z=size
    a,h=x/2,z/2
    c=min(c,a*.8,h*.8)
    return plate(label,p,[(-a+c,-h),(a-c,-h),(a,-h+c),(a,h-c),
                          (a-c,h),(-a+c,h),(-a,h-c),(-a,-h+c)],y,m,b)

def shell(z):
    # Through opening at rear. Each leaf has its own latch.
    for i in sides:
        box('Jamb',(i*213,0,z),(48,420,394))
        box('Sill',(0,0,z+i*198),(464,410,30),S)
        box('Door',(i*100,227,z),(196,30,356))
    box('Bulkhead',(0,-199,z),(404,30,394),D)
    door_trim(z)

def head(f,top,w,depth):
    # Leading lip projects beyond the recessed optical strip.
    a=w/2
    z=top-109
    box('Cranium',(0,f+depth/2+13,z-19),(w-12,depth-12,189),A)
    plate('Roof',(0,f,z),[(-34,34),(-34,78),(62,109),(depth-36,109),
            (depth,76),(depth,34)],w+10,A,5,True)
    for i in sides:
        plate('Temple',(i*(a+8),f,z),[(30,-54),(30,35),(67,63),(depth-59,63),
                  (depth-30,39),(depth-30,-54)],44,W,4,True)
    if n==89:
        for i in sides:
            plate('Horn',(i*(a+13),f+51,z),[(i*x,h) for x,h in
                [(-18,21),(36,21),(87,189),(54,189),(-16,105)]],54,A)
    optics(f,z,a,depth)

def wedge(i,x,y,z,width,d,h):
    outline=[(i*width*u,h*v) for u,v in [(-.5,-.5),(-.5,.02),(.16,.5),(.46,.5),(.5,.41),(.5,-.5)]]
    plate('Shoulder',(i*x,y,z),outline,d,W)
    plate('Blank insignia field',(i*x,y-d/2-6,z),[(u*.98,v*.96) for u,v in outline],21,A)

def foot(x,y,w,l):
    box('Outsole',(x,y,23),(w,l,46),D)
    plate('Shoe',(x,y,0),[(-l/2,37),(-l/2,82),(-l*.25,153),
          (l*.35,153),(l/2,101),(l/2,37)],w-8,A,5,True)
    foot_trim(x,y,w,l)

def wheel(x,y,r,w):
    cyl('Tyre',(x,y,r),r,w,K,X,5,48)
    wheel_trim(x,y,r,w)

def pivot(x,y,z,r,w):
    cyl('Trunnion',(x,y,z),r,w,D,X)
    pivot_trim(x,y,z,r,w)

def adder():
    shell(985)
    slab('Belt',(0,0,751),(586,394,100),D)
    slab('Collar',(0,0,1202),(557,427,66),A)
    cyl('Neck',(0,0,1276),118,92,D)
    head(-184,1540,411,333)
    for z in (880,1072):
        slab('Sum',(0,-256,z),(484,128,186),A,30)
    for i in sides:
        x=i*180
        foot(x,-30,300,472)
        cyl('Ram',(x,-4,392),107,528,S)
        slab('Shin',(x,-10,283),(255,301,304),A,34)
        slab('Slide',(x,0,651),(268,327,233),A)
        pivot(i*332,0,1091,86,222)
        wedge(i,429,0,1190,295,335,230)
        bar('Humerus',(i*448,0,1113),(i*501,-69,769),164,D)
        slab('Sleeve',(i*456,-16,974),(227,239,245),A)
        pivot(i*501,-69,769,101,244)
    bar('Elbow bridge',(-501,-62,769),(-501,-205,769),163,D)
    slab('Forearm breech',(-501,-264,773),(267,232,408),A,49)
    for z in (677,869):
        cyl('Stage',(-501,-484,z),91,254,D,Y)
    # The entire rising left forearm is a powered edge.
    plate('Forearm edge',(569,-290,758),[(i,j) for i,j in
          [(-124,-50),(80,-69),(256,476),(204,718),(51,552)]],137,S)
    adder_trim()

def memory():
    shell(1000)
    shut=n==189
    slab('Matrix housing',(0,-283,960),(697,198,634),A,47)
    slab('Matrix',(0,-381,960),(618,48,590),D)
    slab('Backspan',(0,0,1274),(644,414,139),A)
    slab('Transom',(0,0,698),(611,397,189),D)
    head(-394,1540 if shut else 1460,471,438)
    slab('Chin bed',(0,-283,1296),(429,186,76),W)
    for i in sides:
        plate('Cheek',(i*361,0,0),[(-365,721),(-365,1156),(-174,1303),
                (173,1303),(219,1194),(219,861),(-54,721)],123,A,5,True)
        wedge(i,359,-103,1205,212,270,211)
        for t in sides:
            a=(i*231,t*131,678)
            x=i*((451 if t<0 else 550) if shut else (477 if t<0 else 561))
            y=t*(392 if shut else 361)
            b=(x,y,413)
            pivot(*a,78,184)
            bar('Diagonal',a,b,126)
            pivot(*b,76,207)
            if shut:
                for j in sides: wheel(x+j*104,y,148,120)
                box('Fork',(x,y,273),(48,163,280),S)
                cyl('Spindle',(x,y,148),45,229,D,X)
            else:
                cyl('Ankle',(x,y,159),76,65,S)
                slab('Calf',(x,y,299),(187,201,256))
                foot(x,y,241,328)
                plate('Toe edge',(x,y,0),[(t*v,h) for v,h in
                    [(68,48),(70,144),(153,194),(376,22),(166,37)]],144,S,4,True)
            leg_trim(i,t,x,y,a,b,shut)
    matrix_trim(shut)

def fifo():
    shell(959)
    slab('Hips',(0,0,706),(515,401,124),W)
    for i in sides:
        x=i*166
        pivot(x,0,640,89,207)
        bar('Thigh',(x,0,640),(x,-225,364),129,D)
        pivot(x,-225,364,86,224)
        slab('Leg',(x,-218,248),(188,203,228))
        foot(x,-272,255,429)
        bar('Trailing fork',(x,101,670),(x,443,218),76,S)
        pivot(x,443,218,59,72)
        wedge(i,308,-75,1014,143,335,335)
    wheel(0,443,218,200)
    cyl('Axle',(0,443,218),66,380,D,X)
    plate('Magazine support',(0,0,0),[(-400,1169),(352,1177),
                (352,1331),(155,1460),(-211,1460),(-400,1310)],538,D,5,True)
    slab('Apron',(0,-282,858),(517,197,207))
    slab('Outlet',(0,-397,1245),(576,290,169),A)
    head(-489,1167,400,277)
    path=[(364,1206),(364,1342),(194,1504),(-228,1504),(-445,1332),(-445,1265)]
    for k in range(-2,3):
        x=k*102
        for (y,z),(v,h) in zip(path,path[1:]):
            bar('Lane',(x,y,z),(x,v,h),88,D,65)
    fifo_trim(path)

def parity():
    shell(816)
    slab('Matrix housing',(0,-280,817),(543,192,524),A,45)
    slab('Matrix',(0,-370,817),(461,54,455),D)
    slab('Canopy',(0,0,1061),(559,407,123),A)
    head(-364,1289,420,341)
    slab('Keel',(0,0,546),(553,413,161),D)
    for i in sides:
        wedge(i,358,-99,942,211,201,194)
        bar('Heat spreader',(i*201,57,797),(i*522,57,859),130,D,157)
        for j in range(4):
            start=len(col.objects)
            length=(636,580,485,405)[j]
            plate('Radiator',(0,0,0),[(-45,0),(45,0),(47,length-40),(9,length),
                            (-46,length)],167,A)
            fin_trim(length,i,j)
            transform(start,(i*(285+76*j),67,839),i*(12+13*j),'Y')
    for a in (-61,61,180):
        start=len(col.objects)
        bar('Spoke',(0,-141,546),(0,-489,355),152,W)
        cyl('Lift ring',(0,-475,131),190,142,D,Z,4,48)
        slab('Nacelle',(0,-475,298),(422,336,238),A,63)
        hover_trim()
        transform(start,(0,0,0),a)
    parity_trim()

spec={82:(adder,985,1540),89:(memory,1000,1540),189:(memory,1000,1540),
      225:(fifo,959,1550),280:(parity,816,1470)}


# Mechanical details. Small fasteners and contact arcs are separate closed solids.
def screw(p,axis=Y):
    cyl('Socket',p,7,6,D,axis,0,12)
    cyl('Hex',p,5.5,9,W,axis,.6,6)

def arc(label,p,r,thick,depth,m,gap=0,axis=Y,steps=28):
    # Annulus around Y by default, sectors terminate at bottom.
    bm=bmesh.new()
    loops=[]
    count=steps+1 if gap else steps
    for j in range(count):
        a=radians(gap/2+(360-gap)*j/steps)
        loops.append([bm.verts.new((v*sin(a),u,-v*cos(a))) for v,u in
                      [(r,-depth/2),(r,depth/2),(r-thick,depth/2),(r-thick,-depth/2)]])
    for j in range(steps):
        l,h=loops[j],loops[(j+1)%count]
        for k in range(4):
            bm.faces.new([l[k-1],l[k],h[k],h[k-1]])
    if gap:
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    ob=solid(bm,label,p,m,0)
    ob.rotation_euler=V(Y).rotation_difference(V(axis)).to_euler()

def vents(p,width,side=False,count=3):
    x,y,z=p
    for k in range(count):
        box('Cooling slot',(x,y,z+15*k),(6,width,6) if side else (width,6,6),D,2)

def lamp(x,y,z,rad,m=T):
    cyl('Lens seat',(x,y,z),rad+6,12,D,Y)
    cyl('Lens',(x,y,z),rad,18,m,Y)

def piston(a,b,r):
    a,b=V(a),V(b)
    rod('Chrome',a,b,r*.61,S)
    rod('Jacket',a,a.lerp(b,.54),r,A)
    rod('Gland',a.lerp(b,.51),a.lerp(b,.59),r+1,B)
    rod('Socket',a.lerp(b,.9),b,r,D)

def door_trim(z):
    for i in sides:
        x=i*100
        slab('Toggle',(i*87,249,z+49),(171,25,64),D,10)
        box('Catch',(i*26,263,z+49),(19,7,35),S,2)
        vents((x,242,z-121),107,False,4)
        for j in sides:
            screw((i*164,242,z+151*j))
            box('Hinge bracket',(i*216,211,z+104*j+16),(26,44,24),S,2)
            cyl('Hinge pin',(i*200,233,z+104*j),11,72,S,Z)
            for k in sides:
                box('Knuckle',(i*(200+13*k),229,z+104*j+16*k),(25,23,26),W,3)
        # Raised grab handle, tied back to the leaf.
        for k in sides:
            box('Foot',(x+k*42,251,z+127),(14,21,17),S,2)
        box('Lift handle',(x,262,z+127),(97,12,13),S,2)

def optics(f,z,a,d):
    slab('Visor frame',(0,f+7,z+1),(2*a-7,47,79),S,16)
    slab('Dark band',(0,f-14,z+1),(2*a-17,16,57),K,9,2)
    for i in sides:
        jaw=127 if n==225 else a-36
        plate('Split mask',(0,f,z),[(i*x,h) for x,h in
              [(1.5,-105),(jaw,-105),(a-6,-56),(a-6,-32),(1.5,-32)]],39,A)
        box('Cheek guard',(i*(a-3),f+13,z+1),(22,84,75),A)
        for h in (-15,12):
            box('Ear groove',(i*(a+30),f+d/2+6,z+h),(7,d*.43,10),D,2)
        screw((i*(a-33),f-20,z-48))
        box('Roof joint',(i*(a-29),f+d*.48,z+108.5),(3,d*.48,1.6),S,0)
        for k in sides: screw((i*(a+30),f+d/2+k*(d*.5-62),z-31),X)
        box('Rear seam',(i*(a-38),f+d+7,z-39),(3,5,100),S,0)
        vents((i*a*.48,f+d+7,z-67),a*.56,False,2)
    box('Chin joint',(0,f-7,z-68),(9,21,78),D,2)
    eyes={82:[0],89:[-68,68],189:[-121,-41,41,121],225:[0],280:[-92,0,92]}[n]
    for x in eyes:
        lamp(x,f-24,z,19 if len(eyes)>1 else 22,H if n==89 and x<0 else T)
    if n in (82,225):
        slab('Aux bezel',(0,f-22,z-53),(67,14,22),D,5,2)
        box('Aux lamp',(0,f-29,z-53),(47,7,9),T,2)
    if n==225:
        plate('Brow extension',(0,f,z),[(-76,37),(-76,59),(-8,82),(7,37)],2*a+10,A,3,True)
    if n==89:
        for i in sides:
            plate('Horn insert',(i*(a+13),f+23,z),[(i*x,h) for x,h in
              [(10,62),(29,62),(72,172),(56,168)]],8,S,2)

def pivot_trim(x,y,z,r,w):
    i=1 if x>0 else -1
    for dr,dx,m in [(.76,2,S),(.54,8,W),(.27,12,D)]:
        cyl('Bearing',(x+i*(w/2+dx),y,z),r*dr,12,m,X)
    screw((x+i*(w/2+18),y,z),X)

def foot_trim(x,y,w,l):
    box('Sole seam',(x,y-l/2,39),(w-16,12,12),S,2)
    for i in sides:
        box('Toe split',(x+i*.21*w,y-l/2,62),(3,6,40),D,0)
        box('Heel stop',(x+i*(w/2-9),y+l*.25,79),(23,l*.28,89),W,3)
        screw((x+i*(w/2+1),y+l*.29,92),X)

def wheel_trim(x,y,r,w):
    for i in sides:
        for frac,dx,m in [(.82,0,D),(.68,5,W),(.45,9,S),(.28,12,D)]:
            cyl('Hub',(x+i*(w/2+dx),y,r),r*frac,10,m,X)
        for k in range(6):
            a=k*pi/3
            screw((x+i*(w/2+10),y+r*.56*cos(a),r+r*.56*sin(a)),X)
    for j in range(24):
        a=j*pi/12
        o=box('Tread',(x,(r-2)*sin(a)+y,r-(r-2)*cos(a)),(w-9,r*.154,4),D,0)
        o.rotation_euler.x=a

def port(x,y,z,r,open_end=False):
    # Interface at y. Lip projects 53 mm.
    cyl('Breech',(x,y-7,z),r,24,S,Y)
    cyl('Well',(x,y-19,z),r*.86,7,K,Y,1)
    arc('Muzzle',(x,y-32,z),r*.92,r*.26,36,D)
    arc('Contact',(x,y-48,z),r*.88,r*.13,10,H if open_end else B,76 if open_end else 0)
    arc('Bore liner',(x,y-27,z),r*.65,r*.08,20,S)

def adder_trim():
    for i in sides:
        x=180*i
        for j in sides:
            screw((i*456+j*77,-136,1051))
        box('Shoulder joint',(i*446,-136,1021),(194,4,3),S,0)
        box('Shoe strap',(x,-99,145),(208,74,23),W)
        box('Sleeve seam',(x,-164,705),(198,5,3),S,0)
        for z,r,h,m in [(439,122,32,D),(465,111,23,B),(527,116,20,D)]:
            cyl('Lift collar',(x,-4,z),r,h,m)
        slab('Shin cap',(x,-165,282),(226,31,292),A,36)
        for j in sides:
            box('Runner',(x+89*j,-183,277),(13,10,206),S,2)
            for t in sides: screw((x+89*j,-188,277+99*t))
        vents((x,-164,622),149)
        piston((x,124,701),(x,152,144),33)
        slab('Heel bracket',(x,132,188),(112,98,95),W)
        vents((i*458,-136,934),138)
        vents((i*577,4,1154),182,True)
        for j in sides: screw((i*577,127*j,1208),X)
        box('Riser',(i*250,-99,977),(40,195,347),W)
    for z in (880,1072):
        slab('Register',(0,-320,z),(375,22,86),D,15)
        for i in sides:
            box('Input',(i*108,-332,z),(98,9,39),B,2)
            screw((i*204,-320,z))
        lamp(0,-332,z,21)
    # Visible right-side carry between stages.
    for z in (677,869):
        cyl('Stage sleeve',(-501,-471,z),96,133,W,Y)
        cyl('Lock ring',(-501,-546,z),94,27,S,Y)
        port(-501,-610,z,89)
        box('Coupling',(-610,-426,z),(81,94,86),D)
        cyl('Terminal',(-653,-426,z),33,39,S,X)
        rod('Carry elbow',(-668,-426,z),(-702,-426,z),15,B)
    rod('Carry',(-701,-426,668),(-701,-426,878),15,B)
    slab('Service lid',(-501,-379,773),(230,18,367),W,36)
    for j in sides:
        screw((-635,-173,770+j*146),X)
        vents((-635,-237,753+99*j),144,True)
    # Left arm housing continues into blade, no grip.
    bar('Elbow spar',(501,-69,769),(554,-283,767),146,D)
    slab('Blade heel',(548,-279,774),(234,211,174),A)
    plate('Blade spine',(569,-290,758),[(-94,0),(57,0),(221,475),(193,654),(78,543)],152,A)
    for i in sides:
        y=-290+i*77
        path=[(552,y,853),(683,y,1267),(749,y,1350),(745,y,1235),(651,y,853)]
        for a,b in zip(path,path[1:]):
            rod('Channel',a,b,11,D)
            rod('Heater',V(a)+V((0,i*6,0)),V(b)+V((0,i*6,0)),6,H)
        for x in (552,651):
            cyl('Terminal',(x,y,851),13,26,B,Y)
    vents((548,-385,752),117)

def leg_trim(i,t,x,y,a,b,shut):
    offset_arm=V((i*81,0,18))
    piston(V(a)+offset_arm,V(b)+offset_arm,37)
    p=V(a).lerp(V(b),.26)
    q=V(a).lerp(V(b),.74)
    bar('Strut sleeve',p,q,142,A,140)
    if shut:
        slab('Keeper',(x,y,374),(203,202,116),A,23)
        slab('Gate seat',(x,y+t*98,374),(164,16,62),D,10)
        box('Foot gate',(x,y+t*108,374),(129,15,28),W,3)
        box('Contact',(x,y+t*116,371),(102,5,8),B,0)
    else:
        cyl('Foot bearing',(x,y+t*99,290),68,21,D,Y)
        arc('Open end',(x,y+t*111,290),51,12,13,H,76)
        # Heat strips follow the sloped bevel as well as both cheeks.
        for j in sides:
            u=(x+43*j,y+t*167,184)
            v=(x+43*j,y+t*340,51)
            rod('Toe channel',u,v,12,D)
            rod('Heat trace',V(u)+V((0,t*5,6)),V(v)+V((0,t*5,6)),6,H)
            for h in (u,v): cyl('Toe stud',h,10,25,B,(0,t*.77,1))
            xx=x+72*j
            p=(xx,y+t*119,115)
            q=(xx,y+t*155,154)
            h=(xx,y+t*303,45)
            for u,v in ((p,q),(q,h)):
                rod('Conduit',u,v,10,D)
                rod('Heater',V(u)+V((j*7,0,0)),V(v)+V((j*7,0,0)),6,H)
            for u in (p,h): cyl('Power plug',u,11,26,B,X)

def matrix_trim(shut):
    # Louver pivots clear the 53 mm lip. Three angular positions illustrated.
    for j in range(4):
        z=750+j*140
        for k in range(4): port(140*k-210,-404,z,57,not shut)
        if shut:
            y=-530
            start=len(col.objects)
            slab('Shutter',(0,0,0),(566,26,112),A,15)
            box('Insulated edge',(0,-14,-43),(518,10,16),D,2)
            box('Gate contact',(0,-20,-43),(458,6,8),B,2)
            for i in sides:
                screw((i*253,-13,27))
            transform(start,(0,y,z),(0,38,77,38)[j],'X')
            cyl('Shutter shaft',(0,y,z),12,653,S,X)
            for i in sides:
                cyl('Journal',(i*319,y,z),26,32,D,X)
                screw((i*335,y,z),X)
    for i in sides:
        if shut:
            plate('Shutter track',(i*309,0,0),[(-565,739),(-565,1183),(-490,1241),
                      (-352,1241),(-352,681),(-490,681)],42,W,4,True)
            box('Guide',(i*309,-566,961),(16,8,414),D,2)
        else:
            box('Contact rail',(i*298,-405,960),(19,19,474),S,3)
            for h in (748,1172): screw((i*298,-414,h))
        plate('Access panel',(i*423,0,0),[(-294,853),(-294,1036),
                (84,1036),(148,979),(148,853)],25,W,3,True)
        vents((i*436,-59,899),196,True,4)
        for y in (-266,119): screw((436*i,y,881),X)
        for y in (-314,-262):
            box('Cheek split',(i*422,y,1103),(6,3,105),S,0)
        slab('Backplate',(i*302,206,1046),(126,33,339),A,12)
        vents((i*302,223,924),80,False,5)
        box('Upper rail',(i*180,198,1289),(226,46,67),W)
        vents((i*180,221,1274),154)

def fifo_trim(path):
    # The five lanes pass above the entire door opening.
    for k in range(-2,3):
        x=k*102
        for (y,z),(v,h) in zip(path,path[1:]):
            a,b=V((x,y,z)),V((x,v,h))
            run=(b-a).length
            count=round(run/76)
            for j in range(count):
                p=a.lerp(b,(j+.5)/count)
                start=len(col.objects)
                box('Carrier',(0,25,0),(93,26,run/count-6),S,3)
                box('Feed link',(0,39,0),(79,12,run/count-12),B,2)
                box('Link rebate',(0,45,-run/count*.23),(52,2,3),D,0)
                transform(start,p,-math.degrees(math.atan2(v-y,h-z)),'X')
        port(x,-558,1245,45)
    slab('Outlet strip',(0,-543,1245),(550,34,143),D,24)
    slab('Entry',(0,339,1197),(528,76,57),W,14)
    slab('IR housing',(0,372,1183),(192,88,69),D,19)
    lamp(0,417,1182,21,H)
    slab('Return',(0,-389,842),(435,53,94),D,17)
    lamp(0,-413,842,24)
    for i in sides:
        box('Upper web',(i*278,0,1139),(65,402,182),S)
        plate('Magazine cheek',(i*275,0,0),[(-387,1264),(-387,1308),(-199,1459),
                (140,1459),(298,1318),(298,1215),(-241,1215)],36,A,4,True)
        vents((i*293,12,1312),192,True,4)
        for y in (-226,221): screw((i*293,y,1270),X)
        box('Sponson',(i*289,24,945),(124,335,348),W)
        vents((i*380,-67,924),133,True)
        piston((i*244,0,640),(i*244,-225,364),36)
        bar('Fork guard',(i*166,130,639),(i*166,311,402),85,A,83)
        vents((i*166,-320,215),113)
        box('Runner',(i*195,-416,843),(30,11,35),B)
        box('Hip seam',(i*166,-321,296),(163,6,3),D,0)
        for k in sides: screw((i*166+k*74,-320,190))
        box('Cheek seam',(i*380,-75,999),(5,204,3),S,0)

def fin_trim(length,i,j):
    for t in sides:
        mid=length*.53
        slab('Fin channel',(0,t*84,mid),(63,12,length-141),D,15,2)
        for k in sides:
            box('Heat pipe',(k*15,t*91,mid),(9,6,length-179),H,2)
        screw((0,t*84,length-39))
    box('Root',(0,0,49),(99,182,112),S)
    cyl('Clevis',(0,0,53),31,198,D,Y)
    screw((0,-99,53))

def hover_trim():
    arc('Lift light',(0,-475,130),195,12,23,T,axis=Z,steps=48)
    cyl('Skirt',(0,-475,172),206,35,S,Z,4,48)
    slab('Throat',(0,-502,408),(368,239,66),W,23)
    for k in (-1,0,1):
        x=k*104
        cyl('Intake',(x,-551,457),46,84,D,Z)
        cyl('Inlet',(x,-551,499),39,9,K)
        arc('Lip',(x,-551,503),42,7,11,B,axis=Z)
    for i in sides:
        box('Side joint',(i*211,-479,245),(5,311,3),S,0)
        for y in (-577,-389): screw((i*211,y,341),X)
    slab('Service cover',(0,-645,293),(252,17,173),A,25)
    vents((0,-654,247),147,False,4)
    for i in sides:
        screw((i*99,-654,348))

def parity_trim():
    for i in sides:
        lamp(i*360,-210,911,30,T if i<0 else P)
        box('Collector',(i*309,129,839),(146,199,165),W)
        piston((i*207,176,707),(i*497,144,879),31)
        for j in sides:
            screw((i*241,-376,817+189*j))
    for j in range(-1,2):
        for k in range(-1,2): port(j*143,-397,817+k*143,61)

for idx,(n,(build,zc,height)) in enumerate(spec.items()):
    offset=V(((idx-2)*2200,0,0))
    col=group(str(n))
    models[n]=(col,offset)
    col['Core center mm']=[0,0,zc]
    build()


def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    tris=0
    bounds=[]
    trees=[]
    names=[]
    center=origin+V((0,0,spec[n][1]))
    closest=999
    for ob in g.objects:
        ev=ob.evaluated_get(graph)
        me=ev.to_mesh()
        tris+=len(me.loop_triangles)
        pts=[ev.matrix_world@v.co for v in me.vertices]
        tree=BVHTree.FromPolygons(pts,[list(f.vertices) for f in me.polygons],epsilon=.05)
        ev.to_mesh_clear()
        bounds.append([(min(v[j] for v in pts),max(v[j] for v in pts)) for j in range(3)])
        dist=tree.find_nearest(center)[3]
        if dist<180.999: print(ob.name,dist)
        closest=min(closest,dist)
        trees.append(tree)
        names.append(ob.name)
    low=min(b[2][0] for b in bounds)
    high=max(b[2][1] for b in bounds)
    g['Triangles']=tris
    g['Free radius mm']=closest
    print(n,'Triangles',tris,'Z',low,high,'core clearance radius',closest,flush=True)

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
    return (abs(low-(60 if n==280 else 0))<.1 and abs(high-spec[n][2])<=2
            and closest>=180.999 and tris<=120000 and len(groups)==1)

bpy.context.view_layer.update()
if mode!='silhouette':
    assert all([verify(key,g,origin) for key,(g,origin) in models.items()])

def frame(key,view):
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    r.resolution_x,r.resolution_y=1000,1200
    yaw,pitch=(28,15) if view=='stand' else (146,16)
    if key in (89,189,225) and view=='stand': yaw,pitch=19,12
    if key==82 and view=='stand': yaw=-26
    if key==89 and view=='stand': yaw,pitch=26,16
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

if mode=='final':
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'r1.blend'),compress=True)
elif mode=='silhouette':
    black=bpy.data.materials.new('Outline')
    if not black.node_tree: black.use_nodes=True
    nodes=black.node_tree.nodes
    ink=nodes.new('ShaderNodeEmission')
    ink.inputs[0].default_value=(0,0,0,1)
    black.node_tree.links.new(ink.outputs[0],nodes.get('Material Output').inputs[0])
    bpy.context.view_layer.material_override=black
    sc.cycles.use_denoising=False
    sc.cycles.samples=2
    r.resolution_percentage=30
elif mode=='preview':
    r.resolution_percentage=55
    sc.cycles.samples=6

if mode!='check':
    for key in models:
        for view in (['stand'] if mode=='silhouette' else ['stand','back']):
            frame(key,view)
            if mode!='final': r.filepath=str(cache/f'{key}-{mode}-{view}.png')
            bpy.ops.render.render(write_still=True)
