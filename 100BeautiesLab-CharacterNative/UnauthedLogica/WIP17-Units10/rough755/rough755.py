"""755IU volume studies in mm. Blender --background --factory-startup --python rough755.py
Optional -- ID1 LE2 ... limits only the images. Studio and primitives from ../rough/rough.py.
"""
import sys
from math import sin, cos, radians, pi
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V, Matrix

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

G=material('Glass',(.74,.755,.77),.1)
bs=G.node_tree.nodes.get('Principled BSDF')
bs.inputs['Roughness'].default_value=.13
edge=G.node_tree.nodes.new('ShaderNodeLayerWeight')
edge.inputs['Blend'].default_value=.32
G.node_tree.links.new(edge.outputs['Fresnel'],bs.inputs['Alpha'])
sc.cycles.transparent_max_bounces=12

# Ellipse sections (height, x radius, y radius, x shift, y shift).
def shell(label,p,rows,m=A,axis=Z,loop=False):
    count=48
    verts=[]
    faces=[]
    for z,rx,ry,*move in rows:
        x,y=move or (0,0)
        for i in range(count):
            a=i*2*pi/count
            verts.append((x+rx*cos(a),y+ry*sin(a),z))
    for k in range(len(rows) if loop else len(rows)-1):
        for i in range(count):
            u=k*count
            v=(u+count)%len(verts)
            j=(i+1)%count
            faces.append((u+i,u+j,v+j,v+i))
    if not loop:
        faces.extend([tuple(reversed(range(count))),tuple(range(len(verts)-count,len(verts)))])
    me=bpy.data.meshes.new(label)
    me.from_pydata(verts,[],faces)
    for f in me.polygons:
        f.use_smooth=len(f.vertices)==4
    o=place(me,label,p,m)
    o.rotation_euler=V(Z).rotation_difference(V(axis)).to_euler()
    return o

def oval(label,p,rx,ry,rz,m=D):
    return shell(label,p,[(-rz,.5,.5)]+[(rz*sin(i*pi/32),rx*cos(i*pi/32),ry*cos(i*pi/32))
                                for i in range(-15,16)]+[(rz,.5,.5)],m)

def cap(p,r,h,axis=Z,m=A):
    shell('Cup',p,[(0,.94*r,.94*r),(4,r,r)]+
          [(5+(h-5)*sin(i*pi/24),max(.5,r*cos(i*pi/24)),max(.5,r*cos(i*pi/24)))
           for i in range(1,13)],m,axis)

def palm(p,port=False):
    x,y,z=p
    box('Contact plate',p,(60,26,82),D,8)
    if port:
        for s in sides:
            socket((x,y-17,z+s*20))
    else:
        for s in sides:
            for i in range(4):
                box('Pad',(x+12*i-18,y-14,z+s*14),(7,5,16),B,2)

def legs(quad):
    for s in sides:
        for j in (sides if quad else [0]):
            x=s*(80 if not quad else 87 if j<0 else 157)
            y=95*j
            foot=V((x,y,0))
            hip=V((s*75,j*46,278))
            knee=V((x,y,140))
            line('Leg link',[hip,knee],22,D)
            oval('Hip',hip,31,33,34)
            shift=hip.x-x
            shell('Upper petal',foot,[(75,13,17),(135,32,38),(202,38,42,shift*.34,-j*13),
                  (255,29,34,shift*.71,-j*32),(283,12,19,shift,-j*48),(287,4,5,shift,-j*48)])
            shell('Lower petal',foot,[(0,11,16),(15,17,22),(68,31,38),(116,39,45),(140,35,37)],D)
            for d in sides:
                shell('Split shell',foot,[(0,6,18,d*6,0),(25,13,29,d*10,0),
                      (86,22,47,d*19,0),(126,23,49,d*22,0),(159,16,40,d*30,1),
                      (191,8,23,d*37,2),(204,2,5,d*41,4)])
            if quad:
                count=3 if (s,j)==(-1,-1) else 2
                for i in range(count):
                    u=(i-(count-1)/2)*15
                    path=[(x+u,y-26,207)]
                    if j>0:
                        path.extend([(s*147+u,-52,297),(s*116+u,-111,399),
                                     (s*78+u,-116,414),(s*22+u,-127,370)])
                    else:
                        path.extend([(x+u,-150,248),(s*78+u,-150,289),(s*23+u,-126,327)])
                    line('Leg input',path,5.4,B)

