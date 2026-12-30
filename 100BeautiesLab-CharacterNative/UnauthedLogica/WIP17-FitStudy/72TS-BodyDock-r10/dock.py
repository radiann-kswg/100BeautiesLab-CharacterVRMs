"""72TS body dock approval studies. Headless Blender 5, Cycles GPU."""
import bpy,bmesh,sys,json,math
print('Blender',bpy.app.version_string,flush=True)
assert bpy.app.version>=(4,2,0)
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from math import sin,cos,radians,pi,sqrt
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'72TS-ArmoredVRM-r07'))
import h_rig as h
out=Path(sys.argv[sys.argv.index('--')+1])
preview=sys.argv[sys.argv.index('--')+2]=='preview'
scene=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX','CUDA'):
    try:prefs.compute_device_type=kind;prefs.get_devices()
    except TypeError:continue
    for dev in prefs.devices:dev.use=dev.type==kind and '5060' in dev.name
    if any(x.use for x in prefs.devices):break
else:raise RuntimeError('GPU unavailable')
print('GPU ONLY',[(x.name,x.type) for x in prefs.devices if x.use],flush=True)
scene.render.engine='CYCLES'
cy=scene.cycles
cy.device='GPU';cy.use_denoising=True;cy.denoiser='OPTIX' if kind=='OPTIX' else 'OPENIMAGEDENOISE'
if hasattr(cy,'denoising_use_gpu'):cy.denoising_use_gpu=True
cy.samples=6 if preview else 28
cy.max_bounces=5;cy.diffuse_bounces=2;cy.glossy_bounces=3
cy.sample_clamp_indirect=4
scene.render.threads_mode='FIXED';scene.render.threads=1
scene.render.resolution_percentage=100
scene.render.resolution_x,scene.render.resolution_y=((720,600) if preview else (1680,1400))
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - High Contrast'
scene.view_settings.exposure=-.62
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.80,.86,.98,1);bg.inputs[1].default_value=.58
white='IS TS White';silver='IS TS Silver';black='IS TS dark alloy';trim='IS TS satin alloy'
gold='IS TS Gold bright';red='IS TS Red';pink='IS TS Sakura'

def material(name,rgb,metal=.25,rough=.32,lit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*rgb,1)
    sh.inputs['Metallic'].default_value=metal
    sh.inputs['Roughness'].default_value=rough
    if lit:
        sh.inputs['Emission Color'].default_value=(*rgb,1)
        sh.inputs['Emission Strength'].default_value=lit
    mats[name]=m
    return m

def obj(name,data):
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
    return o

def mesh(name,mat,points,faces,bevel=0,uv=None,weld=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(points)*.001).tolist(),[],faces)
    me.update()
    if weld:
        bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00000016)
        bm.to_mesh(me);bm.free();me.update()
    if uv is not None:
        layer=me.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv',np.ascontiguousarray(uv,dtype='f').ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    me.set_sharp_from_angle(angle=radians(33))
    o=obj(name,me);o.data.materials.append(mats[mat])
    if bevel:
        mod=o.modifiers.new('Machined edge','BEVEL');mod.width=bevel*.001;mod.segments=3
        mod.harden_normals=True;mod.limit_method='ANGLE'
        o.modifiers.new('Finish','WEIGHTED_NORMAL')
    return o

def rod(name,mat,a,b,r,n=36,bev=.45):
    d=Vector(b)-Vector(a)
    rot=d.to_track_quat('Z','Y').to_matrix()
    p=[Vector(c)+rot@Vector((r*cos(t),r*sin(t),0)) for c in (a,b) for t in np.arange(n)*2*pi/n]
    f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,mat,p,f+[list(reversed(range(n))),list(range(n,n*2))],bev)

def box(name,mat,c,size,bev=0,rot=None):
    p=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*size*.5
    if rot is not None:p=p@np.array(rot).T
    return mesh(name,mat,p+c,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],bev)

def ring(name,mat,c,ri,ro,z,Z,bev=0,start=0,end=360,transform=None,outer=None):
    full=end-start==360
    m=max(4,round((end-start)*.40))
    t=np.linspace(radians(start),radians(end),m+1)[:m if full else m+1]
    p=[];f=[]
    for a in t:
        x,y=cos(a),sin(a)
        R=outer(x,y) if outer else ro
        for r,h0 in ((ri,z),(R,z),(R,Z),(ri,Z)):
            q=np.array(c)+[r*x,r*y,h0]
            p.append(transform(q) if transform else q)
    for i in range(m):
        a=i*4;b=((i+1)%len(t))*4
        for j in range(4):
            l=(j+1)%4;f.append((a+j,b+j,b+l,a+l))
    if not full:f.extend([(0,1,2,3),tuple(reversed(range(m*4,m*4+4)))])
    return mesh(name,mat,p,[tuple(reversed(row)) for row in f] if transform else f,bev)

