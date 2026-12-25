"""ID1 deck study in mm. Blender --background --python id1.py -- [hull|leak|check|stills|front|test|movie] ID1

'hull' checks the sweep and renders just stand/back/top/lamp/leak/front in sequence.

Run 'test' before 'movie'. The latter resumes the PNG sequence for this design.
Use a fresh frames directory after a scene/camera change. Encode from repo root:
ffmpeg -framerate 24 -i .cache/units10/id1deck/frames/%04d.png -frames:v 480
       -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p -movflags +faststart
       -an <roughArmed755>/ID1-cycle.mp4
"""
import time, shutil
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
mode=sys.argv[-2] if sys.argv[-2]!='--' else 'stills'
cache=folder.parents[3]/'.cache/units10/id1hull'
cache.mkdir(exist_ok=True,parents=True)
s.cycles.samples=6 if mode in ('test','movie') else 1024
s.cycles.use_animated_seed=False
s.cycles.use_adaptive_sampling=False
s.render.use_persistent_data=True
s.render.image_settings.compression=12
s.render.fps=24
s.cycles.max_bounces=3
s.cycles.transparent_max_bounces=40
s.cycles.use_denoising=True
s.cycles.denoiser='OPTIX' if mode in ('test','movie') else 'OPENIMAGEDENOISE'
s.cycles.denoising_use_gpu=True
s.cycles.denoising_prefilter='ACCURATE'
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
emission[B]=.09
palette[B]=(.48,.072,.005,.52,.36)
palette['Spill']=(.044,.039,.053,.6,.42)
leaks={}
order=(3,8,9,4,0,5,7,2,6,1)
h=Carrier('Hull')
signs=(-1,1)

# Only the rough uses these optics. Keep the shared factory palette intact.
WIRE,ION,GAS,GRID,DARK,LENS='Nickel','Discharge','Neon','Anode','Black ceramic','Bulb'
palette.update({WIRE:(.19,.21,.24,.86,.43),GRID:(.17,.19,.21,.85,.48),
                DARK:(.004,.006,.011,.22,.58),LENS:(.42,.61,.78,.3,.14)})

def optics():
    for key,alpha in [(WIRE,.23),(GRID,.48),(G,.016),(LENS,.04)]:
        nt=material(key).node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Alpha'].default_value=alpha
        if key in (LENS,G):
            # Keep the front clear and catch the studio lights at the rolled edge.
            rim=nt.nodes.new('ShaderNodeFresnel')
            rim.inputs['IOR'].default_value=1.32 if key==G else 1.42
            node,link=nt.nodes.new,nt.links.new
            back=node('ShaderNodeNewGeometry')
            gain=node('ShaderNodeMath')
            gain.operation='MULTIPLY_ADD'
            link(back.outputs['Backfacing'],gain.inputs[0])
            gain.inputs[1].default_value=-.88
            gain.inputs[2].default_value=1
            alpha=node('ShaderNodeMath')
            alpha.operation='MULTIPLY'
            link(rim.outputs[0],alpha.inputs[0])
            link(gain.outputs[0],alpha.inputs[1])
            link(alpha.outputs[0],bs.inputs['Alpha'])
    for key in (ION,GAS):
        m=bpy.data.materials.new(key)
        m.use_nodes=True
        nt=m.node_tree
        nt.nodes.clear()
        node=nt.nodes.new
        link=nt.links.new
        light=node('ShaderNodeEmission')
        light.inputs[0].default_value=(1,.173,.001,1)
        light.inputs[1].default_value=3.5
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
            gain.inputs[1].default_value=.76
            falloff=node('ShaderNodeMath')
            falloff.operation='POWER'
            falloff.inputs[1].default_value=3
            link(dot.outputs['Value'],falloff.inputs[0])
            link(falloff.outputs[0],gain.inputs[0])
            link(gain.outputs[0],light.inputs[1])
            add=node('ShaderNodeAddShader')
            link(node('ShaderNodeBsdfTransparent').outputs[0],add.inputs[0])
            link(surface,add.inputs[1])
            surface=add.outputs[0]
        link(surface,node('ShaderNodeOutputMaterial').inputs['Surface'])

optics()

