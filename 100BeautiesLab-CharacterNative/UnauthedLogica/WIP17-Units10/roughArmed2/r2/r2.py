"""7274 r2. Blender --background --factory-startup --python r2.py [-- sil | proof | check]
Millimetres, front -Y. Studio, palette, primitives and BVH check from roughArmedA/armedA.py.
Angles, framing, core centres and rear doors follow roughArmedA and roughArmedC.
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
    bmesh.ops.create_cone(bm,cap_ends=True,segments=8 if rad<=7 else (20 if rad<60 else 36),radius1=rad,radius2=rad,depth=length)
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
cache=next(p for p in out.parents if (p/'100BeautiesLab-CharacterNative').is_dir())/'.cache/units10/rough2-r2'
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

def axle(p,r,w):
    cyl('Pivot',p,r,w,D,X)
    cyl('Bearing',p,r*.77,w+18,S,X)
    detail_joint(p,r,w)

def shell(z):
    # Keep the first edition core centre, rear split and door planes.
    box('Front bulkhead',(0,-200,z),(400,32,390),D)
    for i in sides:
        box('Side sill',(i*213,0,z),(48,400,394),W)
        box('Core sill',(0,0,z+i*198),(464,410,30),S)
        panel('Rear door',(i*102,225,z),196,42,355,18)
    detail_door(z)

def head(x,y,top,w,h,d,kind):
    # A thick raked roof and tapered cheek plates around a recessed face.
    t=start()
    taper=.61 if kind=='V' else .86
    plate('Helmet',(0,0,0),[(-w*taper/2,0),(w*taper/2,0),(w/2,h*.39),
          (w/2,h*.8),(-w/2,h*.8),(-w/2,h*.39)],d,W)
    plate('Roof',(0,0,0),[(-d*.61,h*.72),(-d*.61,h*.88),(-d*.11,h),
          (d*.34,h),(d*.52,h*.85),(d*.52,h*.7)],w+14,A,5,True)
    for i in sides:
        if kind=='O':
            plate('Dropped ear',(i*(w/2+23),0,0),[(-d*.36,h*.79),(d*.25,h*.79),
                (d*.3,h*.45),(-d*.18,-48),(-d*.35,-48),(-d*.46,h*.24)],60,A,4,True)
        else:
            plate('Ear',(i*(w/2+19),0,0),[(-d*.29,h*.22),(d*.32,h*.22),
                (d*.39,h*.35),(d*.39,h*.81),(-d*.24,h*.81),(-d*.34,h*.67)],48,A,4,True)
    if kind=='O':
        cyl('Monocular socket',(0,-d*.52,h*.43),h*.41,112,D,Y)
    detail_head(w,h,d,kind,taper)
    if kind=='O':
        # Pitch the helmet into the charge. The roof's aft break is the high point.
        pitch=10
        lift=h*cos(radians(pitch))+.34*d*sin(radians(pitch))
        turn(t,(x,y+65,top-lift+.87),pitch,'X')
    else:
        turn(t,(x,y,top-h),0)

def foot(x,y,w,d,h):
    deck('Tread',(x,y,23),w,d,46,46,D)
    plate('Sabatons',(x,y,0),[(-d*.48,42),(-d*.48,h*.62),(-d*.19,h),
           (d*.31,h),(d*.46,h*.69),(d*.46,42)],w-24,A,5,True)
    detail_foot(x,y,w,d,h)

def leg(angle,y,z,k,l,fw,fl,fh):
    t=start()
    knee=(0,-k,l)
    hip=(0,-y,z)
    ankle=(0,-k-105,fh+24)
    axle(hip,84,238)
    bar('Upper rail',hip,knee,125,D,106)
    axle(knee,91,235)
    plate('Greave',(0,-k,0),[(-195,fh-4),(-131,l-57),(-60,l+22),
          (52,l+22),(62,l-46),(-13,fh-4)],178,A,5,True)
    axle(ankle,64,211)
    foot(0,-k-116,fw,fl,fh)
    detail_leg(hip,knee,ankle)
    turn(t,(0,0,0),angle)

def four():
    shell(974)
    deck('Undertray',(0,0,745),790,702,90,122,D)
    deck('Flat deck',(0,0,1186),686,790,56,166,A)
    panel('Apron',(0,-292,954),760,186,302,60)
    head(0,-35,1450,617,274,577,'I')
    for i in sides:
        for j in sides:
            t=start()
            panel('Outrigger',(428,-263,867),355,293,187,43,W)
            hip=(523,-309,791)
            knee=(730,-478,476)
            ankle=(749,-546,188)
            axle(hip,104,237)
            bar('Thigh',hip,knee,154,D,129)
            axle(knee,94,256)
            plate('Shin',(749,0,0),[(-701,139),(-597,438),(-531,496),
                    (-410,496),(-391,313),(-409,139)],206,A,5,True)
            axle(ankle,77,249)
            foot(749,-555,317,387,154)
            detail_four(hip,knee,ankle)
            # Mirror the mounting stations using rotations and local positions.
            for ob in list(col.objects)[t:]:
                ob.location.x=offset.x+i*(ob.location.x-offset.x)
                ob.location.y=-j*ob.location.y
                mirror=Matrix.Diagonal((i,-j,1))
                ob.rotation_euler=(mirror@ob.rotation_euler.to_matrix()@mirror).to_euler()
                ob.data.transform(mirror.to_4x4())
                if -i*j<0: ob.data.flip_normals()
            t=start()
            cyl('Swivel',(0,0,0),128,173,D)
            panel('Twin mantlet',(0,-38,189),384,376,230,47)
            for a in sides:
                cyl('Pair',(a*84,-298,185),66,219,S,Y)
            detail_pair()
            turn(t,(i*594,j*330,978),i*(12 if j<0 else 168))
    detail_flat()

def rack():
    shell(862)
    deck('Cross beam',(0,0,1069),1570,476,46,61,D)
    for i in sides:
        panel('Support',(i*431,0,875),431,425,343,56)
        foot(i*440,-35,606,857,212)
        deck('Ankle',(i*440,0,243),416,460,99,55,W)
        panel('Press',(i*440,0,503),299,291,464,48,D)
        panel('Knee plate',(i*440,-176,530),364,92,348,63)
        for j in range(3):
            x=i*(131+j*262)
            panel('Rail sleeve',(x,0,1172),252,556,192,39)
            cyl('Through rail',(x,-234,1172),76,1546,S,Y)
            detail_long(x)
        detail_rack(i)
    head(0,-35,1470,708,205,417,'L')

def tower():
    shell(976)
    deck('Tower base',(0,0,710),564,557,160,116,W)
    cyl('Race',(0,0,630),272,100,D)
    for j in range(3):
        leg(60+120*j,238,612,488,386,264,329,125)
        t=start()
        if j:
            panel('Anchor',(52 if j==2 else -52,-312,890),128,181,270,32,D)
        else:
            panel('Anchor',(0,-305,890),216,208,270,43,D)
        panel('Turret',(0,-429,896),343,173,321,62)
        cyl('Rotor',(0,-538,896),153,99,D,Y)
        cluster(0,-572,896,87,49)
        detail_tower()
        turn(t,(0,0,0),120*j)
    head(0,-12,1430,475,268,474,'V')
    detail_crown()

def cluster(x,y,z,space,r):
    for j in range(3):
        a=j*2*pi/3
        u,v=x+space*sin(a),z+space*cos(a)
        cyl('Triple',(u,y-79,v),r,167,W,Y)
        detail_triple(u,y,v,r)

def counter():
    shell(820)
    cyl('Table',(0,0,564),283,116,D)
    for a in (-56,56,180):
        leg(a,232,534,501,317,256,323,120)
    panel('Carriage',(0,-277,811),546,153,404,74)
    cyl('Drum',(0,-395,807),178,133,D,Y)
    cluster(0,-449,807,92,52)
    panel('Inset yoke',(0,-7,1054),610,407,100,38,W)
    head(-84,-76,1390,421,322,438,'V')
    axle((255,0,1200),119,259)
    cyl('Single',(453,31,1235),225,404,A,Y)
    cyl('Extended tube',(453,-604,1235),145,872,S,Y)
    detail_counter()

def runner():
    shell(720)
    plate('Raked spine',(0,0,0),[(-495,954),(-153,916),(186,899),
            (165,1061),(-181,1250),(-438,1132)],395,W,5,True)
    head(0,-383,1460,394,438,478,'O')
    for i in sides:
        x=i*250
        axle((x,50,536),87,196)
        bar('Hock',(x,50,536),(x,293,201),158,D)
        cyl('Heel tyre',(x,293,190),190,181,K,X)
        bar('Instep',(x,293,190),(x,-204,109),145,W)
        axle((x,-146,124),72,197)
        for j in sides:
            plate('Toe',(x+j*60,0,0),[(-472,0),(-449,67),(-236,171),
                   (-116,155),(-99,0)],112,A,5,True)
        axle((i*349,-18,763),135,267)
        plate('Shoulder',(i*361,0,0),[(-267,761),(-116,689),(159,803),
              (145,1033),(13,1082),(-263,952)],225,A,5,True)
        axle((i*491,-159,717),109,213)
        cyl('Gauge',(i*155,-273,758),144,174,D,Y)
        detail_runner(i,x)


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

def detail_head(w,h,d,kind,taper):
    y=-d/2
    panel('Face recess',(0,y,h*.495),w*.96,34,h*.435,21,D)
    if kind=='O':
        for r,dep,m in [(159,64,W),(145,75,K),(124,83,S),(117,94,D),
                        (97,102,T),(87,109,K),(72,122,S),(63,128,T)]:
            cyl('Optical stack',(0,y-dep/2,h*.43),r,dep+5,m,Y)
        for i in sides:
            for j in range(3):
                box('Ear sink',(i*(w/2+53),-90,64+j*22),(8,64,10),D,2)
    else:
        v=kind=='V'
        mid=.435*h if v else .515*h
        lift=h*.135 if v else 0
        r=h*.104
        for i in sides:
            a=w*.474
            b=w*taper*.49
            # Split mandible and brow build a physical recess around the visor.
            plate('Jaw',(0,y-12,0),[(i*3,6),(i*b,6),(i*a,mid-r*1.15+lift),
                 (i*3,mid-r*1.15)],48,A,3)
            plate('Brow',(0,y-16,0),[(0,mid+r*1.15),(i*a,mid+r*1.15+lift),
                 (i*a,.789*h),(0,.789*h)],51,A,3)
            plate('Visor',(0,y-19,0),[(0,mid-r),(i*a,mid-r+lift),
                 (i*a,mid+r+lift),(0,mid+r)],14,K,2)
            box('Ear inset',(i*(w/2+43),d*.02,h*.53),(11,d*.46,h*.39),W,3)
            for j in sides:
                box('Ear channel',(i*(w/2+49),d*.02,h*(.53+j*.079)),(7,d*.31,12),D,2)
            bolt((i*(w/2+44),d*.228,h*.29),X,D)
            bolt((i*w*.37,y-43,h*.755),Y,S)
        socket(0,y-32,mid,r*.92)
        if kind=='L':
            panel('Pilot bezel',(0,y-37,mid-47),79,11,25,6,D,2)
            box('Pilot',(0,y-45,mid-47),(43,7,11),T,2)
    for i in sides:
        vent(i*w*.217,d*.5,h*.46,w*.328,3)
        box('Roof split',(i*.323*w,.1*d,h-1.5),(3,.32*d,3),S,0)

def detail_joint(p,r,w):
    for i in sides:
        x,y,z=V(p)+V((i*(w/2+10),0,0))
        cyl('Hub',(x,y,z),r*.53,16,W,X)
        cyl('Spindle',(x+i*9,y,z),r*.273,14,D,X)
        cyl('Key',(x+i*17,y,z),r*.17,9,B,X,2)
        for j in range(3):
            a=j*2*pi/3
            bolt((x+i*8,y+.406*r*cos(a),z+.406*r*sin(a)),X,D)

def detail_foot(x,y,w,d,h):
    deck('Heel pad',(x,y,h-4),w*.797,d*.47,24,39,W)
    for i in sides:
        box('Toe guard',(x+i*w*.263,y-.485*d,h*.441),(w*.375,23,h*.31),W,3)
        pinrow(x+i*w*.14,y-.485*d-13,h*.46,(i*w*.23,0,0),2,Y)
        box('Sole lug',(x+i*(w/2-4),y,27),(16,d*.58,23),K)
    box('Toe split',(x,y-.481*d,h*.46),(3,5,h*.25),S,0)

def detail_leg(hip,knee,ankle):
    z=knee[2]
    for i in sides:
        piston(V(hip)+V((i*90,-31,32)),V(knee)+V((i*90,-31,32)),16)
        plate('Shin flange',(i*91,knee[1],z),[(-135,-93),(-118,-37),
              (-12,-6),(27,-64),(-5,-128),(-97,-128)],19,W,3,True)
        bolt((i*102,knee[1]-80,z-98),X,D)

def detail_four(hip,knee,ankle):
    piston(V(hip)+V((-16,-98,0)),V(knee)+V((-9,-99,0)),26)
    for x,y,z in (hip,knee):
        cyl('Ram socket',(x-10,y-86,z),42,64,D,X)
        cyl('Cap',(x+23,y-86,z),26,14,W,X)
        bolt((x+32,y-86,z),X,D)
    bar('Brace',(255,-223,790),(518,-280,835),114,W,86)
    x=ankle[0]+103
    plate('Hatch',(x,-515,310),[(-98,-86),(70,-86),(83,-26),(65,64),(-49,64)],17,W,3,True)
    for j in range(3):
        box('Fin',(x+9,-512,268+j*27),(9,105,11),D,2)
    pinrow(x+9,-549,351,(0,82,0),axis=X)

def muzzle(x,y,z,r,m=W):
    # Recessed bore: annular front with a recessed dark cap.
    cyl('Ferrule',(x,y+21,z),r,51,D,Y)
    cyl('Bore',(x,y-5,z),r*.85,8,K,Y,2)
    for a,b,length,dy,mat in [(1,.76,38,-15,m),(.77,.695,34,-15,S)]:
        bm=bmesh.new()
        rows=[[bm.verts.new((r*u*cos(j*pi/16),v,r*u*sin(j*pi/16))) for j in range(32)]
              for u,v in [(a,0),(a,-length),(b,-length),(b,0)]]
        for k in range(4):
            for j in range(32):
                bm.faces.new([rows[l][s] for l,s in [(k-1,j-1),(k-1,j),(k,j),(k,j-1)]])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        solid(bm,'Lip',(x,y+dy+length/2,z),mat,2)

def detail_pair():
    eyelet(0,82,304)
    cyl('Inverter',(0,0,17),146,41,P)
    cyl('Contact',(0,0,15),151,10,B)
    panel('Backplate',(0,-228,185),348,26,183,36,D)
    for i in sides:
        x=i*84
        cyl('Coupler',(x,-261,185),78,53,W,Y)
        cyl('Seat',(x,-280,185),79,13,B,Y)
        muzzle(x,-398,185,74)
        link('Feed',(x,143,192),(x,169,78),10,B)
        link('Collector',(x,169,78),(0,124,14),10,B)
        pinrow(i*153,-240,120,(0,0,131))
    vent(0,151,207,191)
    panel('Sight',(0,-113,326),110,136,54,12,D)
    socket(0,-178,326,16)
    for i in sides:
        box('Service cover',(i*192,-40,197),(18,258,139),W)
        for j in range(3):
            box('Vent',(i*201,28,166+j*29),(8,76,12),D,2)
        pinrow(i*202,-140,151,(0,0,93),axis=X)

def detail_flat():
    for i in sides:
        pinrow(i*158,-388,872,(0,0,197))
        box('Apron extension',(i*204,-384,981),(8,20,178),W,2)
    plaque(0,-390,976,358,145)
    for i in sides:
        vent(i*278,-386,958,117,4,-1)
        box('Deck runner',(i*296,0,1139),(68,561,74),D)
        vent(i*305,215,974,124)
        box('Radiator',(i*305,79,965),(132,266,246),A)
        box('Bridge',(i*262,0,1080),(91,407,169),W)
        box('Front sill',(i*212,-385,831),(362,32,28),W)

def detail_long(x):
    for i in sides:
        cyl('Socket',(x,i*307,1172),96,97,D,Y)
        cyl('Band',(x,i*344,1172),98,22,B,Y)
        box('Rail key',(x,i*277,1254),(109,86,31),W)
    cyl('Jacket',(x,-565,1172),83,388,W,Y)
    box('Rib',(x,-625,1256),(47,487,21),D)
    box('Trim',(x,-616,1267),(16,412,5),S,2)
    cyl('Slip ring',(x,-764,1172),86,43,D,Y)
    muzzle(x,-1006,1172,93)
    cyl('End cap',(x,517,1172),92,87,W,Y)
    cyl('Termination',(x,557,1172),74,24,D,Y)
    cyl('Pad',(x,571,1172),53,12,B,Y)
    cyl('Output',(x,579,1172),34,12,T,Y)

def detail_rack(i):
    x=i*440
    eyelet(i*656,145,1268)
    if i==1: vent(0,-214,818,314,4,-1)
    for j in sides:
        # Inlaid panel breaks along the inclined toe.
        bar('Toe score',(x+j*159,-439,136),(x+j*159,-202,213),3,S,3)
        box('Heel plate',(x+j*288,-26,112),(21,370,75),W)
        pinrow(x+j*300,-175,112,(0,296,0),axis=X)
    deck('Ankle cushion',(x,0,233),473,432,44,66,D)
    for j in sides:
        piston((x+j*185,0,742),(x+j*185,0,273),34)
        box('Yoke',(x+j*161,0,712),(117,183,79),D)
        box('Press slide',(x+j*123,-220,528),(23,20,250),W)
        pinrow(x+j*125,-232,421,(0,0,215))
        box('Instep split',(x+j*156,0,219),(3,344,14),S,0)
    vent(x,-223,463,179,3,-1)
    vent(x,215,877,325,6)
    plaque(x,-214,867,344,129)
    panel('Heel cover',(x,150,498),246,37,293,35,W)
    for j in sides:
        box('Rear slide',(x+j*72,170,497),(33,19,240),D)
        box('Rear stroke',(x+j*72,180,489),(11,8,153),B,2)
    box('Rail clamp',(i*781,0,1166),(32,418,126),W)
    pinrow(i*798,-158,1166,(0,316,0),axis=X)

def detail_triple(x,y,z,r):
    cyl('Sleeve',(x,y-47,z),r+6,57,S,Y)
    cyl('Seal',(x,y-74,z),r+6,12,B,Y)
    muzzle(x,y-154,z,r+5)

def detail_tower():
    eyelet(0,-363,1056)
    cyl('Face',(0,-581,896),145,33,S,Y)
    cyl('Index',(0,-619,896),26,114,D,Y)
    socket(0,-678,896,13)
    for i in sides:
        t=start()
        plaque(0,-172,898,178,125)
        turn(t,(0,-429,0),i*90)
        pinrow(i*123,-516,773,(0,0,245))
    panel('Finder',(0,-451,1088),152,123,75,16,D)
    socket(0,-514,1088,22)

def detail_crown():
    cyl('Race trim',(0,0,609),276,23,B)
    for i in sides:
        box('Cap trim',(i*187,-243,1106),(116,15,12),S)
        box('Pillar',(i*223,0,949),(76,158,439),D)
        box('Cap rib',(i*251,0,1083),(43,178,163),A)
        box('Cheek',(i*166,-220,1092),(94,42,116),A)
        box('Recess',(i*166,-242,1091),(49,10,79),D)
        for j in range(3):
            box('Bar',(i*166,-249,1067+j*24),(34,8,10),B,2)
        link('Bus',(i*208,-216,734),(i*259,-95,845),14,B)
    deck('Crown',(0,0,1176),522,478,32,72,D)

def detail_counter():
    cyl('Race trim',(0,0,535),288,19,B)
    cyl('Chest plate',(0,-454,807),159,43,W,Y)
    socket(0,-478,807,22)
    cyl('Divider',(453,-211,1235),203,81,D,Y)
    cyl('Divide by two',(453,-243,1235),207,26,P,Y)
    cyl('Shoulder',(453,-284,1235),175,86,W,Y)
    cyl('Fore ring',(453,-399,1235),159,21,B,Y)
    muzzle(453,-1043,1235,184)
    for j in range(6):
        t=start()
        box('Longitudinal',(0,-675,145),(56,512,24),D)
        turn(t,(453,0,1235),j*60,'Y')
    cyl('Tube brace',(453,-879,1235),161,42,W,Y)
    cyl('Ring trim',(453,-982,1235),154,19,B,Y)
    panel('Dorsal rail',(453,12,1450),97,307,20,6,W)
    for k in range(5):
        box('Sink',(453,39+k*24,1457),(71,11,6),D,2)
    for j in range(3):
        box('Step mark',(-219,-356,766+j*34),(25*2**j,12,13),B,2)
    cyl('Rear shield',(453,233,1235),192,39,D,Y)
    cyl('Cooling cap',(453,251,1235),168,36,W,Y)
    vent(453,269,1235,239,6)
    for i in sides:
        pinrow(i*209,-355,685,(0,0,249))
        box('Buttress',(i*246,-51,862),(95,316,327),W)
    for j in range(3):
        box('Steps',(-295,-51,782+60*j),(21,66*2**j,27),B)
    plaque(-72,197,1056,390,84,1)
    eyelet(-237,156,1104)
    cyl('Bore liner',(453,-1054,1235),128,12,B,Y)
    cyl('Inner bore',(453,-1060,1235),115,9,K,Y)
    panel('Counter',(0,-360,989),291,25,44,10,D)
    for x in [-110,10,52,94]:
        box('Stage',(x,-375,989),(26,12,17),T,2)

def detail_runner(i,x):
    if i==1:
        t=start()
        vent(0,0,0,265,4)
        turn(t,(0,34,1154),29,'X')
    # Twin wheels each with an independent toe, gauge and blade.
    cyl('Rim',(x,293,190),154,199,S,X)
    cyl('Insert',(x,293,190),132,211,A,X)
    axle((x,293,190),81,229)
    piston((x+i*72,58,532),(x+i*72,269,192),21)
    for j in range(18):
        t=start()
        box('Tread seam',(0,0,187),(157,9,6),D,2)
        turn(t,(x,293,190),10+j*20,'X')
    for j in sides:
        box('Claw tip',(x+j*60,-453,33),(78,30,45),W)
    u=i*155
    cyl('Bezel',(u,-361,758),135,35,S,Y)
    cyl('Scale',(u,-378,758),116,18,A,Y)
    for j in range(13):
        t=start()
        box('Graduation',(0,-389,94),(7,6,22 if j%3==0 else 13),D,1)
        turn(t,(u,0,758),-135+22.5*j,'Y')
    link('Needle',(u,-394,758),(u+63,-394,758+i*48),8,P)
    cyl('Post',(u,-394,758),21,27,B,Y)
    for j in range(2):
        box('Parallel',(u,-249,534+j*42),(232,122,23),S)
    eyelet(i*391,27,1075)
    plaque(i*363,-246,865,190,104)
    for j in range(2 if i<0 else 5):
        box('Pulse',(i*474,-158+j*37,920),(13,17,69),B,2)
    # Outer spine, hot edge and pivot clamp.
    first=start()
    plate('Blade',(i*526,0,0),[(-155,654),(-791,517),(-1208,582),
              (-947,692),(-176,806)],85,S,3,True)
    plate('Blade face',(i*526,0,0),[(-202,681),(-802,547),(-1086,595),
          (-924,665),(-202,783)],103,A,3,True)
    for j in sides:
        v=i*526+j*52
        for a,b in [((-245,713),(-804,576)),((-804,576),(-987,605)),
                    ((-987,605),(-908,638)),((-908,638),(-245,747))]:
            link('Heat trace',(v,*a),(v,*b),7,H)
    panel('Guard',(i*526,-287,718),151,118,201,28,D)
    panel('Clamp',(i*526,-301,718),159,34,211,29,B)
    for ob in list(col.objects)[first:]:
        ob.location-=V((i*526,-159,0))
        ob.location.y*=.82
        ob.data.transform((ob.rotation_euler.to_matrix().inverted()@
            Matrix.Diagonal((1,.82,1))@ob.rotation_euler.to_matrix()).to_4x4())
    turn(first,(i*526,-159,0),i*7)
    pivot=offset+V((i*526,-159,717))
    rot=Matrix.Rotation(radians(-11),3,'X')
    for ob in list(col.objects)[first:]:
        ob.location=pivot+rot@(ob.location-pivot)
        ob.rotation_euler=(rot@ob.rotation_euler.to_matrix()).to_euler()
    box('Socket plate',(i*272,0,683),(128,252,182),D)
    piston((i*265,42,870),(i*220,-282,1060),23)


spec={'00':(four,974,1450),'07':(rack,862,1470),'11':(tower,976,1430),
      '93':(counter,820,1460),'124':(runner,720,1460)}
for idx,(n,(build,zc,height)) in enumerate(spec.items()):
    offset=V(((idx-2)*2670,0,0))
    col=group(n)
    models[n]=(col,offset)
    col['Core center mm']=[0,0,zc]
    build()

def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    bounds=[]
    vertices=[]
    trees=[]
    names=[]
    center=origin+V((0,0,spec[n][1]))
    tris=0
    closest=999
    for ob in g.objects:
        ev=ob.evaluated_get(graph)
        me=ev.to_mesh()
        pts=[ev.matrix_world@v.co for v in me.vertices]
        vertices.extend(pts)
        tree=BVHTree.FromPolygons(pts,[list(f.vertices) for f in me.polygons],epsilon=.05)
        tris+=len(me.loop_triangles)
        ev.to_mesh_clear()
        bounds.append([(min(v[j] for v in pts),max(v[j] for v in pts)) for j in range(3)])
        dist=tree.find_nearest(center)[3]
        if dist<180.999: print(ob.name,dist)
        closest=min(closest,dist)
        trees.append(tree)
        names.append(ob.name)
    # Report non-door parts entering the rear panel envelope with 2 mm margin.
    from itertools import product
    gate=[center+V(p) for p in product((-202,202),(202,272),(-179.5,179.5))]
    guard=BVHTree.FromPolygons(gate,[(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)])
    for label,bd,tree in zip(names,bounds,trees):
        xb,yb,zb=[(a-origin[j],b-origin[j]) for j,(a,b) in enumerate(bd)]
        if xb[0]<202 and xb[1]>-202 and yb[1]>202 and yb[0]<272 and zb[0]<spec[n][1]+179.5 and zb[1]>spec[n][1]-179.5:
            if guard.overlap(tree) and not any(tag in label for tag in ('Rear door','Latch','Lock','Door hinge','Leaf','Hex pin','Intake','Vane','Door reveal')):
                print('Inspect rear',label,xb,yb,zb)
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
    assert tris<=120000
    print('triangles',tris,'components',len(groups),flush=True)
    for members in groups.values():
        if len(members)<len(names)/2: print('Detached',members[:9])
    if len(groups)!=1 or abs(low)>.1 or abs(high-spec[n][2])>.1 or closest<180.999:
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
    series_c=key in ('93','124')
    for view in ('stand','back'):
        rear=view=='back'
        yaw,pitch={'11':(164 if rear else 19,16),'93':(166 if rear else 14,16 if rear else 15),
                   '124':(146 if rear else 28,16 if rear else 15)}.get(key,(148 if rear else 32,16))
        yaw,pitch=radians(yaw),radians(pitch)
        look=V((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
        q=look.to_track_quat('Z','Y')
        inv=q.inverted()
        vv=[inv@v for v in vertices]
        bounds=[inv@(o.matrix_world@V(p)) for o in g.objects for p in o.bound_box] if series_c else vv
        center=V([(min(v[i] for v in bounds)+max(v[i] for v in bounds))*.5 for i in range(3)])
        scale=2250 if series_c else 2934
        fill=max(max(abs(v[0]-center.x)*1.2,abs(v[1]-center.y)) for v in vv)*2/scale
        print(key,view,'fill',round(fill,3))
        assert fill<1
        views[key,view]=(q,q@center+look*(3600 if series_c else 4000),scale)

def frame(key,view):
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    q,cam.location,cam.data.ortho_scale=views[key,view]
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
test=sil or 'proof' in args
if test:
    cache.mkdir(exist_ok=True,parents=True)
    r.resolution_percentage=30 if sil else 65
    sc.cycles.samples=1 if sil else 5
    sc.cycles.use_denoising=not sil
else:
    assert not failures,failures
    sc.cycles.samples=24
    if 'check' not in args:
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'r2.blend'),compress=True)
if 'check' not in args:
    for key,view in views:
        if sil and view=='back': continue
        if any(k in args for k in models) and key not in args: continue
        frame(key,view)
        if test: r.filepath=str(cache/f'{key}-{view}.png')
        bpy.ops.render.render(write_still=True)