def head():
    cyl('Neck',(0,0,459),46,55)
    cyl('Collar',(0,0,456),55,11,A)
    shell('Lower rim',(0,0,470),[(0,78,78),(4,89,89),(15,90,90)])
    cyl('Visor',(0,0,498),87,29)
    cyl('Eye',(0,-87,498),9,8,T,Y)
    shell('Brow',(0,0,510),[(0,89,89),(20,84,84),(24,80,80)])
    cyl('Seal',(0,0,534),77,7,D)
    if n=='ID1':
        shell('Glass dome',(0,0,535),[(0,76,76),(39,76,76)]+
              [(39+76*sin(i*pi/32),max(.5,76*cos(i*pi/32)),max(.5,76*cos(i*pi/32))) for i in range(1,17)],G)
        for x in (-45,-15,15,45):
            cyl('Tube base',(x,-7,542),14,14,D)
            shell('Tube',(x,-7,545),[(0,13,13),(49,13,13),(56,10,10),(59,4,4)],G)
            line('Filament',[(x+10*cos(i*pi/16),-13,572+23*sin(i*pi/16)) for i in range(33)],2.6,B)
            cyl('Contact',(x,-7,549),3,14,B)
            cyl('Anode',(x,-7,577),2,65,B)
    else:
        cap((0,0,536),77,84)
        ring('Rim',(0,0,544),76,2.6,D,Z)

def chest():
    if n=='LD1':
        shell('Through bore',(0,0,348),[(z,r,r) for z,r in
              [(-78,54),(-73,79),(-51,110),(0,127),(51,110),(73,79),(78,54),
               (68,48),(-68,48)]],D,Y,True)
        ring('Bore lip',(0,-77,348),51,5,A)
        for s in sides:
            x=s*92
            oval('Bank',(x,-57,348),38,30,86,A)
            for i in range(4):
                u=x+(i-1.5)*15
                line('Input',[(u,-39,407),(u,-90,390),(u,-94,298),(u,-68,288)],5.4,B)
            box('Terminal',(x,-79,294),(63,33,19),P,7)
            box('Side dock',(s*136,-26,348),(46,69,90),D,15)
            for d in sides:
                socket((s*137,-64,348+d*21))
        return
    oval('Body',(0,0,348),123,105,119)
    if n=='ID1':
        box('Panel',(0,-88,365),(111,53,152),A,19)
        box('BCD',(0,-115,400),(82,9,32),D,5)
        for i in range(4):
            box('Input',(i*18-27,-120,400),(7,5,17),B,2)
        for z,xs in [(364,(-10,10)),(352,(-28,28)),(334,(-40,-10,10,40)),(318,(-26,26))]:
            for x in xs:
                cyl('Output socket',(x,-115,z),7.5,4,D,Y,1)
                ring('Bead',(x,-117,z),6.7,1.1,T)
    elif n=='LE2':
        for s in sides:
            for i in range(4):
                x=s*(17+21*i)
                line('Input',[(x,-36,425),(x,-110,404),(x,-111,301),(x,-46,276)],6.5,B)
            box('Post',(s*97,-86,351),(22,53,132),A)
            cyl('Hinge',(s*97,-122,352),17,32,D,Y)
            cyl('Pivot',(s*97,-139,352),9,7,A,Y)
        box('Common strobe',(0,-124,352),(193,19,31),P,7)
        box('Catch',(0,-133,352),(24,16,53),A,6)
    elif n=='LR1':
        for s in sides:
            x=s*59
            for d in sides:
                for u in (-8,8):
                    a=x+33*d+u
                    line('Input pair',[(a,-22,403),(a,-107,426),(a,-114,388),
                                        (x+u,-114,352)],6,B)
            cyl('Junction',(x,-99,350),20,52,P,Y)
            cyl('Downpipe',(x,-113,319),12,65,P)
            box('End',(x,-80,286),(45,85,17),A,6)
    else:
        cyl('Collector',(0,-99,348),62,58,P,Y,7)
        cyl('Dock',(0,-129,348),47,22,D,Y)
        for s in sides:
            socket((s*21,-144,348))

def unit(armed=False):
    head()
    chest()
    legs(n=='LR3')
    for s in sides:
        shoulder=V((s*144,0,409))
        cyl('Axle',(s*117,0,408),19,71,B,X)
        oval('Joint',shoulder,33,33,33)
        normal=V((s*.42,0,1)).normalized()
        cap(shoulder,59,64,normal)
        ring('Shoulder rim',shoulder+normal*4,56,3,D,normal)
        port=s==-1 and n in ('LE2','LR1')
        holding=armed and (port or n=='LR3')
        p=V((s*(233 if holding else 181),-88 if holding else -23,308 if holding else 254))
        wrist=p+V((0,0,42))
        oval('Wrist',wrist,13,13,15,A)
        line('Brass arm',[shoulder,wrist],7,B)
        palm(p,port)


