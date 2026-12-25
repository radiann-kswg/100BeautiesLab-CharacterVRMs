"""Blender --background --factory-startup --python rough.py [-- 60 82 ...]
Build all thirteen pairs. Optional numbers limit only the PNGs to refresh.
Coordinates in mm, looking down +Y. Core blocks are independent volume studies.
"""
import json, sys, math
from math import sin, cos, radians, pi
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V

out = Path(__file__).resolve().parent
spec = json.loads((out.parents[1]/'WIP09/Source/design-spec.json').read_text('utf8'))['models']
bases = {60:'20',82:'07',89:'112',93:'11',124:'14',189:'273',225:'30',280:'27',381:'181',382:'182'}
bases.update({23:'07',50:'20',53:'00'})
heights = {60:620,82:620,89:600,93:610,124:740,189:600,225:620,280:620,
           381:580,382:520,23:620,50:620,53:620}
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
sc.cycles.samples = 8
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

A=material('Armor',(.74,.755,.77))
D=material('Frame',(.021,.029,.043),.37)
B=material('Input',(.85,.43,.067),.55)
P=material('Logic',(.32,.103,.66),.23)
T=material('Output',(.008,.55,.53),.22,.25)

def place(data,label,pos,mat,bevel=0):
    o=bpy.data.objects.new(str(n)+' '+label,data)
    col.objects.link(o)
    o.location=offset+V(pos)
    data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new('Chamfer','BEVEL')
        mod.width=bevel
        mod.segments=2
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

def socket(p,axis=Y):
    cyl('Socket',p,21,22,D,axis)
    ring('Output',V(p)-V(axis)*10,16,6,T,axis)