def hatch():
    # Superelliptical door leaves. The seam crosses the clear opening, never the serial.
    for d in (-1,1):
        box('Door sill',black,(0,199,H+d*186),(460,18,18),3)
        box('Door sill strip',silver,(0,210,H+d*186),(432,4,10),2)
    for s in [-1,1]:
        a=radians(s*(0 if j==7 else (88 if k=='4052' else 63)))
        def tr(pt):
            u,z,v=pt
            x=u-s*224
            return (s*224+x*cos(a)+v*sin(a),223-x*sin(a)+v*cos(a),H+z)
        lo,hi=(-89.7,89.7) if s==1 else (90.3,269.7)
        def arc(name,m,ri,ro,y,Y,bev=0,profile=None):
            ring(name,m,(0,0,0),ri,ro,y,Y,bev,lo,hi,tr,profile)
        profile=lambda x,y:((x/222)**8+(y/176)**8)**(-1/8)
        arc('Hatch',white,126,0,-18,17,3,profile)
        arc('Window surround',black,104,132,17,23,2)
        arc('Window bezel',silver,108,126,23,27,1.3)
        arc('Window inlay',gold,109,112,27,28,.4)
        arc('Reveal',trim,104,126,-18,17,1)
        for z in (-117,0,117):
            rod('Hinge',trim,(s*224,223,H+z-27),(s*224,223,H+z+27),10)
            rod('Hinge cap',gold,(s*224,223,H+z+27),(s*224,223,H+z+31),8)
            box('Hinge mount',silver,(s*237,207,H+z),(34,25,35),3)
        for z in (-131,131):
            for x in (113,178):
                rod('Lock screw',trim,tr((s*x,z,17)),tr((s*x,z,20)),6.5,8)
            rod('Signal housing',black,tr((s*77,z,17)),tr((s*77,z,23)),15)
            rod('Lock witness','lock' if j==7 else 'free',tr((s*77,z,23)),tr((s*77,z,26)),10)
        for z in [-34,-17,0,17,34]:
            p=tr((s*170,z,17.5))
            box('Vent',black,p,(54,3,6),1,Matrix.Rotation(-a,3,'Z'))
        # A fixed rear sill ties the hinge to the housing.
        box('Post',trim,(s*232,199,H),(18,18,350),3)

