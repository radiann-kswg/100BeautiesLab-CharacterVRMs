"""Blender --background --factory-startup --python armed.py [-- 181 182 381 382 arms]
Studio and primitives adapted from ../rough/rough.py. Millimetres, front = -Y.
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
    if n==381:
        for i,name in zip(sides,['/G','/P']):
            cyl(name,(i*87,273,z+59),40,36,S,Y)
            cyl('Socket',(i*87,292,z+59),29,6,K,Y)
            ring('Contact',(i*87,296,z+59),20,4,T)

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
    if n==381:
        for x in (42,76,110):
            bar('Select',(x,f-4,z+65),(x+14,f-4,z+97),11,B)

def shoulder(i,z):
    cyl('Shoulder axle',(i*288,0,z+40),73,155,D,X)
    shape=[(235,0),(235,73),(455,219),(560,219),(560,0)]
    for name,y,d,m,k in [('Wedge',-6,295,W,1),('Blank nameplate',-162,24,A,.94)]:
        plate(name,(0,y,z),[(i*(402+(x-402)*k),105+(v-105)*k) for x,v in shape],d,m,8)
    for y in (-106,96):
        for dz in (40,178): bolt((i*560,y,z+dz),X,16)
    for j in range(3):
        box('Shoulder vent',(i*562,0,z+77+25*j),(9,125,10),D,3)

def chassis181():
    shell(939)
    cyl('Neck',(0,0,1170),104,100,D)
    cyl('Collar',(0,0,1175),114,30,S)
    head(1355,-24,365,290,345)
    box('Chest',(0,-236,1040),(476,72,194),A,22)
    box('Stripe',(0,-270,1010),(478,18,41),D)
    for i in sides:
        plate('Apron',(0,-240,0),[(i*x,z) for x,z in
              [(5,988),(236,988),(228,740),(104,645),(5,627)]],83,A,10)
        for j in range(4):
            x=i*(66+40*j)
            box('Input',(x,-282,1010),(14,12,25),B,3)
        bolt((i*193,-282,776))
        shoulder(i,1028)
        box('Upper arm',(i*416,6,922),(230,244,269),A,18)
        box('Arm face',(i*416,-114,916),(188,26,205),W,9)
        cyl('Elbow',(i*416,14,791),74,268,D,X)
        bolt((i*550,14,791),X,27)
    plate('Keel',(0,-292,0),[(-48,1140),(48,1140),(48,920),(0,846),(-48,920)],52,W)
    box('Belt',(0,0,691),(400,367,107),D,20)
    box('Pelvis',(0,0,598),(414,322,148),A,26)

def turret(i):
    x=i*416
    cyl('Swivel',(x,14,725),97,84,S)
    cyl('Bearing',(x,14,718),101,19,B)
    box('Shroud',(x,-80,587),(251,540,230),A,24)
    cyl('Rear cap',(x,189,587),105,45,D,Y)
    cyl('Cover',(x,215,587),87,18,W,Y)
    bolt((x,225,587),Y,23)
    cyl('Rotary wrist',(x,-350,587),118,63,D,Y)
    cyl('Drum',(x,-417,587),107,107,S,Y)
    cyl('Face',(x,-470,587),103,20,W,Y)
    for j in range(6):
        a=pi*j/3
        u,v=x+70*sin(a),587+70*cos(a)
        cyl('Mouth',(u,-482,v),22,24,D,Y)
        cyl('Bore',(u,-494,v),15,3,K,Y,1)
        ring('Lip',(u,-495,v),17,2.5,S)
    cyl('Hub',(x,-483,587),20,12,D,Y)
    cyl('Pin',(x,-491,587),10,10,B,Y)
    for j in sides:
        cyl('Side tube',(x+j*118,-351,566),20,280,W,Y)
        cyl('Cap',(x+j*118,-490,566),14,12,D,Y)
    box('Tracker',(x,-276,728),(119,149,80),D,16)
    lens((x,-355,728),28)
    box('Radiator',(x+i*126,-46,600),(18,326,115),D,7)
    for j in range(6):
        box('Fin',(x+i*137,-179+52*j,628),(11,25,47),S,3)
    heater([(x+i*136,y,578) for y in (-177,83)],(-i,0,0))

def track(i):
    x=i*207
    cyl('Thigh',(x,0,444),79,290,D)
    cyl('Greave',(x,0,419),98,162,W)
    cyl('Joint',(x,0,339),91,234,S,X)
    bolt((x+i*117,0,339),X,28)
    outline=[(-302,16),(295,16),(366,90),(335,214),(172,314),(-87,314),(-314,171),(-358,92)]
    plate('Track',(x,0,0),outline,240,K,10,True)
    plate('Wheel bed',(x,0,0),[(u*.88,150+(v-150)*.77) for u,v in outline],250,S,6,True)
    for j,a in enumerate(outline):
        b=outline[(j+1)%len(outline)]
        u,v=V((0,*a)),V((0,*b))
        count=round((u-v).length/46)
        for k in range(count):
            p=u.lerp(v,(k+.5)/count)
            ob=box('Tread',p+V((x,0,0)),(256,(u-v).length/count-4,32),D,4)
            ob.rotation_euler.x=math.atan2(b[1]-a[1],b[0]-a[0])
    for y,z,radius in ((-247,110,51),(-102,143,90),(91,155,98),(258,128,66)):
        cyl('Roller',(x,y,z),radius,267,D,X)
        cyl('Rim',(x,y,z),radius*.77,277,W,X)
        cyl('Axle',(x,y,z),radius*.46,284,S,X)
        cyl('Hub',(x,y,z),radius*.26,292,B,X)
    bar('Blade mount',(x,-55,378),(x,-342,298),88,S)
    profile=[(-387,501),(-287,291),(-419,29),(-455,15),(-359,288),(-427,452)]
    plate('Folded blade',(x,0,0),profile,236,A,5,True)
    for j in sides:
        heater([(x+j*92,-418,426),(x+j*92,-359,288),(x+j*92,-439,66)])


def chassis182():
    shell(938)
    for i in sides:
        shoulder(i,930)
        box('Chest',(i*118,-250,1021),(227,140,231),A,22)
        for j in (0,1):
            box('Grille',(i*(169+j*30),-319,1030),(13,12,140),D,5)
        box('Spine',(i*136,267,1130),(171,175,312),D,18)
        plate('High armour',(i*137,0,0),[(64,1135),(64,1340),(105,1380),
              (309,1380),(392,1270),(392,1040),(316,977),(230,977)],229,A,16,True)
        for y in (170,220,270):
            line('Vent',[(i*137,y,1371),(i*231,y,1371),(i*251,y,1358),(i*251,y,1241)],9,S)
        for j in range(4):
            box('Rear louvre',(i*137,393,1090+j*39),(154,10,18),D,4)
        box('Hip',(i*240,0,766),(166,429,154),S,24)
        box('Shoulder cuff',(i*398,-23,870),(129,168,159),W,16)
        bar('Strut',(i*396,33,844),(i*437,269,640),73,D)
    head(958,-397,262,263,223)
    box('Bridge',(0,-294,1052),(80,130,185),S,14)
    box('Sill',(0,-207,798),(425,50,83),A,15)
    if n==382:
        box('Indicators',(0,-242,746),(187,46,75),D,9)
        for i,name in zip(sides,['Cn+4','OVR']):
            cyl(name,(i*46,-268,746),27,17,S,Y)
            cyl('Lamp',(i*46,-277,746),20,15,T if i<0 else B,Y)

def leg(i,t):
    # Negative Y is the front pair, wider stance on the rear pair.
    front=t<0
    x=i*(220 if front else 468)
    y=-409 if front else 317
    z=564
    knee=V((x,y,z))
    hip=V((i*(354 if front else 260),-93 if front else 141,854 if front else 803))
    if front: cyl('Pivot',(i*343,-93,854),60,138,D,X)
    else: cyl('Pivot',(i*263,141,803),63,112,D,X)
    rod('Thigh',hip,knee,45,D)
    rod('Sleeve',hip.lerp(knee,.14),hip.lerp(knee,.53),62,W)
    a,b=hip+V((i*53,0,-21)),knee+V((i*53,0,-21))
    rod('Piston',a,b,19,S)
    rod('Ram',a,a.lerp(b,.62),30,A)
    rod('Seal',a.lerp(b,.57),a.lerp(b,.64),33,B)
    cyl('Knee',knee,65,176,D,X)
    cyl('Hinge',knee,49,187,S,X)
    bolt((x+i*94,y,z),X,25)
    start=set(col.objects.keys())
    # Flat face, nested six-sided relief and tapered cutting edge.
    def shape(name,uv,d,depth,m,bev):
        plate(name,(0,t*d,0),[(i*u,v) for u,v in uv],depth,m,bev)
    shape('Steel edge',[(-108,523),(-79,576),(77,576),(141,207),
                        (107,0),(96,0),(-118,174)],0,89,S,3)
    shape('Blade',[(-103,530),(-72,566),(65,566),(121,213),
                   (103,25),(-109,187)],0,106,A,6)
    hexagon=[(-77,480),(-45,542),(49,542),(82,290),(33,206),(-65,276)]
    shape('Hex frame',hexagon,57,16,D,4)
    shape('Inset',[(u*.78,379+(v-379)*.83) for u,v in hexagon],66,13,W,4)
    shape('Tongue',[(-28,545),(28,545),(22,433),(0,395),(-22,433)],75,20,S,3)
    for j in sides: bolt((i*j*46,t*72,332),Y,11)
    heater([(i*u,t*54,v) for u,v in [(-90,238),(-88,193),(91,53),(103,210),(83,386)]],(0,-t,0))
    for v in (324,367,410):
        box('Blade slot',(0,-t*54,v),(113,8,17),S,4)
    angle=-i*t*radians(18)
    rot=Matrix.Rotation(angle,4,'Z')
    for o in col.objects:
        if o.name not in start:
            o.location=offset+V((x,y,0))+rot@(o.location-offset)
            o.rotation_euler=(rot.to_3x3()@o.rotation_euler.to_matrix()).to_euler()
    if n==382:
        terminal=V((x,y,0))+rot@V((i*83,t*54,386))
        return [terminal,knee+V((i*93,t*50,-66)),knee+V((i*86,t*22,15)),
                hip+V((i*89,t*16,0))], V((x,y,0))+rot@V((-i*90,t*54,238))

def circuit(paths):
    # One continuous path between successive heaters around the back.
    for i in sides:
        (a,inner),(b,back)=paths[i,-1],paths[i,1]
        line('Inter-leg',a+[(i*441,26,840),(i*397,149,796)]+b[::-1],9,H)
        line('Rear link',[back,(i*342,337,452),(i*373,340,564),(i*312,299,678),(i*234,266,789),(0,260,789)],8,H)
    line('End lamps',[paths[1,-1][1],(93,-377,449),(125,-392,564),(113,-314,684),(89,-248,746)],7,H)

def capture(start,center,turn,dx):
    # Linked camera study. Keep the actual parts together in the original model.
    rot=Matrix.Rotation(radians(turn),4,'Z')
    for ob in list(col.objects)[start:]:
        clone=ob.copy()
        study.objects.link(clone)
        clone.location=V((dx,0,0))+rot@(ob.location-offset-V(center))
        clone.rotation_euler=(rot.to_3x3()@ob.rotation_euler.to_matrix()).to_euler()

study=group('Detail views')
study.hide_viewport=True
for idx,n in enumerate([181,381,182,382]):
    offset=V(((idx-1.5)*1570,0,0))
    col=group(str(n))
    models[n]=(col,offset)
    alice=n in (181,381)
    if alice:
        chassis181()
        for i in sides:
            track(i)
            start=len(col.objects)
            turret(i)
            if n==181 and i==1: capture(start,(416,-141,608),-46,-324)
    else:
        chassis182()
        paths={}
        for i in sides:
            for t in sides:
                start=len(col.objects)
                paths[i,t]=leg(i,t)
                if n==182 and i==1 and t==-1: capture(start,(220,-409,490),-39,291)
        if n==382: circuit(paths)


def verify(n,g,origin):
    graph=bpy.context.evaluated_depsgraph_get()
    bounds=[]
    trees=[]
    names=[]
    center=origin+V((0,0,939 if n in (181,381) else 938))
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
    assert abs(low)<.1 and abs(high-(1500 if n in (181,381) else 1380))<.1 and closest>=175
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
    assert len(groups)==1, groups

bpy.context.view_layer.update()
for key,(g,origin) in models.items(): verify(key,g,origin)
def frame(key,view):
    detail=view=='arms'
    for k,(g,pos) in models.items(): g.hide_render=k!=key
    study.hide_render=not detail
    w,h=(1600,900) if detail else ((800,1000) if view=='front' else (1000,1200))
    r.resolution_x,r.resolution_y=w,h
    yaw,pitch={'front':(0,0),'stand':(35,12),'back':(146,13),'arms':(0,13)}[view]
    yaw,pitch=radians(yaw),radians(pitch)
    look=V((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
    q=look.to_track_quat('Z','Y')
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=1940 if detail else max(w,h)/.61
    if detail:
        center=V((0,0,0))
    else:
        center=models[key][1]+V((0,-46 if key in (181,381) else 0,750))
    cam.location=center+look*3600
    r.filepath='//'+('arms' if detail else f'{key}-{view}')+'.png'

frame(181,'stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=30000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=4100
        space.region_3d.view_location=(0,0,750)
        space.region_3d.view_rotation=V((.15,-1,.16)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'check' not in wanted:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'armed.blend'),compress=True)
    for key in [*models,'arms']:
        if wanted and str(key) not in wanted: continue
        for view in (('arms',) if key=='arms' else ('stand','front','back')):
            frame(key,view)
            bpy.ops.render.render(write_still=True)