sides=(-1,1)
def body():
    hh,hw=s['head_h'],s['head_w']
    z=h-hh/2
    cyl('Neck',(0,0,(top+h-hh)/2),53,h-hh-top+32)
    box('Head',(0,0,z),(hw,150,hh),A,hh*.21)
    box('Visor',(0,-73,z-5),(hw*.92,22,32 if n==381 else 45),D,9)
    cyl('Eye',(0,-87,z-5),11 if n==381 else 15,11,T,Y)
    if n==60:
        for side in sides:
            box('Bank',(side*94,0,c),(88,172,th),A,16)
        for level in (lo+13,top-13):
            box('Bridge',(0,0,level),(174,135,27),D)
    elif n==82:
        box('Spine',(0,20,c),(194,122,th),D)
        for k in sides:
            z=c+k*61
            box('Adder',(0,0,z),(w,depth,103),A,17)
            box('Sum',(0,-101,z),(144,23,71),D)
            box('Sum window',(0,-114,z),(116,12,49),P)
            for j in sides:
                cyl('AB',(100*j,-103,z),14,26,B,Y)
        line('Carry',[(0,84,c-61),(0,121,c-61),(-153,121,c-61),
                      (-165,93,c-61),(-165,-66,c-61),(-165,-87,c-40),
                      (-165,-87,c+43),(-140,-87,c+61)],12,P)
        for j,m in [(-1,B),(1,T)]:
            cyl('Carry terminal',(0,-85,c+j*116),15,46,m)
    else:
        box('Chest',(0,0,c),(w,depth,th),A,22 if n!=382 else 14)
    box('Hip',(0,0,lo-20),(w*.86,150,54),D,13)
    for j in sides:
        if n==382:
            box('Side',(j*139,0,c+20),(58,154,85),A,11)
            continue
        x=j*(s['width']/2-46)
        reach=121 if n==60 else 112 if n==381 else th+20
        high=top-36
        box('Arm link',(x,0,high-reach*.44),(53,76,reach),D,12)
        box('Shoulder',(x-j*9,0,high),(138 if n==381 else 110,142,98),A,25)
        if n==381:
            box('Hand',(x,-50,high-82),(72,89,59),A,12)
        else:
            box('Hand',(x,-12,high-reach+39),(77,106,88),A,16)
        if n==280:
            cyl('Parity',(x,-75,high),26,20,T,Y)
        if n in (23,50) and j==-1:  # Machine right, viewer left
            for dz in (-24,24):
                socket((x,-73,high-reach+39+dz))
        if n==60:
            for dz in (-24,24):
                socket((x,-73,high-reach+57+dz))
            for i in range(4):
                xx=j*(62+20*i)
                line('Input',[(xx,0,top-9),(xx,-78,top+5),(xx,-98,top-16),
                              (xx,-98,c-33),(xx,-83,c-58)],7,B)
            box('Term',(94*j,-88,c-58),(77,21,41),P)
    if n==23:
        box('Gate bed',(0,-100,c),(271,27,183),D)
        for j in sides:
            for i in range(4):
                x=j*(28+i*28)
                line('Input',[(x,-78,top-8),(x,-123,c+76),(x,-123,c-75)],8,B)
            box('Strobe post',(j*126,-126,c),(22,46,148),P)
            cyl('Pivot',(j*126,-151,c),15,16,A,Y)
        box('Strobe beam',(0,-139,c),(248,27,39),P)
        box('Latch',(0,-154,c),(32,20,62),A)
    if n==50:
        for j in sides:
            x=j*70
            box('Branch bed',(x,-96,c),(128,24,185),D)
            for arm in sides:
                for pair in sides:
                    u=x+arm*39+pair*10
                    line('Input pair',[(u,-81,c+99),(u,-121,c+70),
                         (u,-121,c+42),(x+pair*8,-121,c-6)],8,B)
            cyl('Merge',(x,-121,c-6),22,40,P,Y)
            cyl('Stem',(x,-121,c-42),14,78,P)
            box('End',(x,-110,c-81),(61,43,21),A)
    if n==53:
        cyl('Collector',(0,-105,c),84,40,D,Y)
        cyl('Confluence',(0,-132,c),60,44,P,Y)
        for j in sides:
            socket((26*j,-161,c))
    if n in (89,189,280):
        count=3 if n==280 else 4
        pitch=50 if count==3 else 38
        box('Window bed',(0,-96,c),(185,18,174),D)
        for i in range(count):
            for j in range(count):
                box('Cell',((i-(count-1)/2)*pitch,-108,c+(j-(count-1)/2)*pitch),
                    (pitch-7,13,pitch-7),P,4)
        if n==189:
            line('Input',[(-106,-96,c+66),(-106,-96,c-67),(-106,-80,c-67),
                          (106,-80,c-67),(106,-96,c-67),(106,-96,c+66)],7,B)
        else:
            for j in sides:
                box('Input',(j*106,-95,c),(12,14,133),B,4)
    if n==93:
        cyl('Ring mount',(-102,0,z),20,56,D,X)
        ring('Divide 2',(-146,0,z),48,12,P)
        box('Counter',(0,-94,c),(195,22,163),D)
        cyl('Single',(-56,-109,c+44),19,18,P,Y)
        for i in range(3):
            box('Stage',(12,-110,c+44-44*i),(31*2**i,18,26),P,5)
        line('Clear',[(-96,-99,c-56),(-96,-110,c+10),(-56,-110,c+10),(-56,-110,c+37)],6,B)
    if n==124:
        for j in sides:
            x=65*j
            box('Channel',(x,-96,c),(121,20,190),D)
            cyl('Dial',(x,-113,c+33),52,32,P,Y)
            bar('Pointer',(x,-130,c+33),(x+j*20,-130,c+60),10,B)
            for z1 in (-38,-66):
                box('Plate',(x,-119,c+z1),(91,47,12),B,3)
            box('Exit',(x,-105,c-88),(35,19,14),T)
    if n==225:
        box('Bus',(0,-96,c),(219,18,th),D)
        for i in range(-2,3):
            x=i*41
            line('Write',[(x,89,top-34),(x,101,top+9),(x,-85,top+9),(x,-116,top-19)],12,B)
            box('FIFO',(x,-116,c+2),(27,28,th-36),P,6)
            box('Read',(x,-112,lo+3),(29,34,36),T,7)
        for j in sides:
            cyl('Ready',(j*121,-96,c+j*58),12,19,T,Y)
    if n==381:
        box('ALU',(0,-89,c+10),(216,21,111),D,10)
        for j in sides:
            for i in range(4):
                x=j*(20+23*i)
                line('AB',[(x,-96,c+52),(x,-110,c+41),(x,-110,c-18+9*i)],7,B)
            socket((j*52,94,c), (0,-1,0))
        box('Logic',(0,-103,c-33),(110,22,27),P)
        for i in (-1,0,1):
            box('Select',(i*24,-74,z+34),(11,11,37),B,3)
    if n==382:
        box('Logic bed',(0,-94,c),(183,22,118),D,17)
        box('Logic',(0,-107,c),(138,16,87),P,16)
        for j in sides:
            box('Input',(j*81,-109,c),(11,17,58),B)