def carrier():
    x,y,z=centre
    for m,r,R,d,u in [(black,175.55,178.7,-88,-57),(gold,175.55,178.82,-79,-74),(silver,175.55,178.9,-58,-53)]:
        ring('Capture ring',m,centre,r,R,d,u,.6)
    for n in range(4):
        t=n*pi/2
        D=np.array([cos(t),sin(t),0.]);L=np.array([-sin(t),cos(t),0.]);V=np.array([0.,0.,1.])
        loc=centre+177*D-91.4*V
        rod('Fold axle',gold,loc-10*L,loc+10*L,1.65,24,.2)
        for q in (-8.5,8.5):
            box('Fork',silver,loc+q*L+V*3,(3,2.9,6),.3,Matrix.Rotation(t,3,'Z'))
        open_=j==9
        length=177-150.0833
        p=loc-length*.5*(V if open_ else D)
        box('Finger',gold,p,(length,14,2.8),.4,Matrix.Rotation(t,3,'Z')@Matrix.Rotation(-pi/2 if open_ else 0,3,'Y'))
    for a in range(8):
        phi=a*45+6
        ring('Signal','free' if j==9 else 'lock',centre,178.7,178.98,-72,-63,0,phi,phi+14)
    # Split upper retainers retract on release. There is no exterior tray.
    if j==7:
        for side in (-1,1):
            box('Keeper',trim,(side*176,0,H+82),(22,48,30),4)
            rod('Keeper roller',gold,(side*162,-22,H+82),(side*162,22,H+82),6)
    if k=='4030':
        for s in [-1,1]:
            for e in [-1,1]:
                p=np.array([s*141,e*107,0])
                a=math.atan2(p[1],p[0]);degree=math.degrees(a)
                R=Matrix.Rotation(a,3,'Z')
                ring('Guide housing',trim,(0,0,H),179.5,191,-264,-201,1,degree-6,degree+6)
                ring('Wire reel',gold,(0,0,H),180,189,-268,-264,.5,degree-6,degree+6)
                ring('Linear stay',black,(0,0,H),179.5,184,-208,128,1,degree-3,degree+3)
                ring('Slider',silver,(x,y,z),177,178.97,-80,-58,.4,degree-2,degree+2)
                start=z-53
                end=H-204
                if start<end:
                    for q,r in enumerate((1.6,1.45,1.3,1.15,.95)):
                        low=start+(end-start)*q/5
                        ring('Lift stay',silver if q%2 else trim,(0,0,0),177-r,177+r,low,start+(end-start)*(q+1)/5,.28,degree-3,degree+3)
                        ring('Collar',gold,(0,0,0),175.55,178.9,low,low+4,.25,degree-3,degree+3)
            box('Drive',black,(s*204,0,H-238),(34,106,76),7)
        outer=lambda x,y:((x/295)**6+(y/250)**6)**(-1/6)
        for mat,z0,z1 in ((pink,-279,-216),(silver,-216,-201)):
            ring('Open belly',mat,(0,0,H),185,0,z0,z1,3,outer=outer)
        ring('Belly trim',black,(0,0,H),185,201,-285,-279,1)
        ring('Hoist',gold,(0,0,H),185,191,-289,-285,.7)
    else:
        # The indexing table remains on board. Twin side members carry the ring.
        ring('Index base',black,(0,0,H),65,176,-201,-188,2)
        ring('Index crown',silver,(0,0,H),72,172,-188,-181,1.5)
        rod('Rotor centre',black,(0,0,H-200),(0,0,H-182),64)
        rod('Rotor index',gold,(0,0,H-182),(0,0,H-179),37)
        for a in range(16):
            ring('Indicator tick',black,(0,0,H),94,105,-181,-179,.35,a*22.5,a*22.5+4)
        for a in range(4):
            f=a*90+(0 if j==7 else 45)
            ring('Index land',gold if a==0 else red,(0,0,H),115,167,-181,-179,.4,f+26,f+64)
        for s in [-1,1]:
            x=s*171
            anchor=np.array([x,158,H-121])
            p=np.array([x,max(158,y),H-121])
            if j>7:
                for r in range(3):
                    y0=158+(y-158)*r/3
                    rod('Extender',silver if r==1 else trim,(x,y0,H-121),(x,158+(y-158)*(r+1)/3,H-121),13-r*2)
                box('Arm base',silver,anchor,(30,46,58),4)
                rod('Arm hub',gold,p-[16,0,0],p+[16,0,0],18)
                rod('Outrigger',gold,p,[s*186.5,y,H-121],10)
                p=np.array([s*186.5,y,H-121])
                foot=np.array([s*186.5,y,z-68])
                for q in range(4):
                    a=p+(foot-p)*q/4;b=p+(foot-p)*(q+1)/4
                    rod('Drop arm',silver if q%2 else trim,a,b,9.1-1.2*q)
                rod('End pin',gold,(s*176.5,y,z-68),(s*194,y,z-68),8)
            else:
                box('Stored arm',trim,(x,0,H-120),(25,309,28),5)
                box('Seat post',silver,(x,0,H-95),(10,15,58),2)


