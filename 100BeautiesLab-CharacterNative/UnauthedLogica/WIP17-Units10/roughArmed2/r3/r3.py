"""7274 / armed studies r3. mm, front -Y.
Blender --background --factory-startup --python r3.py [-- silhouette | preview | check]
Studio, palette, primitives, camera and BVH test adapted from roughArmedB/armedB.py.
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

def material(name,color,metal=.18,glow=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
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
        mod.width=min(bevel,4)
        mod.segments=1 if bevel<2.5 else 2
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
    bmesh.ops.create_cone(bm,cap_ends=True,segments=48 if rad>=130 else 24,radius1=rad,radius2=rad,depth=length)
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
    data.bevel_resolution=1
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

def bolt(p,axis=Y,r=6):
    cyl('Seat',p,r*1.55,5,D,axis,1)
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=r,radius2=r,depth=10)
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
        box('Side',(i*213,0,z),(48,394,394),A,22)
        box('Panel',(0,192 if i>0 else -199,z),(400,18 if i>0 else 30,394),D,4)
        box('Cap',(0,0,z+i*196),(464,410,30),S,12)
        box('Rear plate',(i*102,225,z),(196,42,355),A,15)
        for dz in (-145,145): bolt((i*165,246,z+dz))
        for j in range(4):
            box('Cooling slot',(i*104,246,z-104+j*25),(114,10,12),S,4)
    box('Rear crossbar',(0,252,z+59),(355,28,90),D,4)

P=material('Logic',(.32,.103,.66),.23)
def transform(start,p,angle,axis='Z'):
    rot=Matrix.Rotation(radians(angle),3,axis)
    for ob in list(col.objects)[start:]:
        ob.location=offset+V(p)+rot@(ob.location-offset)
        ob.rotation_euler=(rot@ob.rotation_euler.to_matrix()).to_euler()

def hydraulic(a,b,r):
    a,b=V(a),V(b)
    rod('Piston',a,b,r*.61,S)
    rod('Sleeve',a,a.lerp(b,.57),r,A)
    rod('Seal',a.lerp(b,.51),a.lerp(b,.59),r*1.04,B)


cache = out.parents[4]/'.cache/units10/rough2-r3'
mode = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'final'
assert mode in ('silhouette','preview','check','final')
if mode != 'final': cache.mkdir(exist_ok=True,parents=True)
for mat,rough,metal in [(A,.32,0),(D,.45,0),(W,.38,0),(S,.32,.86),(B,.29,.92),(K,.63,0)]:
    bs=mat.node_tree.nodes.get('Principled BSDF').inputs
    bs['Roughness'].default_value=rough
    bs['Metallic'].default_value=metal
orange=material('Amber eye',(.85,.43,.067),0,.85)

def deck(label,p,outline,layers,m=A,b=4):
    # successive flat cross sections: height, width and length factors, rake
    bm=bmesh.new()
    prev=None
    for z,sx,sy,dy in layers:
        row=[bm.verts.new((x*sx,y*sy+dy,z)) for x,y in outline]
        if prev:
            for j in range(len(row)):
                bm.faces.new([prev[j-1],prev[j],row[j],row[j-1]])
        else: bm.faces.new(row)
        prev=row
    bm.faces.new(row)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    return solid(bm,label,p,m,b)

def cut(w,h,c):
    x,y=w/2,h/2
    return [(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]

def panel(name,p,w,h,d,c,m=A,b=3):
    return plate(name,p,cut(w,h,c),d,m,b)

def joint(x,y,z,r,w):
    cyl('Trunnion',(x,y,z),r,w,D,X)
    cyl('Thrust plate',(x,y,z),r*.77,w+12,S,X)
    cyl('Lock',(x,y,z),r*.45,w+22,W,X)

def face(z,y,w):
    # center of a deeply recessed helmet. A pitched roof, two cheeks and a split jaw.
    start=len(col.objects)
    k=w/400
    chin=114 if n==30 else 151
    profile=[(-191,96),(191,96),(191,-53),(chin,-132),(-chin,-132),(-191,-53)]
    plate('Helmet',(0,0,0),profile,258,W)
    plate('Mask well',(0,-132,0),[(x*.93,h*.95) for x,h in profile],25,D)
    lip=208 if n==30 else 183
    plate('Roof',(0,0,0),[(-lip,54),(-lip,83),(-66,142),(103,142),(145,97),(145,58)],401,A,4,True)
    for i in sides:
        plate('Jaw',(0,-150,0),[(i*x,h) for x,h in [(2,-20),(175,-20),(175,-52),(chin,-128),(2,-128)]],29,A,3)
        plate('Cheek',(i*184,0,0),[(-182,68),(-164,-45),(-119,-76),(123,-58),(125,84)],34,A,4,True)
        plate('Ear',(i*211,0,0),[(-98,47),(-71,-71),(99,-71),(112,61),(-65,80)],37,W,4,True)
    panel('Horizontal sight',(0,-146,16),360,67,19,10,K)
    count={20:1,27:3,30:1,112:2,273:4}[n]
    for j in range(count):
        lens(((j-(count-1)/2)*79,-157,16),21 if count<3 else 17,Y,orange if n==112 and not j else T)
    if n==112:
        for i in sides:
            plate('Fin',(0,8,0),[(i*x,h) for x,h in [(160,40),(201,47),(244,317),(202,270),(169,127)]],70,A,3)
    for i in sides:
        for h in (-21,19):
            box('Ear slot',(i*230,6,h),(6,124,11),D,2)
        box('Brow seam',(i*92,-lip,67),(161,5,3),S,1)
    panel('Signal seat',(0,-165,-68),89,26,10,6,D)
    panel('Logic',(0,-171,-68),61,13,7,4,P,2)
    if n==30: panel('Pilot',(0,-168,-34),31,10,10,3,T,2)
    for ob in list(col.objects)[start:]:
        ob.location=offset+V((0,y,z))+(ob.location-offset)*k
        for v in ob.data.vertices: v.co*=k

def plaque(i,x,y,z,w=274,h=156):
    shape=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(w*.12,h/2),(-w/2,h*.12)]
    for dy,scale,m in [(0,1,S),(-15,.95,A)]:
        plate('Blank ID',(i*x,y+dy,z),[(u*i*scale,v*scale) for u,v in shape],20,m,3)

def twin():
    shell(940)
    panel('Bridge',(0,-233,990),762,281,68,40,D)
    face(1045,-325,407)
    for i in sides:
        x=i*447
        for z in (840,1070):
            cyl('Bridge',(i*299,0,z),84,189,D,X)
            cyl('Clamp',(i*269,0,z),88,24,B,X)
        panel('Hull',(x,0,996),308,733,450,64,D)
        plate('Tower',(x,0,0),[(-284,1018),(-284,1382),(-114,1500),(177,1500),
              (260,1417),(260,915),(127,858)],320,A,4,True)
        plaque(i,447,-290,1271,318,207)
        cyl('Leg',(x,22,482),105,425,D)
        cyl('Cuff',(x,22,531),123,153,W)
        joint(x,22,333,93,292)
        plate('Shoe',(x,0,0),[(-405,40),(-376,181),(-99,313),(212,313),
              (316,167),(316,40)],318,A,4,True)
        box('Sole',(x,-46,34),(332,720,68),D)
        cyl('Shield pivot',(i*628,71,901),107,162,S,X)
        outline=[(-202,1160),(-112,1290),(180,1164),(254,915),(177,461),(-47,291),(-202,572)]
        for u,k,m in [(678,1,D),(705,.96,W),(730,.88,A)]:
            plate('Shield',(i*u,0,0),[(a*k,804+(b-804)*k) for a,b in outline],44,m,4,True)
        for y,r,d,m in [(-287,152,176,S),(-383,184,93,A),(-424,123,54,D)]:
            cyl('Gauntlet',(x,y,817),r,d,m,Y)
        ring('Contact',(x,-451,817),90,9,B)
        lens((x,-456,817),43)
        for j in range(4):
            start=len(col.objects)
            plate('Hot jaw',(0,0,0),[(-375,202),(-489,202),(-670,240),(-870,197),
                  (-805,274),(-669,352),(-601,344),(-407,249)],101,S,4,True)
            joint(0,-393,191,62,129)
            transform(start,(x,0,817),j*90+37,'Y')

def hover():
    shell(848)
    deck('Cockpit',(0,0,0),cut(525,475,65),[(1032,1,1,0),(1099,1,1,0),(1172,.82,.82,14)])
    deck('Keel',(0,0,0),cut(520,478,82),[(501,.67,.67,0),(624,1,1,0),(662,1,1,0)],D)
    face(926,-349,435)
    for angle in (-60,60,180):
        start=len(col.objects)
        bar('Spoke',(0,-166,550),(0,-506,432),124,D,126)
        y0=-540 if angle!=180 else -575
        shape=[(-60,-361),(60,-361),(237,-79),(226,151),(140,260),(-140,260),(-226,151),(-237,-79)]
        deck('Hull',(0,y0,0),shape,[(250,.64,.56,39),(484,1,1,0),(526,1,1,0)],A)
        deck('Belt',(0,y0,0),shape,[(518,.96,.96,0),(587,.96,.96,0)],D)
        deck('Gunwale',(0,y0,0),shape,[(578,1,1,0),(680,1,1,0),(757,.92,.72,56)],A)
        plaque(1,0,y0-357,621,192,109)
        for z,rad,h,m in [(251,183,82,S),(186,204,73,D),(143,224,59,W),(111,195,46,K)]:
            cyl('Downward nozzle',(0,y0,z),rad,h,m)
        ring('Downward heater',(0,y0,88),199,28,H,Z).data.bevel_resolution=4
        for j in (-1,0,1):
            top=(1480 if angle==180 else 1140)-abs(j)*146
            x,y=151*j,y0-96+abs(j)*96
            cyl('Intake',(x,y,(top+704)/2),61,top-714,S)
            cyl('Casing',(x,y,(top+643)/2),69,top-785,A)
            cyl('Band',(x,y,top-80),70,25,B)
            cyl('Lip',(x,y,top-35),76,54,D)
            cyl('Opening',(x,y,top-10),60,10,K)
            ring('Rim',(x,y,top-5),61,5,W,Z).data.bevel_resolution=4
        transform(start,(0,0,0),angle)

def wheel(x,y,r,w):
    for label,dr,dw,m in [('Tyre',1,0,K),('Wall',.88,7,D),('Rim',.71,15,W),
                          ('Hub',.46,21,S),('Cap',.24,28,B)]:
        cyl(label,(x,y,r),dr*r,w+dw,m,X,3)

def disc():
    shell(450)
    box('Chassis',(0,-38,248),(616,974,41),D)
    panel('Nose',(0,-386,441),721,300,351,54,A)
    face(453,-562,418)
    for i in sides:
        for j in range(4):
            y=-435+286*j
            wheel(i*408,y,138,141)
            cyl('Suspension',(i*318,y,185),53,184,S,X)
        plate('Fender',(i*401,0,0),[(-610,296),(-610,335),(-518,415),(423,415),(576,367),(576,296)],210,W,4,True)
        panel('Rear pod',(i*319,378,465),194,304,344,41,A)
        plaque(i,343,-571,496,189,146)
    wheel(0,609,138,159)
    cyl('Fork axle',(0,609,138),45,325,S,X)
    for i in sides:
        bar('Fork',(i*136,609,138),(i*136,406,264),61,D)
    # The lowest sector of the drum is let into the saddle.
    cyl('Mount',(0,0,668),205,17,S)
    cyl('Turntable',(0,0,686),323,20,D)
    cyl('Bearing',(0,0,701),315,12,B)
    cyl('Saddle',(0,0,721),222,32,W)
    for y,rad,d,m in [(-18,393,503,A),(-265,382,46,S),(-292,369,21,D),(239,367,42,W)]:
        cyl('Disc',(0,y,1107),rad,d,m,Y)
    cyl('Hub',(0,264,1107),226,43,D,Y)
    cyl('Access',(0,290,1107),201,24,A,Y)
    for j in range(8):
        start=len(col.objects)
        panel('Feeder',(0,-322,336),119,96,94,17,A)
        line('Feed',[(0,-351,352),(0,-423,326),(0,-463,291),(0,-463,170)],27,W)
        cyl('Coupling',(0,-463,258),34,24,B)
        transform(start,(0,0,1107),j*45+22.5,'Y')
    for y,rad,d,m in [(-308,201,49,S),(-337,202,29,D),(-386,187,111,W),
                     (-461,196,39,B),(-480,205,18,D),(-491,176,10,K)]:
        cyl('Central port',(0,y,1107),rad,d,m,Y)
    annulus((0,-540,1107),218,171,120,A)
    annulus((0,-544,1107),174,159,122,S)
    ring('Gate',(0,-498,1107),119,5,P)

def scorpion():
    shell(650)
    panel('Neck socket',(0,-256,618),313,188,114,37,D)
    face(615,-404,372)
    for i in sides:
        x=i*391
        panel('Shoulder',(x,-11,691),300,232,406,48,A)
        plaque(i,391,-221,705)
        for t in sides:
            u,y=i*(425+22*t),t*253
            a,b=V((i*216,t*117,556)),V((u,y,371))
            rod('Femur',a,b,74,D)
            hydraulic(a+V((0,0,76)),b+V((0,0,57)),39)
            joint(u,y,371,84,190)
            profile=[(-92,373),(77,364),(221,84),(208,0),(129,0),(-61,146)]
            plate('Foot',(u,0,0),[(y+t*d,z) for d,z in profile],154,A,4,True)
        a,b,c=V((x,66,757)),V((x,318,1324)),V((i*618,-519,1182))
        joint(x,66,757,89,225)
        bar('Upper arm',a,b,159,D)
        hydraulic(a+V((0,-76,0)),b+V((0,-74,0)),46)
        joint(x,318,1324,96,227)
        bar('Long arm',b,b.lerp(c,.935),179,A,152)
        hydraulic(b+V((i*87,0,-56)),b.lerp(c,.935)+V((i*87,0,-56)),42)
        joint(c.x,c.y,c.z,109,241)
        profile=[(-554,1151),(-583,1259),(-752,1126),(-813,915),(-831,395),
                 (-648,639),(-606,948)]
        plate('Sickle',(c.x,0,0),profile,153,S,4,True)
        for j in sides:
            plate('Blade',(c.x+j*78,0,0),[(-573,1157),(-598,1228),(-730,1103),
                  (-792,909),(-808,482),(-674,664),(-636,964)],29,A,4,True)

def rack():
    shell(845)
    face(867,-349,424)
    box('Beam',(0,66,1076),(737,273,96),D)
    for i in sides:
        panel('Shoulder',(i*370,-22,911),293,230,322,47,A)
        plaque(i,370,-188,923)
        for t in sides:
            x,y=i*425,t*361
            a=V((i*281,t*107,774))
            b=V((x,y,635))
            c=V((i*493,t*474,139))
            rod('Hip',a,b,77,D)
            hydraulic(a+V((0,0,67)),b+V((0,0,61)),37)
            bar('Strut',b,b.lerp(c,.61),104,D)
            bar('Strut',(c.x,c.y,331),c,70,D)
            bar('Greave',b,b.lerp(c,.50),164,A)
            hydraulic(b+V((0,-t*76,0)),c+V((0,-t*52,0)),32)
            joint(x,y,635,84,211)
            box('Block',c,(90,134,100),D)
            cyl('Axle',c,42,290,S,X)
            for j in sides: wheel(c.x+j*108,c.y,139,86)
            box('Mudguard',(c.x,c.y,317),(320,251,54),W)
    box('Support',(0,109,1147),(1208,329,109),S)
    for i in sides:
        bar('Brace',(i*240,206,840),(i*533,206,1149),85,D)
        plate('Cheek rail',(i*610,0,0),[(-505,1186),(-446,1355),(125,1355),(228,1237),(201,1126)],55,W,4,True)
        panel('Guide',(i*616,-446,1345),64,370,117,14,A)
    for j in range(8):
        x=(j-3.5)*145
        panel('Cell',(x,155,1279),139,200,437,24,A)
        cyl('Tube',(x,-264,1288),61,426,D,Y)
        cyl('Lip',(x,-498,1288),68,52,W,Y)
        cyl('Bore',(x,-522,1288),51,11,K,Y)
        ring('Liner',(x,-528,1288),40,4,B)
        cyl('Cap',(x,382,1288),56,28,S,Y)
    box('Clear bar',(0,-573,1452),(1252,76,80),B)
    box('Strip',(0,-612,1452),(1108,14,29),D)
    box('Clear',(0,-621,1452),(112,14,19),P)
    for i in sides:
        box('Slide',(i*616,-562,1452),(55,109,89),S)

def annulus(p,ro,ri,depth,m):
    bm=bmesh.new()
    rows=[[bm.verts.new((r*cos(j*pi/24),y,r*sin(j*pi/24))) for j in range(48)]
          for r,y in [(ro,-depth/2),(ro,depth/2),(ri,depth/2),(ri,-depth/2)]]
    for i,row in enumerate(rows):
        prev=rows[i-1]
        for j in range(48):
            bm.faces.new([prev[j-1],prev[j],row[j],row[j-1]])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    solid(bm,'Liner',p,m,3)

def vents(x,y,z,w,count=3):
    for j in range(count):
        box('Thermal vent',(x,y,z+j*22),(w,9,10),D,2)

def lid(x,y,z,w,h):
    s=1 if y>0 else -1
    panel('Gasket',(x,y,z),w,h,12,16,D)
    panel('Access lid',(x,y+s*8,z),w-10,h-10,18,14,W)
    for i in sides:
        for j in sides: bolt((x+i*(w/2-24),y+s*17,z+j*(h/2-21)))

def finish(n,z):
    for i in sides:
        for j in sides:
            box('Hinge mount',(i*213,218,z+j*98),(21,60,35),W,3)
            box('Hinge leaf',(i*186,244,z+j*98),(39,18,48),S)
            cyl('Hinge pin',(i*201,252,z+j*98),11,62,D)
            cyl('Stop',(i*201,252,z+j*98),7,70,B)
        box('Latch',(i*59,267,z+59),(53,13,62),S)
        box('Catch',(i*59,276,z+59),(27,10,27),B)
    # The four contacts at each wrist and the two independent sickles.
    if n==20:
        for i in sides:
            x=i*447
            lid(x,260,1233,234,312)
            vents(x,278,1221,154,5)
            panel('Input plate',(x,231,790),256,216,35,26,W)
            for j in range(4):
                box('Input',(x+i*(j-1.5)*47,250,790),(21,12,112),B,2)
                start=len(col.objects)
                for s in sides:
                    plate('Jaw insert',(s*50,0,0),[(-490,208),(-662,263),(-812,203),(-790,258),(-664,334),(-604,321),(-442,228)],18,A,3,True)
                    heater([(s*59,y,h) for y,h in [(-511,226),(-656,301),(-769,241)]],(-s,0,0))
                bar('Hot edge',(0,-663,346),(0,-805,266),19,H,19)
                transform(start,(x,0,817),j*90+37,'Y')
            for j in sides:
                box('Crown cut',(x+81*j,44,1499),(3,247,2),S,1)
                box('Lift base',(x+j*96,184,1438),(48,78,62),W)
            vents(x,-285,1073,192)
            for y,h in ((-104,1060),(134,975),(-32,485)): bolt((i*752,y,h),X)
            for h in (745,778,811):
                box('Gills',(i*752,40,h),(9,216,14),S,2)
            plate('Shield spine',(i*752,0,0),[(-117,1098),(-69,1146),(-69,538),(-117,598)],15,W,3,True)
            for h in (455,602): cyl('Strap',(x,22,h),126,21,S)
            plate('Toe',(x,0,0),[(-416,61),(-397,166),(-371,184),(-352,68)],328,W,3,True)
            box('Toe break',(x,-407,114),(270,10,8),D,2)
            vents(x,316,91,190)
            for j in sides:
                plate('Quarter',(x+j*158,0,0),[(-322,99),(-320,169),(-119,268),(28,268),(28,99)],16,W,3,True)
    if n==27:
        lid(0,-240,1090,271,82)
        for i in sides:
            box('Intake well',(i*101,5,1172),(141,258,15),D)
            for j in range(5):
                box('Louvre',(i*101,76-j*40,1182),(121,19,14),W,3)
        for angle in (-60,60,180):
            start=len(col.objects)
            y0=-540 if angle!=180 else -575
            for j in (-1,0,1):
                x,y=151*j,y0-96+abs(j)*96
                top=(1480 if angle==180 else 1140)-abs(j)*146
                cyl('Socket',(x,y,768),79,51,D)
                cyl('Socket rim',(x,y,795),76,13,W)
                for i in sides:
                    box('Vane',(x,y+i*19,top-6),(112,9,8),S,2)
                box('Spine',(x,y+68,(top+719)/2),(19,9,top-895),S,2)
            for i in sides:
                a=V((i*74,y0-347,549))
                b=V((i*225,y0-87,549))
                bar('Running light',a.lerp(b,.15),a.lerp(b,.69),16,T)
                plate('Strake',(i*225,y0,0),[(-102,598),(-92,675),(140,723),(163,598)],26,W,3,True)
                for j in range(4):
                    box('Slot',(i*238,y0-49+38*j,640),(8,15,58),D,2)
            for j in range(6):
                t=2*pi*j/6
                box('Coil stay',(189*cos(t),y0+189*sin(t),171),(36,36,125),S)
            transform(start,(0,0,0),angle)
    if n==30:
        lid(0,305,1107,297,182)
        vents(0,322,1082,167)
        for i in sides:
            lid(i*319,550,461,168,211)
            vents(i*319,567,447,106)
            vents(i*291,-562,363,112,2)
            for j in range(4):
                y=-435+286*j
                box('Rubbing plate',(i*506,y,346),(13,248,64),S)
                for t in sides: bolt((i*513,y+t*89,346),X)
                for k in range(6):
                    a=k*pi/3
                    bolt((i*489,y+48*sin(a),138+48*cos(a)),X)
        for j in range(8):
            start=len(col.objects)
            panel('Connector',(0,-373,353),92,54,18,9,S)
            for i in sides: bolt((i*36,-383,356))
            panel('Rear socket',(0,260,299),74,96,23,12,D)
            box('Contact',(0,273,299),(20,10,51),B)
            box('Brake',(0,-539,217),(79,95,20),W)
            box('Break',(0,-539,228),(56,3,5),S,1)
            transform(start,(0,0,1107),j*45+22.5,'Y')
    if n==112:
        for i in sides:
            x=i*618
            for s in sides:
                heater([(x+s*92,y,h) for y,h in [(-618,1151),(-706,1080),(-752,901),(-784,593),(-694,710)]],(-s,0,0))
            for a,b in [((-751,1122),(-813,915)),((-813,915),(-831,419))]:
                bar('Thermal channel',(x,*a),(x,*b),46,D,24)
                bar('Hot edge',(x,a[0]-10,a[1]),(x,b[0]-10,b[1]),25,H,19)
            lid(i*391,193,686,254,153)
            vents(i*391,210,662,158)
            for t in sides:
                u,y=i*(425+22*t),t*253
                plate('Shin guard',(u+i*77,0,0),[(y+t*d,h) for d,h in
                      [(-40,290),(69,290),(169,83),(135,61),(1,185)]],18,W,3,True)
                bolt((u+i*86,y+t*26,254),X)
                plate('Shoe',(u,0,0),[(y+t*d,h) for d,h in
                      [(87,48),(212,65),(208,0),(129,0)]],162,D,3,True)
            a,b=V((i*391,318,1324)),V((x,-519,1182))
            for t in sides:
                shift=V((t*84,0,11))
                bar('Cheek plate',a.lerp(b,.19)+shift,a.lerp(b,.8)+shift,21,W,92)
            for j in (.22,.72):
                bar('Clamp',a.lerp(b,j),a.lerp(b,j+.028),189,S,159)
    if n==273:
        for i in sides:
            lid(i*370,140,927,236,137)
            vents(i*370,157,905,142)
            box('Guide runner',(i*616,-505,1452),(33,19,65),D)
            for h in (1215,1251,1287):
                box('Rail vent',(i*638,-236,h),(9,256,13),D)
            for t in sides:
                x,y=i*425,t*361
                b,c=V((x,y,635)),V((i*493,t*474,139))
                a=b.lerp(c,.17)
                f=b.lerp(c,.45)
                for s in sides:
                    shift=V((s*78,0,0))
                    bar('Greave insert',a+shift,f+shift,20,S,108)
                bar('Link',(x,y,635),(x,y,522),94,D)
                box('Fender liner',(c.x,c.y,295),(329,253,21),D)
                for j in sides:
                    for k in range(5):
                        ang=k*2*pi/5
                        bolt((c.x+j*164,c.y+48*cos(ang),139+48*sin(ang)),X)
            bolt((i*616,-616,1452))
        for j in range(8):
            x=(j-3.5)*145
            for y in (-164,-411):
                cyl('Band',(x,y,1288),65,24,S,Y)
                cyl('Sleeve',(x,y-17,1288),65,11,B,Y)
            box('Latch',(x,131,1379),(65,251,13),W)
            box('Seam',(x,131,1386),(3,182,4),S,1)
            cyl('End lock',(x,396,1288),38,14,D,Y)
            bolt((x,403,1288))
    for ob in list(col.objects):
        if ' Trunnion' in ob.name:
            x,y,h=ob.location-offset
            # Four fasteners clustered on the outside of each bearing.
            r=ob.data.vertices[0].co.xy.length
            width=max(v.co.z for v in ob.data.vertices)
            for j in range(4):
                t=j*pi/2+pi/4
                axis=ob.rotation_euler.to_matrix()@V(Z)
                if axis.x*x<0: axis=-axis
                radial=V(Y)*sin(t)+axis.cross(V(Y))*cos(t)
                bolt(V((x,y,h))+axis*(width+6)+radial*(r*.6),axis)

spec={20:(twin,940,1500),27:(hover,848,1480),30:(disc,450,1500),
      112:(scorpion,650,1420),273:(rack,845,1530)}
for idx,(n,(build,zc,height)) in enumerate(spec.items()):
    offset=V(((idx-2)*2200,0,0))
    col=group(str(n))
    models[n]=(col,offset)
    col['Core center mm']=[0,0,zc]
    build()
    if mode!="silhouette": finish(n,zc)


def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    tris=0
    bounds=[]
    vertices=[]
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
        vertices.append(pts)
        trees.append(tree)
        names.append(ob.name)
    # Selected moving interfaces. Axle seats, hinge pins and mounting faces are intentional contacts.
    moving={20:({'Hot jaw'},{'Gauntlet','Shield','Helmet'}),
            27:({'Rear plate'},{'Spoke','Gunwale','Belt'}),
            30:({'Tyre','Wall','Rim'},{'Chassis','Fender','Fork','Nose','Rear pod'}),
            112:({'Blade','Sickle'},{'Long arm','Piston','Fin','Foot'}),
            273:({'Clear bar','Slide'},{'Guide','Lip','Liner','Tube'})}
    tests=[moving[n],({'Rear plate'},{'Panel','Rear pod','Hip','Side','Spoke','Hinge mount'})]
    if n==273: tests.append(({'Tyre','Wall','Rim'},{'Strut','Piston','Mudguard','Fender liner','Greave'}))
    if n==30: tests.append(({'Feeder','Disc'},{'Bearing','Turntable','Rear pod','Helmet'}))
    labels=[s.split(' ',1)[1].split('.')[0] for s in names]
    # A separating plane with >=2 mm projected gap proves static clearance.
    def separated(j,k):
        p=min(vertices[j],key=lambda v:trees[k].find_nearest(v)[3])
        axis=(trees[k].find_nearest(p)[0]-p).normalized()
        axes=[axis]
        if labels[j]=='Hot jaw':
            axes.append(-(g.objects[j].rotation_euler.to_matrix()@V(Z)))
        return any(min(a.dot(v) for v in vertices[k])-max(a.dot(v) for v in vertices[j])>=2 for a in axes)
    clearance=True
    for left,right in tests:
        for j,a in enumerate(labels):
            if a not in left: continue
            for k,b in enumerate(labels):
                if b not in right: continue
                if any(l>d+2 or h<c-2 for (l,h),(c,d) in zip(bounds[j],bounds[k])): continue
                if not (separated(j,k) or separated(k,j)):
                    print('Check interface',names[j],names[k])
                    clearance=False
    low=min(b[2][0] for b in bounds)
    high=max(b[2][1] for b in bounds)
    print(n,'triangles',tris,'Z',low,high,'core clearance radius',closest,flush=True)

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
            and clearance and tris<=120000 and closest>=180.999 and len(groups)==1)

bpy.context.view_layer.update()
if mode!='silhouette':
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
    if key==20:
        # The diagonally mounted claws overstate the box width. Centre the actual silhouette.
        dg=bpy.context.evaluated_depsgraph_get()
        inv=q.inverted()
        xs=[]
        for ob in g.objects:
            ev=ob.evaluated_get(dg)
            xs.extend((inv@(ev.matrix_world@v.co-pos)).x for v in ev.to_mesh().vertices)
            ev.to_mesh_clear()
    center=V([(min(p[j] for p in pts)+max(p[j] for p in pts))/2 for j in range(3)])
    if key==20: center.x=(min(xs)+max(xs))*.5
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

if mode=='final':
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'r3.blend'),compress=True)
if mode=='silhouette':
    sc.cycles.samples=1
    sc.cycles.use_denoising=False
    sc.world.color=(0,0,0)
    for light in bpy.data.lights: light.energy=0
    bpy.context.view_layer.material_override=K
elif mode=='preview':
    sc.cycles.samples=8
if mode!='check':
    for key in models:
        for view in (('stand',) if mode=='silhouette' else ('stand','back')):
            frame(key,view)
            if mode!='final':
                r.resolution_percentage=32 if mode=='silhouette' else 55
                r.filepath=str(cache/f'{mode}-{key}-{view}.png')
            bpy.ops.render.render(write_still=True)