def undercarriage():
    if n==381:
        cyl('Axle',(0,8,150),44,298,D,X)
        box('Drive',(0,8,190),(142,143,147),D,18)
        for j in sides:
            cyl('Tire',(137*j,8,150),150,36,D,X,8)
            bm=bmesh.new()
            bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=145)
            bmesh.ops.scale(bm,vec=(.58,1,1),verts=list(bm.verts))
            for face in bm.faces: face.smooth=True
            solid(bm,'Wheel shell',(143*j,8,150),A)
            cyl('Hub',(226*j,8,150),32,14,T,X)
            bar('Stay',(24*j,55,155),(24*j,118,20),19)
            cyl('Roller',(24*j,118,20),20,16,D,X)
        return
    if n==225:
        bar('Fork',(0,48,lo),(0,134,58),49)
    if n in (124,189,225):
        for wheel in s['wheels']:
            cyl('Wheel',wheel['centre'],wheel['r'],wheel['w'],D,X,5)
    joints=[]
    for i,leg in enumerate(s['legs'].values()):
        hip,knee,ankle=[V(leg[k]) for k in ('hip','knee','ankle')]
        # Move the torso intact. Keep the feet and scale joint heights above the ankle.
        knee.z-=drop*(knee.z-ankle.z)/(hip.z-ankle.z)
        hip.z-=drop
        x,y,z=ankle
        if n==60:
            x*=1.29
            ankle.x=x
            knee.x=x*.91
        if n==225:
            knee.x*=.84
        if n==53:
            knee.x*=1.36
            ankle.x*=1.44
            x=ankle.x
            j=1 if x>0 else -1
            for q in (-9,9):
                if y>0:
                    path=[(j*(162+q),y,177),(j*(162+q),-111,c+50),
                          (j*(118+q),-133,c+65),(j*(33+q),-133,c+20)]
                else:
                    path=[(j*(103+q),-147,175),(j*(103+q),-133,c-71),
                          (j*(33+q),-133,c-20)]
                line('Leg input',[knee+V((q,0,0))]+path,8,B)
        if n==382:
            hip.x*=.73
            hip.y*=.7
            hip.z+=17
        bar('Thigh',hip,knee,62 if n!=82 else 82)
        if n==280:
            bar('Strut',knee,ankle,68,A)
            cyl('Pod',(x,y,52),72,96,A,Z,14)
            cyl('Hover',(x,y,9),63,18,T)
            box('Inlet bed',(x,y-64,56),(94,24,59),D)
            for j in (-1,0,1):
                cyl('Intake',(x+29*j,y-78,56),11,16,B,Y)
        elif n==93:
            for k in range(3):
                start=knee.lerp(ankle,k*.31)
                end=knee.lerp(ankle,(k+1)*.31)
                bar('Stage '+str(k+1),start,end,63+k*23,(A,P,A)[k])
            cyl('Omni',ankle,42,33,D,s['wheels'][i]['axis'])
            box('Output',knee.lerp(ankle,.78)+V((0,-53,0)),(38,22,20),T)
            joints.append(knee)
        elif n in (53,89,189):
            bar('Shin',knee,ankle,s['shin_w'],A)
            sign=1 if y>0 else -1
            if n==53:
                box('Foot',(x,y,21),(112,120,42),D)
                cyl('Knee',knee,46,95,P,Y)
            elif n==89:
                box('Foot',(x,y,21),(103,118,42),D)
                ring('Open end',(x,y+sign*51,98),29,9,T,Y,281)
            else:
                box('Gate',(x,y+sign*55,121),(76,22,40),T,6)
        elif n==382:
            bar('Shin',knee,ankle,87,A)
            box('Foot',(x,y,25),(99,106,50),D)
            cyl('Joint',knee,52,46,D)
            joints.append(knee)
        else:
            bar('Shin',knee,ankle,s['shin_w'],A,108)
            if n==124:
                box('Toe',(x,-54,23),(95,116,46),D)
                bar('Heel',(x,12,50),(x,72,32),32)
            elif n==225:
                box('Truck',(x,0,60),(106,138,46),A)
            else:
                box('Foot',(x,-13,21),(131,157,42),D)
            if n==82:
                box('Slide',(x,-54,95),(83,21,100),D)
                box('Piston',(x,-67,95),(43,18,79),A)
            if n==60:
                box('Leg rail',(x,-59,94),(55,22,94),D)
    if n==93:
        line('Ripple',[joints[1],(88,-43,156),joints[0],(-88,-43,156),joints[2]],11,P)
    if n==382:
        # Front left to rear left, rear right, then front right (machine coordinates).
        line('Carry',[joints[1],(175,-159,172),(216,-122,172),(216,122,172),
              joints[3],(141,158,172),(-141,158,172),joints[2],(-216,122,172),
              (-216,-122,172),joints[0],(-156,-159,172)],12,P)
        box('Terminal',(-156,-160,172),(87,25,54),D)
        for j in sides:
            cyl('Flag',(-156+20*j,-175,172),14,16,T,Y)