def core():
    file=here.parent/'72TS-ArmorCore-r10'/k/'ball.glb'
    digest=h.sha(file)
    assert digest.startswith('b8ffb179' if k=='4030' else '7f67b37f')
    d,b=h.unpack(file)
    data=d['bufferViews'][d['images'][0]['bufferView']]
    start=data.get('byteOffset',0)
    atlas=out/k/'atlas.png'
    atlas.write_bytes(b[start:start+data['byteLength']])
    for i,m in enumerate(d['materials'][:17]):
        p=m['pbrMetallicRoughness']
        mat=material('Core '+str(i),p['baseColorFactor'][:3],p.get('metallicFactor',0),p.get('roughnessFactor',.4))
        if i==16:
            tree=mat.node_tree;tex=tree.nodes.new('ShaderNodeTexImage')
            tex.image=bpy.data.images.load(str(atlas));tex.image.pack()
            tree.links.new(tex.outputs[0],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    # Index the crown towards the window while stowed. Return to Z up to land.
    Q=Matrix.Rotation(radians(180),3,'Z')
    pitch=90 if j==7 else (0 if j==9 else 37)
    turn=(0 if k=='4030' or j==7 else 45)
    R=np.array(Matrix.Rotation(radians(-pitch),3,'X')@Matrix.Rotation(radians(turn),3,'Z')@Q)
    W=h.world(d)
    parts={}
    for index,node in enumerate(d['nodes']):
        if 'mesh' not in node:continue
        M=h.C@W[index,:3]
        for v,f,p in h.mesh(d,b,node):
            mat=p['material']
            a=(v.astype(float)@M[:,:3].T+M[:,3])*1000-[0,0,174.7]
            pos=a@R.T+centre
            uv=p['attributes'].get('TEXCOORD_0')
            coord=h.array(d,b,uv)[f.ravel()].astype('f') if uv is not None else None
            if coord is not None:coord[:,1]=1-coord[:,1]
            assert (mat==16)==(coord is not None)
            parts.setdefault(mat,[]).append((pos[f],coord))
    for mat,items in parts.items():
        v=np.vstack([p for p,u in items]).reshape(-1,3)
        uv=np.vstack([u for p,u in items]) if mat==16 else None
        mesh('Armour '+str(mat),'Core '+str(mat),v,np.arange(len(v)).reshape(-1,3).tolist(),uv=uv,weld=uv is None)
    print('BALL',digest,'window angle',pitch,'index',turn,flush=True)
    return digest

def studio():
    material('Studio white',(.91,.925,.96),0,.71,.25)
    box('Ground','Studio white',(0,0,-20),(90000,90000,40))
    material('Backdrop',(.90,.925,.975),0,.88,1.25)
    box('Backdrop','Backdrop',(0,-3500,7500),(40000,100,24000))
    def light(at,size,power,tint,focus):
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power;data.shape='DISK';data.size=size;data.color=tint
        l=obj('Softbox',data);l.location=at
        l.rotation_euler=(Vector(focus)-l.location).to_track_quat('-Z','Y').to_euler()
    light((2.1,2.3,3.45),2.5,188,(1.,.92,.87),(0,0,.56))
    light((-2.7,1.25,1.8),2.3,113,(.81,.89,1.),(0,0,.48))
    light((0,-2.3,2.7),1.8,185,(.92,.95,1.),(0,0,.72))
    light((.1,1.5,.46),1.25,12,(1.,.96,.91),(0,0,.58))
    light((.04,.32,H*.001),.20,.47,(1.,.91,.80),(0,0,H*.001))
    cam=obj('Detail camera',bpy.data.cameras.new('Dock'))
    scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=60
    if j==7:
        aim=(0,.13,H*.001);view=(.18,1,.08);size=.90
    elif k=='4030':
        aim=(0,0,.667 if j==8 else .39)
        view=(-.155,1,.14) if j==8 else (.055,1,.068)
        size=1.92 if j==8 else 1.22
    else:
        aim=(-.04,.085,.705 if j==8 else .456)
        view=(-.69,1,.43) if j==8 else (-.49,1,.19)
        size=2.29 if j==8 else 1.67
    cam.data.ortho_scale=size
    cam.location=Vector(aim)+Vector(view).normalized()*4
    cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()

def render():
    global mats,H,centre
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    for library in (bpy.data.meshes,bpy.data.materials,bpy.data.lights,bpy.data.cameras,bpy.data.images):
        for block in list(library):
            if not block.users:library.remove(block)
    mats={}
    info=h.read(source/k/'h.json')
    H=info['height']-(100 if k=='4030' and j>7 else 0)
    centre=np.array([0,600 if k=='4052' and j>7 else 0,174.7 if j==9 else 480 if k=='4030' and j==8 else H])
    for m,rgb in info['colors'].items():
        hard=m in (silver,gold,trim,black)
        material(m,rgb,.72 if hard else .08,.29 if hard else .36)
    material('lock',(1,.24,.015),.08,.29,1.65)
    material('free',(.12,.064,.025),.18,.28,0)
    with np.load(source/k/f'{j:02d}.npz') as file:
        for item in file.files:
            label,mat=item.split('@')
            v=file[item].reshape(-1,3)
            mesh(label,mat,v,np.arange(len(v)).reshape(-1,3).tolist(),weld=True)
    hatch();carrier();ball=core();studio()
    path=out/k/f'{j:02d}'
    bpy.context.view_layer.update()
    report=dict(id=k,view=j,H=info['sha'],ball=ball,centre=centre.tolist(),height=H,
        camera=list(scene.camera.location),lights=len(bpy.data.lights),gpu=kind,denoiser=cy.denoiser,samples=cy.samples,
        objects=[dict(name=o.name,vertices=len(o.data.vertices),bounds=[list(v) for v in o.bound_box],
                      material=o.data.materials[0].name) for o in scene.objects if o.type=='MESH'])
    path.with_suffix('.json').write_text(json.dumps(report),encoding='utf8')
    print('POSE',k,j,centre,len(report['objects']),report['lights'],report['camera'],flush=True)
    if not preview:
        bpy.ops.wm.save_as_mainfile(filepath=str(path.with_suffix('.blend')),compress=True,copy=True)
    scene.render.filepath=str(path.with_suffix('.png'))
    bpy.ops.render.render(write_still=True)
source=Path(sys.argv[sys.argv.index('--')+3])
for k in ('4030','4052'):
    (out/k).mkdir(exist_ok=True)
    for j in (7,8,9):render()
print('DOCK COMPLETE',flush=True)