# PenchantManufacture stroke centres, in 1/10 cap-height units (one stem = 2).
# Shared between the round graver and the bent-wire cathodes.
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
        for mat,radius in ((WIRE,r*.37),(GAS,r)):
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
    discharge(c,'pilot',[[at(5-a),at(a-5)]],r*.76)

def anode(c):
    # Flat-top hexagonal cells, sharing a single strand along each edge.
    edges=set()
    radius=10.5
    for row in range(-14,15):
        for col in range(-10,11):
            x=1.5*radius*col
            z=sqrt(3)*radius*(row+.5*(col%2))
            corners=[(round(x+radius*cos(k*pi/3),4),round(z+radius*sin(k*pi/3),4)) for k in range(6)]
            for a,b in zip(corners,corners[1:]+corners[:1]):
                if all(abs(u)<156 and abs(v)<265 for u,v in (a,b)):
                    edges.add(tuple(sorted((a,b))))
    verts,faces=[],[]
    for a,b in sorted(edges):
        u,v=[V((x,-682,1121+z)) for x,z in (a,b)]
        across=(v-u).normalized().cross(Y)
        k=len(verts)
        verts.extend(pt+.48*(sx*across+sy*Y) for pt in (u.lerp(v,.005),v.lerp(u,.005))
                     for sx,sy in ((1,0),(0,1),(-1,0),(0,-1)))
        faces.extend([(k+j,k+(j+1)%4,k+4+(j+1)%4,k+4+j) for j in range(4)])
        faces.extend([tuple(range(k,k+4)),tuple(range(k+4,k+8))])
    c.mesh('honeycomb',verts,faces,GRID)


def indicator():
    tube=Carrier('Readout')
    # Front of the seated plug is split into five lands, leaving four open slots.
    slab(tube,'socket foot',(0,-410,682),508,718,64,49,A,9)
    slab(tube,'socket band',(0,-410,714),494,704,17,46,D,4)
    slab(tube,'socket mouth',(0,-410,737),482,696,38,44,A,5)
    slab(tube,'plug neck',(0,-410,764),428,656,26,38,DARK,4)
    slab(tube,'plug flange',(0,-410,782),478,694,26,43,D,4)
    slab(tube,'insulator',(0,-410,798),442,664,20,40,A,4)
    slab(tube,'liner',(0,-410,807),404,616,9,34,DARK,2)
    # The flange turns down over a recessed source. Cut all four notches
    # into one edge so even the unlit positions read as gaps in the joint.
    profile=[(-196,771),(-196,756.6)]
    for x in (-132,-44,44,132):
        profile.extend([(x-23,756.6),(x-19,762.5),(x+19,762.5),(x+23,756.6)])
    profile.extend([(196,756.6),(196,771)])
    count=len(profile)
    tube.mesh('drip edge',[(x,y,z) for y in (-759,-755) for x,z in profile],
              [tuple(range(count)),tuple(range(count,2*count))]+
              [(j,k,k+count,j+count) for j in range(count) for k in [(j+1)%count]],D,.9)
    tube.box('soffit',(0,-746,768.5),(390,18,2.4),DARK,.6)
    tube.box('bevelled sill',(0,-754,753),(394,21,8),'Spill',1.4)
    for j in range(-2,3):
        tube.box('land',(j*88,-746.5,759.4),(43,17,5.2),A,.85)
        tube.box('partition',(j*88,-746,764.5),(48,18,7),DARK,.6)
    for j,bit in enumerate((8,4,2,1)):
        x=(j-1.5)*88
        slot=Carrier('Slot'+str(bit))
        slot.box('return',(x,-745,761.5),(40,3,11.8),'Spill',.8)
        lamp=bpy.data.lights.new('Recess '+str(bit),'AREA')
        lamp.shape='RECTANGLE'
        lamp.size=.018
        lamp.size_y=.0015
        lamp.color=(1,.19,.012)
        lamp.energy=0
        ob=bpy.data.objects.new(lamp.name,lamp)
        s.collection.objects.link(ob)
        ob.location=(x*.001,-.752,.7645)
        leaks[bit]=ob
    # Rounded rectangular bottle with a rolled shoulder and continuous highlights.
    rows=[(800,12),(818,2),(838,0),(1394,0)]
    rows.extend((1394+62*sin(a),62*(1-cos(a))) for a in np.linspace(.12,pi/2,12))
    verts=[]
    for z,inset in rows:
        r=72-inset
        for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for a in np.linspace(j*pi/2,(j+1)*pi/2,17):
                verts.append((sx*138+r*cos(a),-410+sy*234+r*sin(a),z))
    N=68
    tube.mesh('glass',verts,[tuple(range(N)),tuple(range(len(verts)-N,len(verts)))]+
              [(a+j,a+k,a+k+N,a+j+N) for a in range(0,len(verts)-N,N)
               for j in range(N) for k in [(j+1)%N]],LENS)
    anode(tube)
    for side in signs:
        tube.pin('anode support',(side*155,-682,1111),3,602,D)
        for end in signs:
            tube.pin('anode mount',(side*155,-682,1111+end*277),6,32,A)
        tube.pin('brace',(side*169,-411,1384),3,550,D,Y)
        for j in range(3):
            tube.bolt((side*225,-410+(j-1)*268,755),Z,7,D)
    for layer,i in enumerate(order):
        depth=-651+54*layer
        wire=Carrier('Digit'+str(i))
        paths=lines(i,53,depth,1121)
        discharge(wire,'digit '+str(i),paths,10)
        # Each plane is indexed by a ceramic standoff and a pair of nickel rods.
        for side in signs:
            x=side*169
            tube.pin('support',(x,depth,1101),1.75,568,A)
            tube.pin('ceramic',(x,depth,835),9,46,D)
            tube.pin('collar',(x,depth,859),6,6,A)
            tube.pin('spacer',(x,depth,1384),5,13,A,Y)
            tube.pin('eyelet',(x,depth,1384),3.5,15,D)
        foot=min((pt for path in paths for pt in path),key=lambda v:v[2])
        tube.pin('stem',(foot[0],depth,(foot[2]+812)/2),2,foot[2]-812,WIRE)
        tube.pin('feedthrough',(foot[0],depth,829),7,35,D)