# Solid wedges, with recessed frame visible between adjoining volumes.
def wedge(label,a,b,low,high,m,radius=175):
    a,b,low,high=map(radians,(a+1,b-1,low+.85,high-.85))
    u,v=max(2,math.ceil((b-a)*14)),max(2,math.ceil((high-low)*14))
    verts,faces=[],[]
    for j in range(v+1):
        lat=low+(high-low)*j/v
        for i in range(u+1):
            lon=a+(b-a)*i/u
            verts.append((radius*cos(lat)*sin(lon),-radius*cos(lat)*cos(lon),radius*sin(lat)))
            k=len(verts)-1
            if i*j: faces.append((k-u-2,k-u-1,k,k-1))
    outer=len(faces)
    center=len(verts)
    verts.append((0,0,0))
    edge=list(range(u))+[j*(u+1)+u for j in range(v)]+list(range(center-1,center-u-1,-1))+[j*(u+1) for j in range(v,0,-1)]
    for x,y in zip(edge,edge[1:]+edge[:1]): faces.append((center,y,x))
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(verts,[],faces)
    for f in list(mesh.polygons)[:outer]: f.use_smooth=True
    place(mesh,label,(0,0,0),m)

def core():
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=155)
    solid(bm,'Frame',(0,0,0),D)
    for j in (-1,1):
        a,b=sorted((0,180*j))
        wedge('Crown',a,b,48,90,A)
        a,b=sorted((36*j,180*j))
        wedge('Head',a,b,22,48,A)
    wedge('Brow',-36,36,39,48,A)
    wedge('Visor',-36,36,27,39,D,169)
    wedge('Eye',-6,6,28,38,T,175)
    wedge('Chin',-36,36,22,27,A)
    for j in sides:
        a,b=sorted((48*j,125*j))
        wedge('Wheel' if n==381 else 'Arm' if n!=382 else 'Flank',a,b,-24,22,A,
              160 if n in (23,50) and j==-1 else 175)
        a,b=sorted((125*j,180*j))
        wedge('Back',a,b,-24,22,D if n in (225,381) else A)
    if n in (89,189,280):
        count=3 if n==280 else 4
        for j in sides:
            wedge('Input',*sorted((33*j,48*j)),-24,22,B)
        for i in range(count):
            for k in range(count):
                wedge('Memory',-33+66*i/count,-33+66*(i+1)/count,-24+46*k/count,-24+46*(k+1)/count,P)
    elif n==82:
        for z1,z2 in [(-24,-1),(-1,22)]:
            wedge('Adder',-30,30,z1,z2,P)
            wedge('AB',30,48,z1,z2,B)
        wedge('Carry',-48,-30,-24,22,P)
    elif n in (23,50,53):
        for j in sides:
            a,b=sorted((0,48*j))
            if n==23:
                for k in range(4):
                    for low,high in [(-24,-7),(5,22)]:
                        wedge('Input',a+12*k,a+12*(k+1),low,high,B)
                wedge('Strobe',a,b,-7,5,P)
            elif n==50:
                for k in range(2):
                    wedge('Branch',a+24*k,a+24*(k+1),-1,22,B)
                wedge('Merge',a,b,-24,-1,P)
            else:
                for low,high in [(-24,-1),(-1,22)]:
                    wedge('Leg input',*sorted((19*j,48*j)),low,high,B)
                wedge('Collector',*sorted((0,19*j)),-24,22,P,160)
            if n==53 or j==-1:
                lon=radians(j*9 if n==53 else -64)
                for lat in ([-1] if n==53 else [-11,9]):
                    lat=radians(lat)
                    axis=V((sin(lon)*cos(lat),-cos(lon)*cos(lat),sin(lat)))
                    cyl('Socket',axis*163,19,16,D,axis,1)
                    ring('Output',axis*171,12,3,T,axis)
    else:
        patterns={60:[T,B,P,D,P,B,T],93:[B,P,A,P,P,P],124:[A,P,B,B,P,A],
                  225:[P]*5,381:[B]*4+[P]+[B]*4,382:[B,P,P,T,T]}
        slots=patterns[n]
        for i,m in enumerate(slots):
            a=-48+96*i/len(slots)
            b=-48+96*(i+1)/len(slots)
            if n==225:
                wedge('Write',a,b,10,22,B)
                wedge('Read',a,b,-24,-13,T)
                wedge('FIFO',a,b,-13,10,P)
            else:
                wedge('Chest',a,b,-24,22,m,159 if m==D else 175)
    count=len(s['legs'])
    start=-60 if count==3 else -180
    for i in range(count):
        a=start+360*i/count
        b=a+360/count
        if n==189:
            wedge('Gate',a,b,-36,-24,T)
            for left in (a,a+45):
                wedge('Wheel',left,left+45,-90,-36,D)
        else:
            wedge('Wheel' if n==381 else 'Leg',a,b,-67,-24,A)
            wedge('End',a,b,-90,-67,T if n in (280,89,93) else D)