def core():
    # Folded envelope study, independent of the standing rig.
    oval('Hull',(0,0,0),151,151,151)
    cap((0,0,9),155,160)
    box('Visor',(0,-143,34),(98,21,43),D,10)
    box('Eye',(0,-154,34),(33,6,18),T,3)
    for s in sides:
        palm((s*109,-66,-17))
        if n in ('LE2','LR1') and s==-1:
            # two contacts on machine right, facing out
            for z in (-39,-7):
                cyl('Link',(s*139,-56,z),14,8,D,X)
                ring('Link lip',(s*143,-56,z),9,2,T,X)
    if n=='ID1':
        for i in range(10):
            a=i*pi/5
            x,z=46*cos(a),-49+38*sin(a)
            depth=(158**2-x*x-z*z)**.5
            cyl('Output',(x,-depth+15,z),8,30,D,Y)
            ring('Lip',(x,-depth,z),6,1.5,T)
    if n in ('LD1','LE2'):
        for s in sides:
            for i in range(4):
                x=s*(32+13*i)
                line('Bank',[(x,-116,-79),(x,-137,-63),(x,-146,-8),(x,-126,-5)],4,B)
        if n=='LE2':
            box('Gate',(0,-148,-32),(126,13,20),P)
        else:
            ring('Bore',(0,-148,-39),22,4,A)
    if n=='LR1':
        for s in sides:
            for d in sides:
                x=s*40+d*24
                line('Branch',[(x,-123,0),(x,-150,-9),(s*38,-151,-43)],6,B)
            line('Stem',[(s*38,-151,-43),(s*38,-142,-76),(s*38,-105,-80)],8,P)
    if n=='LR3':
        for s in sides:
            for j in sides:
                z=-39+j*24
                for i in range(3 if j==s==-1 else 2):
                    line('Bank',[(s*68,-105,z+i*10),(s*65,-141,z+i*10),(s*16,-152,-35)],3.6,B)
        cyl('Dock',(0,-146,-35),27,22,P,Y)
        for s in sides:
            ring('Lip',(s*12,-157,-35),9,2,T)

def weapon(split):
    # Negative X muzzle. Identical geometry for free and equipped studies.
    length=800 if split else 1100
    nose=-length/2
    end=-nose
    radius=68 if split else 110
    oval('Breech',(44,0,0),123,radius,radius)
    cyl('Collar',(-45,0,0),radius,59,D,X,9)
    cyl('Logic',(-53,0,0),radius+2,18,P,X)
    for i in range(4 if split else 8):
        a=(i+.5)*pi/(2 if split else 4)
        y,z=[k*(37 if split else 76) for k in (sin(a),cos(a))]
        cyl('Input barrel',((nose-42)/2,y,z),18,-nose-46,B,X)
        cyl('Tip',(nose+27,y,z),22,46,D,X)
        cyl('Muzzle',(nose+6,y,z),19,10,B,X,1)
        cyl('Bore',(nose+1.5,y,z),14,3,D,X,0)
    for x in (nose+85,-162):
        cyl('Band',(x,0,0),radius-6,35,D,X,4)
        cyl('Inlay',(x,0,0),radius-4,13,A,X)
    cyl('Spindle',((end-74)/2,0,0),38 if split else 62,end-74,D,X)
    # Rounded petal shrouds and rear shoulder cup.
    for s in sides:
        y=s*(49 if split else 78)
        shell('Petal',(15,y,0),[(0,12,8),(74,51,22),(164,57,26),(236,36,14),(264,5,3)],A,X)
        line('Tie',[(60,y,0),(225,y,0),(290,0,0)],9,B)
        cyl('Tie pin',(139,y,0),12,62,D,Y)
    cap((end-83,0,0),74 if split else 96,83,X)
    cyl('Seal',(end-86,0,0),71 if split else 92,14,P,X)
    if split:
        line('Grip',[(296,0,0),(316,0,-110)],23,D)
        oval('Grip end',(316,0,-100),31,32,26,A)
        box('Contact',(300,0,-64),(63,98,52),D)
        for s in sides:
            for i in range(4):
                box('Pad',(282+12*i,s*49,-65),(7,5,19),B,1)
    else:
        oval('Housing',(353,0,0),135,99,104)
        for s in sides:
            line('Yoke',[(248+s*86,0,-12),(248+s*86,0,-149),(248,0,-149)],24,A)
        box('Connector',(292,86,0),(82,59,98),D,12)
        for s in sides:
            cyl('Prong',(292,123,20*s),12,26,T,Y)

def transform_since(start,position,angle=0):
    rot=Matrix.Rotation(radians(angle),3,'Z')
    for obj in list(col.objects)[start:]:
        obj.location=offset+V(position)+rot@(obj.location-offset)
        obj.rotation_euler=(rot@obj.rotation_euler.to_matrix()).to_euler()