def lines(i,unit,y,z):
    ch,sx,sz=glyph(i)
    return [[(sx*x*unit,y,z+sz*t*unit) for x,t in path] for path in strokes[ch]]

def engrave(panel,i,v,q):
    # Use a round graver on the same stroke paths. Transfer pale cut-metal faces.
    face=panel.parts[-1]
    face.materials.append(material(D))
    plate=bpy.data.objects.new('plate',face)
    s.collection.objects.link(plate)
    for path in lines(i,6.5,-27.6,0):
        panel.line('graver',[v+q@V(pt) for pt in path],3.4,D)
        tool=panel.parts.pop()
        cutter=bpy.data.objects.new('stamp',tool)
        s.collection.objects.link(cutter)
        mod=plate.modifiers.new('engraving','BOOLEAN')
        mod.operation='DIFFERENCE'
        mod.solver='EXACT'
        mod.use_self=True
        mod.material_mode='TRANSFER'
        mod.object=cutter
        bpy.context.view_layer.update()
        cut=bpy.data.meshes.new_from_object(plate.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        assert any(f.material_index==1 for f in cut.polygons),i
        plate.modifiers.clear()
        bpy.data.objects.remove(cutter,do_unlink=True)
        bpy.data.meshes.remove(tool)
        plate.data=cut
        bpy.data.meshes.remove(face)
        face=cut
    cut.set_sharp_from_angle(angle=.58)
    for f in cut.polygons:
        if abs(f.normal.dot(q@Y))>.9999:f.use_smooth=False
    panel.parts[-1]=cut
    bpy.data.objects.remove(plate,do_unlink=True)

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
slab(h,'keel',(0,5,455),1080,2300,188,210,A,28)
slab(h,'lower belt',(0,-20,521),1490,2500,85,200,D,14)
slab(h,'gasket',(0,-20,568),1650,2540,33,207,P,7)
slab(h,'deck',(0,-20,614),1760,2600,81,170,A,14)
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
for x in (-183,-61,61,183):
    v=V((x,931,1303))
    h.pin('base',v,57,39,A)
    h.pin('tube',v+Z*88,48,170,G)
    h.ring('rim',v+Z*23,51,9,18,D)
    h.pin('cathode',v+Z*89,10,139,P)
    h.line('loop',[v+V((31*cos(k*pi/12),-19,88+58*sin(k*pi/12))) for k in range(25)],5,D)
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
pitch=426

def spine():
    c=Carrier('Spine')
    # Waterline plates start at |X|=342. Leave a 16 mm reveal along
    # their straight edges. The socket foot ends at |X|=254.
    outer,inner=326,262
    mid=(outer+inner)/2
    width=outer-inner
    def plate(label,x,y0,y1,bottom,top,w,cut,mat=A,edge=5):
        slab(c,label,(x,(y0+y1)/2,(top+bottom)/2),w,y1-y0,top-bottom,cut,mat,edge)

    # Bow glacis. Keep a low sight line through the centre to the four slots.
    plate('bow bed',0,-1300,-880,652,674,652,62,A,5)
    plate('fore collar',0,-874,-777,652,706,520,22)
    plate('collar lip',0,-869,-782,705,715,508,22,D,3)
    plate('collar cover',0,-862,-789,714,721,482,20,A,3)
    plate('logo surround',0,-1282,-890,670,687,408,55)
    plate('logo trim',0,-1266,-907,686,694,381,47,D,3)
    plate('blank logo face',0,-1259,-914,693,705,367,43,A,4)
    for side in signs:
        for y in (-1196,-976):
            c.bolt((side*158,y,705),Z,8)
        c.bolt((side*211,-825,721),Z,8)
        x=side*mid
        plate('bow shoulder',side*266,-1256,-885,673,693,112,30)
        plate('intake',side*266,-1196,-952,692,696,81,14,DARK,1)
        for j in range(7):
            c.box('intake vane',(side*266,-1171+j*32,698),(68,16,10),A,3,rot(X,-18))
        c.box('bow seam',(side*217,-1081,694),(7,243,5),P,2)
        c.bolt((side*266,-920,693),Z,9)
        # The rails step with rows 2/3 and 4/5. Keep their inside
        # faces clear of the socket, including the chamfered corners.
        for row in (1,2):
            y=-1090+pitch*row
            top=674+74*row
            a,b=y-pitch/2+3,y+pitch/2-3
            plate('socket cheek',x,a,b,652,top-14,width-5,15)
            plate('cheek trim',x,a,b,top-22,top,width,16,D,4)
            plate('rail',x,a+8,b-8,top-1,top+8,width-10,12,A,3)
            c.box('rail seam',(x,y,top+8),(7,246,4),P,1.5)
            for k in signs:c.bolt((x,y+k*164,top+8),Z,8)

    # Two aft steps connect the socket to the closed front wall of the
    # bridge. Split the covers along a raised centre rib.
    for row,end in ((3,398),(4,676)):
        start=-1090+pitch*(row-.5)+3
        top=674+74*row
        y=(start+end)/2
        plate('aft step',0,start,end,652,top-14,642,35,A,10)
        plate('aft trim',0,start,end,top-26,top,652,38,D,5)
        plate('aft rib',0,start+8,end-5,top-1,top+29,121,21)
        for side in signs:
            x=side*190
            plate('aft panel',x,start+10,end-9,top-1,top+15,242,29)
            c.box('aft seam',(side*292,y,top+15),(8,end-start-102,4),P,1.6)
            for k in signs:
                c.bolt((side*102,y+k*((end-start)/2-46),top+15),Z,9)
            if row==3:
                plate('radiator recess',x,y-124,y+124,top+14,top+18,155,18,DARK,1)
                for j in range(8):
                    c.box('radiator vane',(x,y-105+j*30,top+19),(138,15,11),A,3,rot(X,-20))
            else:
                for k in range(3):
                    c.box('riser vent',(x,start,top-89+22*k),(154,13,10),D,3)
        for k in signs:c.bolt((0,y+k*((end-start)/2-41),top+29),Z,10)

spine()
units=[]
for i in range(10):
    side=signs[i%2]
    x=side*551
    y=-1090+(i//2)*pitch
    level=674+74*(i//2)
    slab(h,'tier',(side*602,y,(level+614)/2),508,pitch-2,level-626,58,A,10)
    slab(h,'waterline',(side*602,y,level-13),520,pitch-6,26,53,D,5)
    h.box('well',(x,y,level+8),(313,346,24),A,10)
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
    elif i in (2,6):
        for z in (145,226):
            gun.ring('cage',Z*z,92,14,26,D,Z,12 if i==6 else 6)
    elif i in (3,8,9):
        gun.box('manifold',Z*157,(187,150 if i!=8 else 85,90),D,12)
    else:
        for z in range(140,252,26):
            gun.ring('radiator',Z*z,78 if i==5 else 64,27,13,D,Z,8)
    for dx,dy,radius in patterns[i]:
        v=V((dx,dy,0))
        top=length-(36 if i in (4,5) and dx else 0)
        gun.pin('tube',v+Z*((top+88)/2),radius*.87,top-114,A,Z,24)
        gun.ring('lip',v+Z*(top-11),radius,max(5,radius*.25),24,D,Z,24)
        gun.pin('heat',v+Z*(top-10),radius*.72,5,B,Z,20)
    # The fixed console remains readable even when the rocker is down.
    panel=Carrier('Console'+str(i))
    u=side*786
    panel.box('housing',(u,y,level+35),(155,332,89),A,13)
    q=rot(Z,side*22)@rot(X,-57)
    v=V((u,y-26,level+88))
    normal=q@(-Y)
    panel.box('rim',v,(103,39,103),D,5,q)
    panel.box('enamel',v+normal*17,(91,18,91),A,4,q)
    engrave(panel,i,v,q)
    p0=V((u,y+103,level+87))
    panel.pin('lamp well',p0,53,49,D)
    panel.ring('lip',p0+Z*22,48,9,18,A)
    panel.pin('lamp recess',p0+Z*25,38,3,DARK)
    for k in signs:panel.box('holder',p0+Z*33+X*(k*33),(7,23,18),D,2)
    neon(panel,p0+Z*40,rot(Y,90),62,12)
    # Horizontal vents break up the tall steps on the aft tiers.
    for z in range(686,level-35,44):
        h.box('louver',(side*854,y,z),(19,269,14),D,3)
    units.append((gun,panel,center))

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

# Keep the tiny concealed lights local to the joint, even in the glossy
# bow cover. A separate, unlinked collection does not duplicate geometry.
receivers=bpy.data.collections.new('Socket interior')
for group,parts in objects.items():
    for ob,key in parts:
        if group.startswith('Slot') or ob.name.startswith(('Readout drip','Readout bevelled','Readout land','Readout socket mouth')):
            receivers.objects.link(ob)
for lamp in leaks.values():lamp.light_linking.receiver_collection=receivers


sequence=order+tuple(range(10))

def state(frame):
    step,t=divmod(frame,24)
    prev,nxt=sequence[step-1],sequence[step%20]
    def fade(i,a,b,c,d):
        return (i==prev)*(1-smooth(t,a,b))+(i==nxt)*smooth(t,c,d)
    digits=[fade(i,1,2,3,7) for i in range(10)]
    guns=[fade(i,2,10,6,18) for i in range(10)]
    pilots=[fade(i,0,2,18,21) for i in range(10)]
    bits={k:float(bool(prev&k))*(1-smooth(t,0,2))+float(bool(nxt&k))*smooth(t,0,2)
          for k in leaks}
    return digits,guns,pilots,bits

def variant(key,value):
    name=f'{key}.{value:.5f}'
    if name not in bpy.data.materials:
        mat=material(key).copy()
        mat.name=name
        nt=mat.node_tree
        if key==ION:
            nt.nodes.get('Emission').inputs[1].default_value*=value
        elif key==GAS:
            next(n for n in nt.nodes if n.type=='MATH' and n.operation=='MULTIPLY').inputs[1].default_value*=value
    return bpy.data.materials[name]

def light_up(parts,value):
    for ob,key in parts:
        if key==WIRE:ob.data.materials[0]=variant(ION,value) if value else material(WIRE)
        if key==GAS:
            ob.hide_render=not value
            if value:ob.data.materials[0]=variant(GAS,value)

leak_power=.021

def elevation(value):return rad(90-74*value)

def pose(frame,update=True):
    digits,guns,pilots,bits=state(frame)
    for bit,value in bits.items():
        leaks[bit].data.energy=leak_power*value
    for i,(gun,panel,pivot) in enumerate(units):
        for ob,key in objects[gun.key]:
            ob.location=pivot*.001
            ob.rotation_euler.x=elevation(guns[i])
            if key==B:ob.data.materials[0]=material(B if pilots[i] else A)
        light_up(objects[panel.key],pilots[i])
        light_up(objects['Digit'+str(i)],digits[i])
    if update:bpy.context.view_layer.update()

def hold(i):pose(sequence.index(i)*24+23)

def bounds():
    return [ob.matrix_world@V(v) for group in objects.values() for ob,key in group for v in ob.bound_box]

def triangles(parts,local=False):
    verts,faces=[],[]
    for ob,_ in parts:
        mesh=ob.data
        mesh.calc_loop_triangles()
        offset=len(verts)
        verts.extend(v.co.copy() if local else ob.matrix_world@v.co for v in mesh.vertices)
        faces.extend(tuple(offset+i for i in t.vertices) for t in mesh.loop_triangles)
    return verts,faces

def check_spine():
    for ob in [o for o,_ in objects['Spine']]+list(receivers.objects):
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges),ob.name
        assert bm.calc_volume(signed=True)>0,ob.name
        bm.free()
    verts,faces=triangles(objects['Spine'])
    hull=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    outer=max(abs(v.x) for v in verts)
    inside=min(abs(v.co.x) for ob,_ in objects['Hull'] if ob.name.startswith('Hull waterline')
               for v in ob.data.vertices)
    assert .010<inside-outer<.020
    print('Spine triangles',len(faces),'tier side gap mm',round(1000*(inside-outer),3),flush=True)
    fixed=[part for k,group in objects.items() if k.startswith(('Readout','Digit','Slot','Pod','Console'))
           for part in group]
    fixed.extend((ob,key) for ob,key in objects['Hull'] if ob.name.split()[1].split('.')[0] in
                 ('strut','piston','sleeve','boot','knee','bearing','lock','ankle','tier','waterline','well','hinge','pivot','runner','pin'))
    assert not hull.overlap(BVHTree.FromPolygons(*triangles(fixed),all_triangles=True))

    # Trace from the area light corners and centre toward front and elevated
    # cameras, including the oblique isolated readout. Test real metal only.
    shield=BVHTree.FromPolygons(*triangles(objects['Readout']),all_triangles=True)
    rays=0
    for lamp in leaks.values():
        for dx in (-.5,0,.5):
            for dy in (-.5,0,.5):
                src=lamp.location+V((dx*lamp.data.size,dy*lamp.data.size_y,0))
                for direction in [(0,-1,0),(0,-1,.29),(0,-1,.42),(.28,-1,.65),(.74,-1,.28)]:
                    hit=shield.ray_cast(src,V(direction).normalized(),.015)
                    assert hit[0] is not None,(lamp.name,src,direction)
                    rays+=1
    print('Fixed parts clear. Shield blocked',rays,'of',rays,'rays',flush=True)

    # Each rocker is rigid. Reuse its transformed triangle tree only for
    # identical transforms. Run the overlap query for every frame and gun.
    queries=hits=0
    clearance=1.
    for i,(gun,_,pivot) in enumerate(units):
        local,indices=triangles(objects[gun.key],local=True)
        trees={}
        for f in range(480):
            angle=elevation(state(f)[1][i])
            if angle not in trees:
                transform=M.Translation(pivot*.001)@M.Rotation(angle,4,'X')
                moved=[transform@v for v in local]
                clearance=min(clearance,min(abs(v.x) for v in moved)-outer)
                trees[angle]=BVHTree.FromPolygons(moved,indices,all_triangles=True)
            pairs=hull.overlap(trees[angle])
            queries+=1
            hits+=len(pairs)
            assert not pairs,(f,i,pairs[:3])
    print('480 frames, rocker/spine queries',queries,'triangle intersections',hits,
          'X clearance lower bound mm',round(1000*clearance,3),flush=True)
    assert queries==4800 and hits==0 and clearance>0

def check():
    assert state(479)==state(480)==state(0)
    for row in range(5):
        a,b=[units[2*row+j][2] for j in range(2)]
        assert a.x==-b.x<0 and a.y==b.y and a.z==b.z
        if row:assert units[2*row-2][2].y<a.y and units[2*row-2][2].z<a.z
    last=-.682
    for i in order:
        depths=[v.co.y for ob,_ in objects['Digit'+str(i)] for v in ob.data.vertices]
        assert min(depths)-last>.015 and max(depths)<-.11
        last=max(depths)
    hold(5)
    check_spine()
    points=bounds()
    lo,hi=min(v.z for v in points),max(v.z for v in points)
    assert abs(lo)<.00001 and abs(hi-1.510)<.00001,(lo,hi)
    center=V((0,.931,.868))
    gap=1.
    for group in objects.values():
        for ob,key in group:
            world=[ob.matrix_world@V(v) for v in ob.bound_box]
            if any(min(v[i] for v in world)>center[i]+.23 or max(v[i] for v in world)<center[i]-.23 for i in range(3)):continue
            verts=[ob.matrix_world@v.co for v in ob.data.vertices]
            tree=BVHTree.FromPolygons(verts,[tuple(f.vertices) for f in ob.data.polygons])
            gap=min(gap,tree.find_nearest(center)[3])
    print('height',hi-lo,'core nearest surface',gap,'m',flush=True)
    assert .175<gap<.23
    # Project each rigid mesh's eight bounding corners onto the deck axes.
    # Sweep all poses; X is invariant. Independent extrema also bound unlike phases.
    width=max(abs(v[0]) for k in objects if k.startswith(('Readout','Digit','Slot'))
              for ob,_ in objects[k] for v in ob.bound_box)
    boxes=[np.array([v for ob,_ in objects[g.key] for v in ob.bound_box])*1000 for g,_,_ in units]
    side_gap=min(abs(p.x)-np.abs(box[:,0]).max() for box,(_,_,p) in zip(boxes,units))-width*1000
    near=far=high=lit=0
    for f in range(480):
        digits,guns,pilots,bits=state(f)
        lit=max(lit,sum(v>0 for v in digits))
        assert lit<=1 and sum(v>0 for v in pilots)<=1
        if f%24>=21:
            i=sequence[f//24]
            assert digits[i]==guns[i]==pilots[i]==1 and sum(k*v for k,v in bits.items())==i
        for i,box in enumerate(boxes):
            assert not pilots[i] or guns[i]==1
            a=elevation(guns[i])
            y=cos(a)*box[:,1]-sin(a)*box[:,2]
            near=min(near,y.min())
            far=max(far,y.max())
            high=max(high,units[i][2].z+(sin(a)*box[:,1]+cos(a)*box[:,2]).max())
    print('480 frames: max simultaneous digits',lit,'gun height',high,'row clearance',pitch+near-far,'tube clearance',side_gap,'mm',flush=True)
    assert high<1456 and pitch+near>far and side_gap>0
    # Check the actual materials and visibility flags, including both fades.
    for f in range(480):
        pose(f,update=False)
        digits,_,pilots,bits=state(f)
        assert all(abs(leaks[k].data.energy-leak_power*v)<1e-7 for k,v in bits.items())
        for i,(_,panel,_) in enumerate(units):
            for name,value in [('Digit'+str(i),digits[i]),(panel.key,pilots[i])]:
                targets=objects[name]
                core=[ob.data.materials[0] for ob,k in targets if k==WIRE]
                gas=[ob for ob,k in targets if k==GAS]
                assert core and len(core)==len(gas)
                assert all(m==(variant(ION,value) if value else material(WIRE)) for m in core)
                assert all(ob.hide_render==(not value) for ob in gas)
    hold(5)
    print('Verified 480 material states',flush=True)
    return points

def view(key,vector,w,h,points=None,focus=None,scale=None):
    q=I if vector==(0,0,1) else V(vector).to_track_quat('Z','Y')
    if points:
        pts=np.array([q.inverted()@v for v in points])
        focus=q@V((pts.max(0)+pts.min(0))/2)
        dx,dy,_=np.ptp(pts,axis=0)
        scale=max(dx/w,dy/h)*max(w,h)*1.065
    cam.location=V(focus)+q@Z*8
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=scale
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.filepath=str(key if isinstance(key,Path) else folder/('ID1-'+key+'.png'))
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
    return focus,scale


def chart():
    for group in objects.values():
        for ob,_ in group:ob.hide_render=True
    for i in range(10):
        for group in ['Readout']+['Digit'+str(j) for j in order]+['Slot'+str(k) for k in leaks]:
            for ob,key in objects[group]:
                if key==GAS and group!='Digit'+str(i):continue
                dup=ob.copy()
                dup.location.x+=(i%5-2)*.555
                dup.location.z-=i//5*.85
                dup.hide_render=False
                dup.material_slots[0].link='OBJECT'
                mat=material(key)
                if key==WIRE and group=='Digit'+str(i):mat=variant(ION,1)
                dup.material_slots[0].material=mat
                s.collection.objects.link(dup)
        for bit,lamp in leaks.items():
            if i&bit:
                dup=lamp.copy()
                # The chart has its own translated copies of the socket.
                dup.light_linking.receiver_collection=None
                dup.data=lamp.data.copy()
                dup.data.energy=leak_power
                dup.location.x+=(i%5-2)*.555
                dup.location.z-=i//5*.85
                s.collection.objects.link(dup)
    for lamp in leaks.values():lamp.data.energy=0
    view('digits',(0,-1,.04),2200,1400,focus=(0,-.41,.63),scale=2.8)

def front(points):
    # Flag the aft softbox in this view so the shoulder does not wash out the 1.
    aft=next(ob for ob in s.objects if ob.type=='LIGHT' and ob.location.y>3)
    aft.visible_glossy=False
    view('front',(0,-1,.42),900,1000,points)
    aft.visible_glossy=True

def stills(points):
    angle=(.28,-1,.65)
    target,scale=view('stand',angle,1000,1200,points)
    view('back',(-.80,1,.71),1000,1200,points)
    if mode=='stills':
        view('gun',(.58,-1,1.12),1600,900,focus=(.47,-.22,1.045),scale=1.29)
    view('top',(0,0,1),900,1600,points)
    closeups()
    hold(1)
    front(points)
    if mode=='hull':return
    view('switch',angle,1000,1200,focus=target,scale=scale)
    chart()

def closeups():
    # Remove the foreground gun bays for the isolated socket close-up.
    surround=[ob for k,parts in objects.items() if not k.startswith(('Readout','Digit','Slot'))
              for ob,_ in parts if not ob.hide_render]
    for ob in surround:ob.hide_render=True
    if mode!='leak':
        view('lamp',(.74,-1,.28),1400,1400,focus=(0,-.41,1.046),scale=1.07)
    view('leak',(0,-1,.29),1400,900,focus=(0,-.754,.769),scale=.552)
    for ob in surround:ob.hide_render=False

def movie(points):
    # Orthographic studio backdrop, camera rays only.
    s.render.film_transparent=False
    nt=s.world.node_tree
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.69,.80,1,1)
    mix.inputs[2].default_value=(.044,.068,.112,1)
    nt.links.new(nt.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
    nt.links.new(mix.outputs[0],sky[0])
    angle=(.29,-1,.76)
    frames=cache/('trial' if mode=='test' else 'frames')
    frames.mkdir(exist_ok=True)
    known={}
    for f in ([239,240,242,246,251,252,253,262,143,47] if mode=='test' else range(480)):
        path=frames/f'{f:04}.png'
        key=str(state(f))
        if path.exists() and path.read_bytes()[-8:]==b'IEND\xaeB`\x82' and mode=='movie':
            known[key]=path
            continue
        if key in known:
            shutil.copyfile(known[key],path)
            continue
        start_time=time.perf_counter()
        pose(f)
        view(path,angle,960,960,points)
        print(f'frame {f}: {time.perf_counter()-start_time:.3f}s',flush=True)
        known[key]=path

points=check()
if mode in ('movie','test'):movie(points)
elif mode in ('stills','hull'):stills(points)
elif mode=='leak':closeups()
elif mode=='front':
    hold(1)
    front(points)
else:assert mode=='check'