pairs={}
for i,(n,base) in enumerate(bases.items()):
    s=spec['7274IS'+base]
    h=heights[n]
    drop=s['height']-h
    w,th,depth=[s[k] for k in ('torso_w','torso_h','torso_d')]
    c=s['core_centre'][2]-drop
    lo,top=c-th/2,c+th/2
    root=group('IS'+str(n))
    root['base']=base
    root['height_mm']=h
    for mode in ('stand','core'):
        offset=V(((i-6)*1100,0,0 if mode=='stand' else -337))
        col=group(str(n)+' '+mode,root)
        pairs[n,mode]=(col,offset)
        if mode=='stand':
            body()
            undercarriage()
        else:
            core()
        print(n,mode,len(col.objects),flush=True)

# Silhouette studies only. Negative X points towards the viewer at the muzzle.
def weapon(split,side=0):
    rear=400 if split else 550
    nose=-rear
    hub=-16 if split else -35
    radius=64 if split else 112
    cyl('Hip', (hub,0,0),radius+6,110,D,X,10)
    cyl('Cuff',(hub-47,0,0),radius+10,34,P,X,6)
    for index in range(4 if split else 8):
        angle=(index+.5)*pi/(2 if split else 4)
        y,z=[v*(35 if split else 78) for v in (sin(angle),cos(angle))]
        cyl('Input barrel',((nose+hub)/2,y,z),21,hub-nose-4,B,X)
        cyl('Tip',(nose+26,y,z),24,48,D,X,4)
        cyl('Lip',(nose+5,y,z),21,8,B,X,2)
        cyl('Inset',(nose+1,y,z),15,2,D,X,0)
    for x in (nose+95,hub-124):
        cyl('Band',(x,0,0),radius,34,D,X,5)
        cyl('Stripe',(x,0,0),radius+2,16,A,X)
    if not split:
        cyl('Shaft',((nose+hub+68)/2,0,0),38,hub-nose-68,D,X)
    # Reuse the white shins, inset rails and violet terminals of 60.
    for j in sides:
        y=j*(53 if split else 93)
        box('Shin',(105,y,0),(249,49,99 if split else 147),A,17)
        box('Leg rail',(126,y+j*25,0),(150,14,40 if split else 83),D)
        box('Term',(36,y+j*29,0),(39,24,76),P)
        for i in range(4 if not split else 2):
            dz=(i-(.5 if split else 1.5))*20
            box('Input',(120,y+j*34,dz),(97,10,10),B)
    box('Spine',((rear+hub-10)/2,0,0),(rear-hub-10,112,112),D,15)
    if split:
        box('Shoulder',(rear-88,0,9),(176,123,121),A,22)
        box('Half visor',(rear-72,side*59,12),(130,19,38),D)
        bar('Bank',(228,0,-36),(288,0,-166),72,A,88)
        box('Hand',(286,0,-163),(102,98,63),D,12)
        for j in sides:
            socket((286+j*23,-side*58,-162),(0,side,0))
    else:
        box('Head',(rear-90,0,16),(180,150,150),A,30)
        box('Visor',(rear-90,-73,11),(166,22,45),D,9)
        cyl('Eye',(rear-90,-87,11),15,11,T,Y)
        for j in sides:
            box('Bank',(334+j*106,0,-124),(78,104,210),A,16)
        box('Bridge',(334,0,-216),(245,94,42),D)
        box('Hand',(441,-51,-127),(79,46,119),D)
        for j in sides:
            socket((441,-81,-127+j*25))

