"""Static ID1 deck study in millimetres. Blender --background --python ... -- ID1"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'755IU/tools'))
from factory import *
from mathutils.bvhtree import BVHTree
assert n=='ID1'
start()
s=bpy.context.scene
s.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX' and '5060 Ti' in d.name
devices=[d.name for d in p.devices if d.use]
assert devices
print('OPTIX',devices,flush=True)
s.cycles.device='GPU'
s.cycles.samples=48
s.cycles.max_bounces=5
s.cycles.transparent_max_bounces=40
s.cycles.use_denoising=True
s.cycles.denoiser='OPTIX'
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Sky')
s.world.use_nodes=True
sky=s.world.node_tree.nodes['Background'].inputs
sky[0].default_value=(.69,.80,1,1)
sky[1].default_value=.49
for pos,power,size,color in [((-3,-4,6),480,4,(1,.93,.86)),((4,-1,3),290,3,(.78,.87,1)),((1,4,4),630,3,(.87,.95,1)),((-4,1,2),280,3,(.78,.87,1))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.data.energy=power
    light.data.color=color
    light.data.size=size
    light.rotation_euler=(Z*.75-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.clip_start=.01
emission[B]=.35
order=(3,8,9,4,0,5,7,2,6,1)
h=Carrier('Hull')
signs=(-1,1)

# Only the rough uses these optics. Keep the shared factory palette intact.
WIRE,ION,GAS,GRID,DARK,LENS='Nickel','Discharge','Neon','Anode','Black ceramic','Bulb'
palette.update({WIRE:(.19,.21,.24,.86,.43),GRID:(.17,.19,.21,.85,.48),
                DARK:(.004,.006,.011,.22,.58),LENS:(.42,.61,.78,.3,.14)})

def optics():
    for key,alpha in [(WIRE,.20),(GRID,.63),(G,.016),(LENS,.04)]:
        nt=material(key).node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Alpha'].default_value=alpha
        if key in (LENS,G):
            # Keep the front clear and catch the studio lights at the rolled edge.
            rim=nt.nodes.new('ShaderNodeFresnel')
            rim.inputs['IOR'].default_value=1.32 if key==G else 1.49
            nt.links.new(rim.outputs[0],bs.inputs['Alpha'])
    for key in (ION,GAS):
        m=bpy.data.materials.new(key)
        m.use_nodes=True
        nt=m.node_tree
        nt.nodes.clear()
        node=nt.nodes.new
        link=nt.links.new
        light=node('ShaderNodeEmission')
        light.inputs[0].default_value=(1,.162,.003,1)
        light.inputs[1].default_value=2.8
        surface=light.outputs[0]
        if key==GAS:
            # Both surfaces add light, tapering to zero at grazing incidence.
            geom=node('ShaderNodeNewGeometry')
            dot=node('ShaderNodeVectorMath')
            dot.operation='DOT_PRODUCT'
            link(geom.outputs['Normal'],dot.inputs[0])
            link(geom.outputs['Incoming'],dot.inputs[1])
            gain=node('ShaderNodeMath')
            gain.operation='MULTIPLY'
            gain.inputs[1].default_value=.95
            link(dot.outputs['Value'],gain.inputs[0])
            link(gain.outputs[0],light.inputs[1])
            add=node('ShaderNodeAddShader')
            link(node('ShaderNodeBsdfTransparent').outputs[0],add.inputs[0])
            link(surface,add.inputs[1])
            surface=add.outputs[0]
        link(surface,node('ShaderNodeOutputMaterial').inputs['Surface'])

optics()

# PenchantManufacture stroke centres, in 1/10 cap-height units (one stem = 2).
# One common mapping for the OTF stamps and their bent-wire equivalents.
def glyph(i):
    return {0:('O',1,1),5:('2',1,-1),6:('9',-1,-1)}.get(i,(str(i),1,1))

strokes={
    'O': [[(-2,4), (2,4), (2,-4), (-2,-4), (-2,4)]],
    '1': [[(-.95,3.1),(0,4),(0,-4)], [(-1,-4),(1,-4)]],
    '2': [[(-2,2.2),(-2,4),(2,4),(2,.55),(-2,-3.45),(-2,-4),(2,-4)]],
    '3': [[(-2,2.2),(-2,4),(2,4),(2,1.7),(1.25,1),(2,.3),(2,-4),(-2,-4),(-2,0)]],
    '4': [[(-2.5,4),(-2.5,-3),(2.5,-3)],[(1.5,1.95),(1.5,-4)]],
    '7': [[(-2,2.2),(-2,4),(2,4),(2,-4)]],
    '8': [[(-2,4),(2,4),(2,2),(1,1),(2,0),(2,-4),(-2,-4),(-2,0),(-1,1),(-2,2),(-2,4)],
          [(-1,1),(1,1)]],
    '9': [[(2,-4),(2,4),(-2,4),(-2,-2),(2,-2)]]
}

def discharge(c,label,paths,r):
    # Use the same centreline and fillet for both shells, including closed O/8.
    for path in paths:
        pts=list(map(V,path))
        closed=pts[0]==pts[-1]
        if closed:pts.pop()
        arc=[]
        for i,b in enumerate(pts):
            if not closed and i in (0,len(pts)-1):
                arc.append(b)
                continue
            a,d=pts[i-1],pts[(i+1)%len(pts)]
            reach=min(3*r,.45*(a-b).length,.45*(d-b).length)
            u=b+(a-b).normalized()*reach
            v=b+(d-b).normalized()*reach
            arc.extend(u.lerp(b,t).lerp(b.lerp(v,t),t) for t in np.linspace(0,1,9))
        count=len(arc)
        N=16
        faces=[]
        for i in range(count if closed else count-1):
            for j in range(N):
                a=i*N
                b=(i+1)%count*N
                k=(j+1)%N
                faces.append((a+j,a+k,b+k,b+j))
        if not closed:faces.extend([tuple(range(N)),tuple(range((count-1)*N,count*N))])
        for mat,radius in ((WIRE,r*.21),(GAS,r)):
            verts=[]
            for i,p in enumerate(arc):
                u=arc[i-1] if i or closed else p
                v=arc[(i+1)%count] if i<count-1 or closed else p
                lateral=(v-u).normalized().cross(Y)
                verts.extend(p+radius*(lateral*cos(j*2*pi/N)+Y*sin(j*2*pi/N)) for j in range(N))
            c.mesh(label+(' metal' if mat==WIRE else ' gas'),verts,faces,mat)

def neon(c,p,q,length,r):
    # Axial glass capsule, insulating ends and a pair of leads.
    def at(z):return p+q@Z*z
    axis=q@Z
    a=length/2
    c.lathe('envelope',p,[(-a,.72*r),(-a+.28*r,r),(a-.55*r,r),
                          (a-.2*r,.87*r),(a,.52*r)],LENS,axis)
    for side in signs:
        c.pin('ferrule',at(side*a),r*1.09,3.6,D,axis)
        c.pin('lead',at(side*(a-3)),r*.16,6,A,axis)
    discharge(c,'pilot',[[at(5-a),at(a-5)]],r*.59)

def anode(c):
    # Flat-top hexagonal cells, sharing a single strand along each edge.
    edges=set()
    radius=4.7
    for row in range(-9,10):
        for col in range(-7,8):
            x=1.5*radius*col
            z=sqrt(3)*radius*(row+.5*(col%2))
            corners=[(round(x+radius*cos(k*pi/3),4),round(z+radius*sin(k*pi/3),4)) for k in range(6)]
            for a,b in zip(corners,corners[1:]+corners[:1]):
                if all(abs(u)<51 and abs(v)<72 for u,v in (a,b)):
                    edges.add(tuple(sorted((a,b))))
    verts,faces=[],[]
    for a,b in sorted(edges):
        u,v=[V((x,767,1383+z)) for x,z in (a,b)]
        across=(v-u).normalized().cross(Y)
        k=len(verts)
        verts.extend(pt+.13*(sx*across+sy*Y) for pt in (u.lerp(v,.005),v.lerp(u,.005))
                     for sx,sy in ((1,0),(0,1),(-1,0),(0,-1)))
        faces.extend([(k+j,k+(j+1)%4,k+4+(j+1)%4,k+4+j) for j in range(4)])
        faces.extend([tuple(range(k,k+4)),tuple(range(k+4,k+8))])
    c.mesh('honeycomb',verts,faces,GRID)

def window(c,label,w,h,y,z,depth,corner,mat,edge):
    contour=[(sx*(w/2-corner)+corner*cos(a),sz*(h/2-corner)+corner*sin(a))
             for j,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
             for a in np.linspace(j*pi/2,(j+1)*pi/2,9)]
    count=len(contour)
    c.mesh(label,[(x,y+side*depth/2,z+t) for side in signs for x,t in contour],
           [tuple(range(count)),tuple(range(count,2*count))]+
           [(j,(j+1)%count,count+(j+1)%count,count+j) for j in range(count)],mat,edge)

def indicator():
    # Anchor the four inputs and the socket on a common insulated backplate.
    board=Carrier('Board')
    board.box('instrument board',(0,849,1383),(430,14,160),A,6)
    board.box('socket mount',(0,836,1383),(110,14,135),DARK,3)
    for side in signs:
        for z in (1324,1442):board.bolt((side*190,842,z),-Y,5,D)
    tube=Carrier('Readout')
    window(tube,'socket',128,160,823,1383,16,23,A,2)
    window(tube,'back',116,150,814,1383,5,19,DARK,1)
    window(tube,'front glass',120,154,787,1383,54,21,LENS,4)
    anode(tube)
    for side in signs:
        tube.pin('rail',(side*53,786,1383),1.8,125,D)
        for end in signs:
            tube.pin('mount',(side*53,786,1383+end*59),3.7,8,A)
    for layer,i in enumerate(order):
        ch,sx,sz=glyph(i)
        depth=770+4.3*layer
        wire=Carrier('Digit'+str(i))
        paths=[[(sx*x*13.8,depth,1377+sz*z*13.8) for x,z in path] for path in strokes[ch]]
        discharge(wire,'digit '+str(i),paths,2)
    for bit,x in enumerate((-158,-103,103,158)):
        label='ABCD'[bit]
        lamp=Carrier('Input'+label)
        lamp.box('base',(x,814,1383),(48,57,142),A,6)
        lamp.box('well',(x,785.5,1397),(29,3,87),DARK,1)
        # Plain markings keep B distinct from R and C distinct from G.
        data=bpy.data.curves.new('input','FONT')
        data.body=label
        data.extrude=.012
        temp=bpy.data.objects.new('input',data)
        s.collection.objects.link(temp)
        bpy.context.view_layer.update()
        mesh=temp.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        pts=np.array([v.co[:] for v in mesh.vertices])
        pts=(pts-(pts.min(0)+pts.max(0))/2)*23/np.ptp(pts[:,1])
        lamp.mesh('label '+label,[(x+a,785.3-t,1336+b) for a,b,t in pts],
                  [tuple(f.vertices) for f in mesh.polygons],D)
        bpy.data.objects.remove(temp,do_unlink=True)
        bpy.data.curves.remove(data)
        for side in signs:
            lamp.box('clip',(x,780,1397+side*39),(23,19,6),D,1)
        neon(lamp,V((x,774,1397)),I,72,8)

def engrave(panel,i,v,q):
    # Extrude the original font through the face, then recess its metal inlay.
    face=panel.parts[-1]
    ch,sx,sz=glyph(i)
    textmesh(panel,ch,115,120,lambda x,y,z:v+q@V((x*sx,-26-8*z,y*sz)),D)
    mark=panel.parts[-1]
    mark.name=panel.key+' mark '+str(i)
    # Carrier.mesh recalculates winding after reflection.
    bm=bmesh.new()
    bm.from_mesh(mark)
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
    bm.free()
    plate=bpy.data.objects.new('plate',face)
    cutter=bpy.data.objects.new('stamp',mark)
    for ob in (plate,cutter):s.collection.objects.link(ob)
    mod=plate.modifiers.new('engraving','BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.solver='EXACT'
    mod.object=cutter
    bpy.context.view_layer.update()
    cut=bpy.data.meshes.new_from_object(plate.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    assert len(cut.vertices)>len(face.vertices)
    cut.set_sharp_from_angle(angle=.58)
    for f in cut.polygons:
        if abs(f.normal.dot(q@Y))>.9999:f.use_smooth=False
    for ob in (plate,cutter):bpy.data.objects.remove(ob,do_unlink=True)
    panel.parts[-2]=cut
    bpy.data.meshes.remove(face)
    # The exposed surface is 1 mm below the enamel.
    for vertex in mark.vertices:
        local=q.inverted()@(vertex.co-v)
        local.y=-24.5+(local.y+26)*.28
        vertex.co=v+q@local
    mark.update()


def slab(c,key,center,w,l,depth,cut,mat,edge=6,q=I):
    # Eight-sided plate with chamfered shoulders.
    a,b=w/2,l/2
    path=[(-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),
          (a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut)]
    c.mesh(key,[V(center)+q@V((x,y,t*depth/2)) for t in signs for x,y in path],
           [tuple(range(8)),tuple(range(8,16))]+[(i,(i+1)%8,8+(i+1)%8,i+8) for i in range(8)],mat,edge)

def beam(c,p,r,a,b,mat):
    p=V(p)
    u=V(r)-p
    c.box('strut',p+u*.5,(a,b,u.length),mat,8,Z.rotation_difference(u))

# Central keel, faceted bow and a continuous red seam below the gun decks.
slab(h,'keel',(0,5,455),815,2300,188,210,A,28)
slab(h,'lower belt',(0,-20,521),944,2500,85,200,D,14)
slab(h,'gasket',(0,-20,568),983,2540,33,207,P,7)
slab(h,'deck',(0,-20,614),1020,2600,81,210,A,14)
slab(h,'prow',(0,-1270,559),482,200,216,60,A,14)
h.box('blank bow plate',(0,-1372,559),(350,20,119),D,8)
for side in signs:
    for z in (519,599):h.bolt((side*150,-1384,z),-Y,9,A)
    for j in range(5):
        h.box('exhaust',(side*315,1130,465+j*27),(112,170,14),A,5)
    h.pin('stern recess',(side*185,1244,504),90,95,A,Y,32)
    h.ring('exhaust lip',(side*185,1293,504),81,14,25,D,Y)
    h.ring('exhaust inner',(side*185,1295,504),57,6,10,P,Y)
    for k in range(4):
        h.box('keel slat',(side*185,1297,470+k*22),(86,6,8),D,2)

# Four separate crawler pods and articulated splayed legs. Smooth hubs, no teeth.
for side in signs:
    for j in signs:
        x=side*734
        y=j*861
        c=Carrier('Pod%d%d'%(side,j),(x,y,0))
        outer=X*side
        c.box('track backing',(0,0,132),(236,524,224),A,22)
        for k in range(-2,3):
            u=Y*k*127+Z*132
            radius=111 if abs(k)==2 else 69
            c.pin('wheel',u,radius,248,D,X,40)
            c.pin('inner cover',u-outer*125,radius*.76,11,A,X,32)
            c.pin('inner cap',u-outer*132,radius*.38,12,D,X,12)
            c.pin('hub',u+outer*126,radius*.78,15,A,X,40)
            c.ring('rim',u+outer*135,radius*.55,7,7,D,X,32)
            c.pin('boss',u+outer*140,radius*.32,17,P if not k else D,X,12)
        for end in signs:
            for k in range(10):
                c.box('shoe',(0,(k-4.5)*51,132+end*119),(283,48,26),A,5)
            for k in range(8):
                angle=pi*(k+.5)/8
                v=V((0,end*sin(angle),cos(angle)))
                c.box('bend',end*Y*255+132*Z+117.5*v,(283,44,26),A,4,Z.rotation_difference(v))
        slab(c,'fender',(0,0,286),315,719,51,72,D,9)
        slab(c,'top cover',(0,0,322),288,602,46,68,A,9)
        for t in signs:
            c.box('apron',(side*142,t*225,246),(34,250,91),A,10)
            c.box('apron strip',(side*160,t*225,223),(8,180,17),P,3)
            for dy in (-79,79):c.bolt((side*161,t*225+dy,263),outer,9)
        a=V((side*319,j*585,480))
        b=V((side*630,j*748,588))
        e=V((x,y,321))
        beam(h,a,b,129,177,A)
        beam(h,a+Z*53,b+Z*53,98,142,D)
        beam(h,b,e,166,143,A)
        for end in signs:
            start=a+Y*end*76-Z*38
            finish=e+Y*end*76+Z*40
            v=(finish-start).normalized()
            h.pin('piston',(start+finish)/2,22,(finish-start).length,D,v)
            h.pin('sleeve',start+v*118,33,233,A,v)
            for t in range(5):h.ring('boot',start+v*(150+16*t),38,11,10,D,v)
        h.pin('knee axle',b,110,261,A,X)
        h.ring('bearing',b+outer*122,98,24,32,D,X)
        h.pin('lock',b+outer*136,59,24,P,X,8)
        h.bolt(b+outer*149,outer,30)
        for k in range(6):
            h.bolt(b+outer*139+rot(X,60*k)@Z*85,outer,7,A)
        h.pin('ankle',e,58,285,D,X)
        h.bolt(e+outer*144,outer,34,A)

# Hollow bridge. The box around (0,931,868) is left vacant for the 350 mm core.
for side in signs:
    h.box('bridge wall',(side*246,931,883),(77,496,474),A,18)
    h.box('blank side panel',(side*287,931,890),(19,364,230),D,8)
    for j in signs:
        for z in (799,981):h.bolt((side*298,931+j*151,z),side*X,10,A)
    h.box('bridge closure',(0,931+side*228,878),(460,52,471),A,12)
    for k in range(5):h.box('vent',(side*130,1190,778+45*k),(175,27,19),D,4)
    for j in signs:
        h.box('post',(side*244,931+200*j,929),(90,81,478),A,12)
        h.box('post band',(side*244,931+200*j,1000),(96,87,50),P,7)
slab(h,'bridge roof',(0,931,1113),705,621,85,95,D,12)
slab(h,'visor',(0,931,1210),642,568,129,112,A,16)
slab(h,'visor brim',(0,931,1280),725,652,46,125,D,9)
for j in signs:
    h.pin('optic seat',(0,931+j*288,1206),60,23,D,Y)
    h.ring('optic edge',(0,931+j*302,1206),55,12,22,A,Y)
    if j<0:h.pin('optic',(0,931+j*308,1206),40,14,P,Y)
    else:
        for k in range(3):h.box('vent',(0,1241,1184+22*k),(69,12,11),D,3)
    for k in range(4):
        h.box('slots',(j*322,854+k*48,1211),(8,22,59),D,3)
slab(h,'canopy',(0,931,1390),568,350,190,80,G,22)
indicator()
for side in signs:
    h.box('pillar',(side*279,931,1390),(38,110,205),A,10)
slab(h,'crown',(0,931,1487),627,426,46,92,A,12)

# Each rocker is one rigid assembly. Bore layout, shroud and heat radiator differ.
patterns=[
    [(0,0,67)], [(-46,0,38),(46,0,38)],
    [(0,42,34),(-43,-29,34),(43,-29,34)],
    [(x,y,32) for x in (-40,40) for y in (-37,37)],
    [(0,0,43),(-70,0,18),(70,0,18)],
    [(0,0,54),(-80,0,14),(80,0,14)],
    [(57*cos(i*pi/3),57*sin(i*pi/3),23) for i in range(6)],
    [(0,-41,33),(0,41,33)],
    [(x,0,23) for x in (-62,0,62)],
    [(x,y,18) for y in (-46,0,46) for x in (-52,0,52)]
]
lengths=[281,306,285,274,315,324,292,309,300,271]
# IN-12, from bow to stern. The two half-decks alternate at half pitch.
pitch=380
units=[None]*10  # indexed by digit, independent of deck position
for layer,i in enumerate(order):
    side=signs[layer%2]
    x=side*182
    y=-1263+layer*pitch/2
    level=674+40*layer
    slab(h,'tier',(side*252,y,(level+614)/2),482,pitch-2,level-626,58,A,10)
    slab(h,'waterline',(side*252,y,level-13),500,pitch-6,26,53,D,5)
    h.box('well',(x,y,level+8),(313,346,24),A,10)
    # Give the long parked No. 5 muzzle room above the No. 4 cradle.
    hinge=y+112
    for k in signs:
        h.box('hinge block',(x+k*124,hinge,level+58),(51,100,123),D,9)
        h.pin('pivot',(x+k*147,hinge,level+97),37,21,A,X)
        h.bolt((x+k*160,hinge,level+97),k*X,15)
        h.box('runner',(x+124*k,y-53,level+27),(22,225,23),D,6)
    center=V((x,hinge,level+97))
    h.pin('pin',center,33,280,D,X)
    gun=Carrier('Rocker'+str(i))
    gun.box('cradle',Z*48,(199,108,128),A,18)
    gun.box('thermal bus',Z*108,(194,146,34),P,8)
    for k in signs:
        gun.box('cheek',(k*92,0,52),(19,112,137),D,6)
        gun.bolt((k*102,0,68),k*X,18,A)
    length=lengths[i]
    if i==0:
        gun.lathe('bell',O,[(107,79),(135,92),(175,85),(220,70)],D,N=12)
    elif i in (1,7):
        for k in signs:
            gun.box('fin',(k*85,0,171),(18,95,145),D,6)
            gun.box('fin line',(k*95,0,174),(7,19,122),B,3)
    elif i in (2,6):
        for z in (145,226):
            gun.ring('cage',Z*z,92,14,26,D,Z,12 if i==6 else 6)
    elif i in (3,8,9):
        gun.box('manifold',Z*157,(187,150 if i!=8 else 85,90),D,12)
        for k in range(3):
            gun.box('stripe',Z*(130+22*k),(193,154 if i!=8 else 89,9),B,3)
    else:
        for z in range(140,252,26):
            gun.ring('radiator',Z*z,78 if i==5 else 64,27,13,D,Z,8)
            gun.ring('coil',Z*(z+12),65 if i==5 else 58,19,10,B,Z,8)
    for dx,dy,radius in patterns[i]:
        v=V((dx,dy,0))
        top=length-(36 if i in (4,5) and dx else 0)
        gun.pin('tube',v+Z*((top+88)/2),radius*.87,top-114,A,Z,24)
        gun.ring('lip',v+Z*(top-11),radius,max(5,radius*.25),24,D,Z,24)
        gun.pin('heat',v+Z*(top-10),radius*.72,5,B,Z,20)
        gun.ring('heat band',v+Z*(top-41),radius,radius*.3,21,B,Z,24)
    # The fixed console remains readable even when the rocker is down.
    panel=Carrier('Console'+str(i))
    u=side*421
    panel.box('housing',(u,y,level+35),(155,332,89),A,13)
    q=rot(Z,side*22)@rot(X,-57)
    v=V((u,y-28,level+103))
    normal=q@(-Y)
    panel.box('rim',v,(161,39,160),D,5,q)
    panel.box('enamel',v+normal*17,(145,18,145),A,4,q)
    engrave(panel,i,v,q)
    p0=V((u,y+112,level+96))
    panel.pin('lamp well',p0,53,49,D)
    panel.ring('lip',p0+Z*22,48,9,18,A)
    panel.pin('lamp recess',p0+Z*25,38,3,DARK)
    for k in signs:panel.box('holder',p0+Z*33+X*(k*33),(7,23,18),D,2)
    neon(panel,p0+Z*40,rot(Y,90),62,12)
    panel.box('repeater',(side*499,y,level+35),(11,165,35),D,5)
    # Horizontal vents break up the tall steps on the aft tiers.
    for z in range(686,level-35,44):
        h.box('louver',(side*488,y,z),(19,269,14),D,3)
    units[i]=(gun,panel,center)
bow_to_stern=sorted(range(10),key=lambda i:units[i][2].y)
assert bow_to_stern==[3,8,9,4,0,5,7,2,6,1]
for a,b in zip(bow_to_stern,bow_to_stern[1:]):
    pa,pb=units[a][2],units[b][2]
    assert pb.y-pa.y==pitch/2 and pb.z>pa.z and pa.x==-pb.x
# Assemble with Blender matrices in metres. Keep the same mesh for each state.
def link_parts(c):
    result=[]
    for m in c.parts:
        m.transform(M.Scale(.001,4))
        ob=bpy.data.objects.new(m.name,m)
        s.collection.objects.link(ob)
        result.append((ob,m.materials[0].name))
    return result
import factory
objects={k:link_parts(c) for k,c in factory.bones.items()}
for k,c in factory.bones.items():
    for ob,key in objects[k]:ob.location=c.at(0)*.001

def light_up(parts,on):
    for ob,key in parts:
        if key==WIRE:ob.data.materials[0]=material(ION if on else WIRE)
        if key==GAS:ob.hide_render=not on

def is_lit(parts):
    metal=[ob.data.materials[0].name==ION for ob,key in parts if key==WIRE]
    gas=[not ob.hide_render for ob,key in parts if key==GAS]
    assert metal and metal==gas and len(set(metal))==1
    return metal[0]

def select(index):
    assert index in range(10)
    for bit,label in enumerate('ABCD'):
        light_up(objects['Input'+label],bool(index & (1<<bit)))
    for i,(gun,panel,pivot) in enumerate(units):
        active=i==index
        for ob,key in objects[gun.key]:
            ob.location=pivot*.001
            ob.rotation_euler.x=rad(16 if active else 90)
            if key==B:ob.data.materials[0]=material(B if active else A)
        light_up(objects[panel.key],active)
        light_up(objects['Digit'+str(i)],active)
    bpy.context.view_layer.update()
    lit=[i for i,(_,panel,_) in enumerate(units) if is_lit(objects[panel.key])]
    glowing=[i for i in order if is_lit(objects['Digit'+str(i)])]
    bits=sum(1<<j for j,k in enumerate('ABCD') if is_lit(objects['Input'+k]))
    hot=[i for i,(gun,_,_) in enumerate(units) if any(ob.data.materials[0].name==B for ob,key in objects[gun.key])]
    assert bits==index and lit==hot==glowing==[index]
    # The selected gun and all parked guns must stay in their own bay.
    for gun,_,pivot in units:
        for ob,_ in objects[gun.key]:
            for pt in ob.bound_box:
                v=ob.matrix_world@V(pt)-pivot*.001
                assert -.326<v.y<.060 and abs(v.x)<.12,(ob.name,v[:])
    meshes=[ob for group in objects.values() for ob,key in group]
    points=[ob.matrix_world@V(v) for ob in meshes for v in ob.bound_box]
    lo,hi=min(v.z for v in points),max(v.z for v in points)
    assert abs(lo)<.00001 and abs(hi-1.510)<.00001,(lo,hi)
    center=V((0,.931,.868))
    gap=1.
    for ob in meshes:
        world=[ob.matrix_world@V(v) for v in ob.bound_box]
        if any(min(v[i] for v in world)>center[i]+.23 or max(v[i] for v in world)<center[i]-.23 for i in range(3)):continue
        verts=[ob.matrix_world@v.co for v in ob.data.vertices]
        tree=BVHTree.FromPolygons(verts,[tuple(f.vertices) for f in ob.data.polygons])
        gap=min(gap,tree.find_nearest(center)[3])
    print('active',index,'height',hi-lo,'core nearest surface',gap,'m',flush=True)
    assert .175<gap<.23
    return points

def view(key,vector,w,h,points=None,focus=None,scale=None):
    q=I if vector==(0,0,1) else V(vector).to_track_quat('Z','Y')
    if points:
        pts=np.array([q.inverted()@v for v in points])
        focus=q@V((pts.max(0)+pts.min(0))/2)
        dx,dy,_=np.ptp(pts,axis=0)
        scale=max(dx*h/w,dy)*1.09
    cam.location=V(focus)+q@Z*8
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=scale
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.filepath=str(folder/('ID1-'+key+'.png'))
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
    return focus,scale

def chart():
    # Temporary instances of the actual tube for a straight-on comparison.
    for group in objects.values():
        for ob,_ in group:ob.hide_render=True
    copies=[]
    for i in range(10):
        for group in ['Readout']+['Digit'+str(j) for j in order]:
            for ob,key in objects[group]:
                if key==GAS and group!='Digit'+str(i):continue
                dup=ob.copy()
                dup.location.x+=(i-4.5)*.136
                dup.hide_render=False
                if key==WIRE:
                    dup.material_slots[0].link='OBJECT'
                    dup.material_slots[0].material=material(ION if group=='Digit'+str(i) else WIRE)
                s.collection.objects.link(dup)
                copies.append(dup)
    view('digits',(0,-1,0),2000,400,focus=(0,.79,1.383),scale=1.38)
    for ob in copies:bpy.data.objects.remove(ob,do_unlink=True)
    for group in objects.values():
        for ob,_ in group:ob.hide_render=False

last=.7672
for i in order:
    depths=[v.co.y for ob,_ in objects['Digit'+str(i)] for v in ob.data.vertices]
    assert min(depths)-last>.00029 and max(depths)<.8115
    last=max(depths)
    select(i)
points=select(5)
# Isolate the instrument assembly so the close-up also has a transparent margin.
surround=[ob for group,parts in objects.items()
          if not group.startswith(('Readout','Board','Digit','Input')) for ob,_ in parts if not ob.hide_render]
for ob in surround:ob.hide_render=True
view('lamp',(0,-1,.05),1400,900,focus=(0,.78,1.383),scale=.46)
for ob in surround:ob.hide_render=False
# View from port so the raised No. 1 barrels clear the bottom of the display.
angle=(-.52,-1,.29)
target,scale=view('stand',angle,1000,1200,points)
view('front',(0,-1,.24),800,1000,points)
view('back',(-.80,1,.71),1000,1200,points)
view('gun',(.58,-1,1.12),1600,900,focus=(.14,-.22,1.045),scale=1.45)
view('top',(0,0,1),900,1600,points)
select(1)
view('switch',angle,1000,1200,focus=target,scale=scale)
chart()
select(5)
