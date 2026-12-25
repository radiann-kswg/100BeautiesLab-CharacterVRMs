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
s.cycles.samples=24
s.cycles.max_bounces=5
s.cycles.transparent_max_bounces=16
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
emission[T]=2.55
emission[B]=1.25
h=Carrier('Hull')
signs=(-1,1)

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
for x in (-183,-61,61,183):
    v=V((x,931,1303))
    h.pin('base',v,57,39,A)
    h.pin('tube',v+Z*88,48,170,G)
    h.ring('rim',v+Z*23,51,9,18,D)
    h.pin('cathode',v+Z*89,10,139,P)
    h.line('loop',[v+V((31*cos(k*pi/12),-19,88+58*sin(k*pi/12))) for k in range(25)],5,D)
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
order=(3,8,9,4,0,5,7,2,6,1)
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
    textmesh(panel,str(i),115,120,lambda a,b,z:v+q@V((a,-26-z,b)),D)
    p0=V((u,y+112,level+96))
    panel.pin('lamp well',p0,53,49,D)
    panel.ring('lip',p0+Z*22,48,9,18,A)
    panel.pin('lamp',p0+Z*34,38,18,T)
    panel.box('repeater',(side*499,y,level+35),(11,165,35),T,5)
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

def select(index):
    for i,(gun,panel,pivot) in enumerate(units):
        active=i==index
        for ob,key in objects[gun.key]:
            ob.location=pivot*.001
            ob.rotation_euler.x=rad(16 if active else 90)
            if key==B:ob.data.materials[0]=material(B if active else A)
        for ob,key in objects[panel.key]:
            if key==T:ob.data.materials[0]=material(T if active else A)
            if 'mark ' in ob.name:ob.data.materials[0]=material(B if active else D)
    bpy.context.view_layer.update()
    lit=[i for i,(_,panel,_) in enumerate(units) if any(ob.data.materials[0].name==T for ob,key in objects[panel.key])]
    hot=[i for i,(gun,_,_) in enumerate(units) if any(ob.data.materials[0].name==B for ob,key in objects[gun.key])]
    assert lit==hot==[index]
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

points=select(5)
angle=(.63,-1,.94)
target,scale=view('stand',angle,1000,1200,points)
view('front',(0,-1,.24),800,1000,points)
view('back',(-.80,1,.71),1000,1200,points)
view('gun',(.58,-1,1.12),1600,900,focus=(.14,-.22,1.045),scale=1.45)
view('top',(0,0,1),900,1600,points)
select(1)
view('switch',angle,1000,1200,focus=target,scale=scale)