n=60
root=bpy.data.collections['IS60']
for mode,center in [('gatling',(-850,0,-1000)),('twin',(850,0,-1000))]:
    offset=V(center)
    col=group('60 '+mode,root)
    pairs[n,mode]=(col,offset.copy())
    if mode=='gatling':
        weapon(False)
    else:
        for side in sides:
            offset=V(center)+V((0,side*490,0))
            weapon(True,side)

def frame(n,view):
    is_core=view=='core'
    armed=view in ('gatling','twin')
    target,origin=pairs[n,'stand' if view=='front' else view]
    for g,pos in pairs.values(): g.hide_render=g!=target
    width,height=(1500,900) if armed else {'core':(700,700),'stand':(1000,1200),'front':(800,1000)}[view]
    r.resolution_x,r.resolution_y=width,height
    yaw,pitch=(0,0) if view=='front' else (radians(30),radians(10))
    if armed: pitch=radians(20)
    look=V((-sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
    q=look.to_track_quat('Z','Y')
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=404 if is_core else max(width,height)/1.15
    center_y={'core':0,'twin':-46,'gatling':-37}.get(view,(height/2-65)/1.15)
    cam.location=origin+look*2600+(q@V((0,center_y,0)))
    r.filepath='//'+str(n)+'-'+view+'.png'

frame(60,'stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=30000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=10200
        space.region_3d.view_rotation=V((0,-1,.1)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'rough.blend'),compress=True)
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for n in bases:
    if wanted and str(n) not in wanted: continue
    for view in (('stand','front','core','gatling','twin') if n==60 else ('stand','front','core')):
        frame(n,view)
        bpy.ops.render.render(write_still=True)