def mounted():
    unit(True)
    if n=='LE2':
        k=len(col.objects)
        weapon(False)
        transform_since(k,(-525,-249,308))
    else:
        for s in sides:
            k=len(col.objects)
            weapon(True)
            angle=36 if s==-1 else 160
            anchor=V((233*s,-88,308))
            grip=V((300,0,-64))
            pos=anchor+V((0,-83,0))-Matrix.Rotation(radians(angle),3,'Z')@grip
            transform_since(k,pos,angle)
            line('Clasp',[anchor,anchor+V((0,-83,0))],14,D)
        # Show the stored LD1 core seated in front of the collector.
        k=len(col.objects)
        folded_ld1()
        transform_since(k,(0,-272,348))

def folded_ld1():
    global n
    n='LD1'
    core()
    n='LR3'

def points(objects):
    for ob in objects:
        if ob.type=='MESH':
            for v in ob.data.vertices:
                yield ob.matrix_world@v.co-offset

studies={}
def begin(mode,pos):
    global col,offset
    offset=V(pos)
    col=group(n+' '+mode,root)
    studies[n,mode]=(col,offset)

units=['ID1','LD1','LE2','LR1','LR3']
for i,n in enumerate(units):
    root=group(n)
    x=(i-2)*800
    begin('stand',(x,0,0))
    unit()
    bpy.context.view_layer.update()
    zs=[p.z for p in points(col.objects)]
    print(n,'height',min(zs),max(zs),flush=True)
    assert abs(min(zs))<.01 and abs(max(zs)-(650 if n=='ID1' else 620))<.01
    begin('core',(x,0,-270))
    core()
    bpy.context.view_layer.update()
    # Include the full bevel of each wire in the radial check.
    dg=bpy.context.evaluated_depsgraph_get()
    diameter=0
    for obj in col.objects:
        evaluated=obj.evaluated_get(dg)
        mesh=evaluated.to_mesh()
        diameter=max(diameter,2*max((obj.matrix_world@v.co-offset).length for v in mesh.vertices))
        evaluated.to_mesh_clear()
    print(n,'core bounding diameter',diameter,flush=True)
    assert diameter<=350, (n,diameter)
    if n=='LD1':
        for mode in ('gatling','twin'):
            begin(mode,(-920,0,-900 if mode=='gatling' else -1560))
            split=mode=='twin'
            for side in (sides if split else [0]):
                k=len(col.objects)
                weapon(split)
                bpy.context.view_layer.update()
                xs=[v.x for v in points(list(col.objects)[k:])]
                print(mode,side,'length',max(xs)-min(xs),flush=True)
                assert abs(max(xs)-min(xs)-(800 if split else 1100))<.01
                transform_since(k,(0,side*155,side*134))
    if n in ('LE2','LR3'):
        begin('armed',(1250 if n=='LE2' else 820,0,-1230 if n=='LE2' else -2100))
        mounted()

bpy.context.view_layer.update()
def frame(n,view):
    global offset
    target,offset=studies[n,'stand' if view=='front' else view]
    for g,pos in studies.values():
        g.hide_render=g!=target
    width,height={'stand':(1000,1200),'front':(800,1000),'core':(700,700),
                  'armed':(1700,1200)}.get(view,(1500,900))
    r.resolution_x,r.resolution_y=width,height
    yaw,pitch=(0,0) if view=='front' else (radians(30),radians(10))
    if view in ('gatling','twin'): pitch=radians(20)
    look=V((-sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
    q=look.to_track_quat('Z','Y')
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=max(width,height)/1.15
    center=V((0,0,0))
    if view in ('stand','front'):
        center.y=(height/2-65)/1.15
    else:
        proj=[q.inverted()@v for v in points(target.objects)]
        for i in (0,1):
            axis=[p[i] for p in proj]
            center[i]=(min(axis)+max(axis))/2
            assert (max(axis)-min(axis))*1.15 < (width,height)[i]-12,(n,view,i)
    cam.location=offset+look*2600+q@center
    r.filepath='//'+n+'-'+view+'.png'

frame('ID1','stand')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=30000
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
        space.region_3d.view_distance=3350
        space.region_3d.view_location=(0,0,-720)
        space.region_3d.view_rotation=V((0,-1,.1)).to_track_quat('Z','Y')
        space.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'rough755.blend'),compress=True)
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for n,mode in studies:
    for view in (('stand','front') if mode=='stand' else (mode,)):
        if wanted and n not in wanted and n+'-'+view not in wanted: continue
        frame(n,view)
        bpy.ops.render.render(write_still=True)

