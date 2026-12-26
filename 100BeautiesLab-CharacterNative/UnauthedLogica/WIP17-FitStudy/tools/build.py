"""Blender 5.3 -b --factory-startup -P build.py -- <output> [A B ...]
All dimensions in mm. Parents are pivot frames. Only locations and rotations get keys.
"""
import bpy, bmesh, sys, json, math, struct
from math import sin,cos,pi,radians
from pathlib import Path
from mathutils import Vector, Matrix
argv=sys.argv[sys.argv.index('--')+1:]
out=Path(argv[0]).resolve()
out.mkdir(parents=True,exist_ok=True)
palette=['E9E4D6','3B4049','5C626C','8F98A3','B98A3D','35D3E6','FF9A3D','16161C','7A949F']
I,D,J,S,B,C,H,K,T=range(9)
def rgb(val):
    return tuple(((int(val[j:j+2],16)/255+.055)/1.055)**2.4 for j in (0,2,4))+(1.,)
X=Vector((1,0,0));Y=Vector((0,1,0));Z=Vector((0,0,1))
def m(x):return Vector(x)*.001
def begin(key,title):
    global scene,col,root,mats,code,log
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='MILLIMETERS'
    scene.frame_start=1;scene.frame_end=205;scene.render.fps=24
    for f,marker in [(1,'Stowed'),(88,'Open'),(118,'Return'),(205,'Home')]:
        scene.timeline_markers.new(marker,frame=f)
    col=bpy.data.collections.new(key+' | '+title);scene.collection.children.link(col)
    code=key;log=[];mats=[]
    for i,l in enumerate(['Ivory','Frame','Joint','Steel','Brass','Flow','Stop','Rubber','Slate']):
        mt=bpy.data.materials.new(l);mt.diffuse_color=rgb(palette[i]);mt.use_nodes=True
        p=mt.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=mt.diffuse_color
        p.inputs['Metallic'].default_value=.68 if i in (S,B,T) else .14
        p.inputs['Roughness'].default_value=.3 if i!=K else .57
        if i==C:
            p.inputs['Emission Color'].default_value=mt.diffuse_color;p.inputs['Emission Strength'].default_value=.35
        mats.append(mt)
    root=pivot(None,'Base',(0,0,0))
    root['Template']=title;root['Frames']='1..88 | 88..118 | 118..205'
def pivot(parent,name,at):
    o=bpy.data.objects.new(code+'_'+name,None)
    col.objects.link(o);o.parent=parent;o.location=m(at);o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=.006
    return o
def sweep(o,channel,a,b,lo,hi):
    data,index={'X':('location',0),'Y':('location',1),'Z':('location',2),'angle':('rotation_euler',1),'yaw':('rotation_euler',2)}[channel]
    log.append(dict(group=o.name,parent=o.parent.name,channel=channel,values=[a,b],frames=[lo,hi]))
    for frame in range(1,206):
        t=min(1,max(0,(min(frame,206-frame)-lo)/(hi-lo)))
        u=t*t*(3-2*t)
        v=a+(b-a)*u
        getattr(o,data)[index]=v*.001 if data=='location' else radians(-v if channel=='angle' else v)
        o.keyframe_insert(data_path=data,index=index,frame=frame)
    ac=o.animation_data.action;ac.name=o.name+'_stroke'
    for fc in ac.layers[0].strips[0].channelbags[0].fcurves:
        for p in fc.keyframe_points:p.interpolation='LINEAR'
def part(o,name,v,f,color,edge=.45):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if edge:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=edge,segments=2,affect='EDGES',clamp_overlap=True)
    assert all(e.is_manifold for e in bm.edges),(code,name)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    assert abs(bm.calc_volume())>.001,(code,name)
    bmesh.ops.scale(bm,vec=(.001,)*3,verts=list(bm.verts))
    bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(code+'_'+name,mesh);col.objects.link(obj);obj.parent=o
    mesh.materials.append(mats[color])
    return obj
def box(o,name,p,d,color,edge=.6,ang=0):
    x,y,z=Vector(d)*.5;rot=Matrix.Rotation(-radians(ang),3,'Y')
    vs=[Vector(p)+rot@Vector((a,b,c)) for b in (-y,y) for a,c in [(-x,-z),(x,-z),(x,z),(-x,z)]]
    return part(o,name,vs,[(0,1,2,3),(7,6,5,4)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],color,min(edge,min(d)*.24))
def spool(o,name,p,r,len_,color,hole=0,axis='Y',edge=.34,n=32):
    # Revolve a chamfered rectangle to give a boss or an actual through-bore.
    def tube(a,b,c):return Vector(p)+Vector({'Y':(a,c,b),'X':(c,a,b),'Z':(a,b,c)}[axis])
    w=len_*.5;e=min(edge,w*.4,(r-hole)*.22)
    prof=[(r-e,-w),(r,-w+e),(r,w-e),(r-e,w)]
    if hole:prof.extend([(hole+e,w),(hole,w-e),(hole,-w+e),(hole+e,-w)])
    v=[tube(rad*cos(2*pi*i/n),rad*sin(2*pi*i/n),depth) for rad,depth in prof for i in range(n)]
    f=[]
    for j in range(len(prof) if hole else len(prof)-1):
        for i in range(n):
            a=j*n;b=((j+1)%len(prof))*n;l=(i+1)%n
            f.append((a+i,a+l,b+l,b+i))
    if not hole:f.extend([tuple(range(n)),tuple(range(3*n,4*n))])
    return part(o,name,v,f,color,0)
def detail(o,x,y,z,r=4):
    spool(o,'Fastener',(x,y,z),r,1.5,S,edge=.25,n=16)
    spool(o,'Recess',(x,y-.83,z),r*.52,.36,K,n=6)
def face(o,x,y,z,w,h,base=I,accent=C):
    box(o,'Carriage',(x,y,z),(w,8,h),base,1.8)
    box(o,'Indicator bed',(x,y-4.3,z),(w*.69,1.5,h*.48),D,.5)
    for j in [-1,0,1]:box(o,'Witness',(x+j*w*.18,y-5.4,z),(w*.095,1,h*.31),accent if j!=-1 else B,.2)
def pin(o,x,y,z):
    spool(o,'Trunnion',(x,y,z),4.6,24,B)
    spool(o,'Cap',(x,y-13,z),7,2.6,B)
    detail(o,x,y-14.8,z,3.3)
def rail():
    # Two captured rectangular tongues. 36 mm remain engaged at full stroke.
    mid=pivot(root,'Intermediate',(0,0,0));tip=pivot(mid,'Tray',(0,0,0))
    sweep(mid,'X',0,76,1,63);sweep(tip,'X',0,76,24,88)
    for o,y,w in [(root,20,112),(mid,0,112)]:
        box(o,'Track spine',(0,y,0),(w,6,60),D,1.2)
        for s in [-1,1]:
            box(o,'Rail wall',(0,y-7.5,26*s),(w,9,8),S,1)
            box(o,'Lip',(0,y-13.5,23*s),(w,3,14),I,.55)
            box(o,'Guide stripe',(0,y-15.15,25*s),(w-6,.6,2),B,.12)
        box(o,'Travel datum',(-40,y-3.4,0),(20,.8,5),C,.16)
    for o,y in [(mid,20),(tip,0)]:
        box(o,'Tongue',(0,y-7.5,0),(112,7,42),T,.7)
        box(o,'Neck',(0,y-13.6,0),(112,8.2,29),J,.7)
    face(tip,0,-21,0,112,43)
    for x in (-47,47):detail(tip,x,-25.7,0)
    for x in (-45,45):spool(root,'Mount',(x,25,0),8,5,J,3)
def lift():
    # Parallelogram. The moving bridge stays parallel even between keys.
    box(root,'Anchor',(0,14,-48),(110,10,25),D,2)
    deck=pivot(root,'LevelDeck',(0,0,0))
    a,b=23,107
    for x in (-37,37):
        bar=pivot(root,'Rocker'+str(x),(x,0,-48))
        sweep(bar,'angle',a,b,1,88)
        box(bar,'Rod',(44,0,0),(74,12,15),I,1.6)
        box(bar,'Rod inset',(44,-6.2,0),(51,1.4,5),T,.3)
        for q in (0,88):spool(bar,'Bearing',(q,0,0),11,14,S,5.25)
        pin(root,x,0,-48)
        pin(deck,x,0,0)
    # Define deck as a counter-rotated child on one moving pivot.
    deck.parent=bar;deck.location=m((88,0,0));sweep(deck,'angle',-a,-b,1,88)
    # Right-hand origin is x=37. Translate all deck parts by -37 mm.
    for ob in list(col.objects):
        if ob.parent==deck:ob.location.x-=.037
    box(deck,'Deck beam',(-37,14,0),(109,10,22),T,1.7)
    box(deck,'Level support',(-37,13,15),(118,19,8),I,1.5)
    box(deck,'Datum',(-37,2.7,15),(64,2,4),C,.35)
def fold():
    # Offset opposed axes place the folded plates at three different levels.
    length=74
    a=pivot(root,'Leaf1',(0,0,-44))
    b=pivot(a,'Leaf2',(length/2,0,22))
    c=pivot(b,'Leaf3',(length,0,-44))
    sweep(b,'angle',180,0,1,49);sweep(c,'angle',-180,0,42,88)
    for j,(o,x,z) in enumerate(((a,0,0),(b,37,-22),(c,37,22))):
        face(o,x,-14,z,69,30,[I,T,I][j],[B,C,C][j])
        box(o,'Leaf',(x,3,z),(69,26,28),D,1.5)
        for q in (-26,26):detail(o,x+q,-18.6,z,2.7)
    for parent,child,x,z,s in [(a,b,37,22,1),(b,c,74,-44,-1)]:
        spool(parent,'Pintle',(x,0,z),3.1,44,B)
        for y in (-14,14):
            box(parent,'Root web',(x-5,y,z-6*s),(9,10,16),T,.7)
            spool(parent,'Outer knuckle',(x,y,z),6,11,S,3.5)
        spool(child,'Central knuckle',(0,0,0),6.3,15,B,3.7)
        box(child,'Leaf web',(8.6,0,-6*s),(9,12,16),T,.7)
        detail(parent,x,-22.3,z,4.9)
def fan():
    # Three mirrored support paths, each in its own sector around one common hub.
    spool(root,'Distributor',(0,13,0),69,10,J,24)
    spool(root,'Bezel',(0,7.9,0),40,3,I,24)
    spool(root,'Rim',(0,6,0),29,3,C,23)
    for i in range(3):
        station=pivot(root,'Station'+str(i),(0,0,0));station.rotation_euler.y=-2*pi*i/3
        spool(station,'Pivot',(58,3,0),5,24,B)
        spool(station,'Flange',(58,-10,0),8,3,B)
        detail(station,58,-12,0)
        arm=pivot(station,'Swing'+str(i),(58,0,0));sweep(arm,'angle',126,0,1,88)
        spool(arm,'Pivot seat',(0,0,0),10,11,T,5.6)
        box(arm,'Radial strut',(37,0,0),(56,10,17),I,1.3)
        box(arm,'Flow',(37,-5.2,0),(44,.9,4),B,.2)
        spool(arm,'Pod spindle',(73,-10,0),9,26,S)
        spool(arm,'Pod',(73,-26,0),31,16,I)
        spool(arm,'Pod lip',(73,-34,0),28,5,T,24)
        spool(arm,'Inlet',(73,-34,0),24,4,K)
        for t in [0,120,240]:
            p=(73+cos(radians(t))*13,-36,sin(radians(t))*13)
            spool(arm,'Nozzle',p,8.6,4,B,5.5)
            spool(arm,'Throat',p,5,2,C)
def wheel():
    box(root,'Pivot block',(0,28,0),(70,30,32),D,3)
    for x in (-24,24):spool(root,'Socket',(x,14,0),8,8,S,4)
    spool(root,'Pivot',(0,3,0),7.2,45,B)
    spool(root,'Head',(0,-15,0),12,8,B)
    detail(root,0,-19,0,5)
    arm=pivot(root,'Fork',(0,0,0));sweep(arm,'angle',180,0,2,86)
    spool(arm,'Root eye',(0,0,0),16,18,I,8)
    box(arm,'Arm',(0,0,-42),(24,15,58),I,2.6)
    box(arm,'Arm window',(0,-7.5,-42),(13,2,39),T,.45)
    box(arm,'Line',(0,-8.7,-40),(4,1,24),C,.22)
    spool(arm,'Axle housing',(0,0,-77),18,18,J)
    spool(arm,'Axle',(0,-32,-77),9,64,B)
    spindle=pivot(arm,'Wheel',(0,-42,-77))
    sweep(spindle,'angle',-180,0,2,86)
    spool(spindle,'Tire',(0,0,0),69,32,K,55,n=64,edge=3)
    spool(spindle,'Rim',(0,0,0),56,30,S,49,n=64,edge=1.3)
    spool(spindle,'Bearing',(0,0,0),19,36,B,10.1)
    for i in range(4):
        a=radians(90*i+45)
        box(spindle,'Spoke',(35*cos(a),0,35*sin(a)),(36,17,15),I,2.3,90*i+45)
    for i in range(24):
        a=i*pi/12
        box(spindle,'Tread',(69*cos(a),0,69*sin(a)),(4,27,12),J,.9,15*i)
    spool(spindle,'Datum',(0,-17,0),54,4,C,50,n=64)
    spool(arm,'Axle cap',(0,-63,-77),14,4,D)
    detail(arm,0,-65,-77,5)
def shell():
    # The two sliding-free doors ARE the doubly curved skin. No extra sphere.
    box(root,'Frame',(0,-96,0),(212,13,108),J,3)
    box(root,'Bay',(0,-104,0),(151,7,87),D,2)
    for x in range(-52,53,26):
        box(root,'Port',(x,-109,0),(13,5,58),B,1)
        box(root,'Flow',(x,-112,0),(6,2,35),C,.4)
    for s in (-1,1):
        spool(root,'Axis',(s*102,-112,0),4,116,B,axis='Z')
        for z in (-49,49):
            box(root,'Jamb',(s*102,-104,z),(15,18,14),T,1)
            spool(root,'Fixed bush',(s*102,-112,z),7,15,S,axis='Z')
        door=pivot(root,'Leaf'+str(s),(s*102,-112,0));sweep(door,'yaw',0,s*110,1 if s==1 else 9,80 if s==1 else 88)
        spool(door,'Knuckle',(0,0,0),7.8,79,B,4.7,axis='Z')
        box(door,'Rib',(-s*7.9,-11,0),(6.4,28,74),T,.9)
        def patch(name,x0,x1,z0,z1,r0,r1,color,nx,nz):
            v=[];f=[]
            def quad(i,j,k,l):f.append((i,j,k,l))
            a=nx+1;b=a*(nz+1)
            for radius in (r0,r1):
                for j in range(nz+1):
                    z=z0+(z1-z0)*j/nz
                    for i in range(nx+1):
                        x=x0+(x1-x0)*i/nx
                        v.append((s*(x-102),112-math.sqrt(radius*radius-x*x-z*z),z))
            for j in range(nz):
                for i in range(nx):
                    h=j*a+i
                    for off in (0,b):
                        k=h+off;quad(k,k+1,k+a+1,k+a)
                    if not j:quad(h,h+1,h+1+b,h+b)
                    if j==nz-1:quad(h+a,h+a+1,h+a+1+b,h+a+b)
                    if not i:quad(h,h+a,h+a+b,h+b)
                    if i==nx-1:quad(h+1,h+a+1,h+a+b+1,h+b+1)
            part(door,name,v,f,color,0)
        patch('Shell',2.5,95,-61,61,159,168,I,20,22)
        patch('Seam',3,9,-56,56,167,169.5,T,2,18)
        patch('Indicator',13,63,-7,7,167,170,D,12,3)
        patch('Beacon',17,53,-3,3,169,170.8,C,10,2)
def dock():
    # Socket axis X. Pin travel Z is sequenced AFTER capture.
    box(root,'Socket plate',(-91,0,0),(13,92,98),D,3)
    for z in (-31,31):
        box(root,'Rail',(-53,11,z),(75,47,12),I,2)
        box(root,'Stripe',(-54,-12.6,z),(55,1.2,4),B,.25)
    for y in (-29,29):
        box(root,'Throat',(-70.8,y,0),(28,10,51),T,1)
    for z in (-16,16):
        spool(root,'Guide',(-59,0,z),4.5,60,B,axis='X')
        spool(root,'Heel',(-80,0,z),7,7,T,axis='X')
    carriage=pivot(root,'Probe',(0,0,0));sweep(carriage,'X',0,112,24,88)
    # Upper and lower blocks with a central groove for the vertical crossbolt.
    for z in (-16,16):
        spool(carriage,'Socket',(-34,0,z),8.3,68,S,5.2,'X')
        box(carriage,'Tang',(-29,0,8.1*(1 if z>0 else -1)),(60,16,5.7),T,1)
    box(carriage,'Yoke',(12,0,0),(24,68,61),I,2)
    spool(carriage,'Coupler',(33,0,0),29,21,D,9,'X')
    spool(carriage,'Datum',(44,0,0),25,4,B,17,'X')
    face(carriage,12,-37,0,22,43)
    # Front locking pin crosses a collar on the tongue after the yoke has seated.
    box(carriage,'Lug stem',(-13,-23,0),(34,12,11),S,.7)
    spool(carriage,'Lug',(-36,-23,0),10,13,B,5.8,axis='Z')
    box(root,'Keeper',(-36,-39,25),(24,14,25),J,1.5)
    spool(root,'Pin sleeve',(-36,-23,16),9.6,14,T,5.9,axis='Z')
    box(root,'Sleeve support',(-36,-33.6,16),(14,8,12),T,.8)
    box(root,'Keeper stay',(-65,-40,26),(46,10,10),T,1)
    lock=pivot(root,'Crossbolt',(-36,-23,0));sweep(lock,'Z',0,22,1,21)
    spool(lock,'Bolt',(0,0,8),5,40,S,axis='Z')
    box(lock,'Pull tab',(0,0,33),(18,14,10),H,1)
    detail(lock,0,-7,33,3)
def merge_channels(path):
    raw=path.read_bytes()
    l=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+l])
    track=dict(name=code+'_Cycle',channels=[],samplers=[])
    for clip in doc['animations']:
        for ch in clip['channels']:
            ch['sampler']+=len(track['samplers'])
            track['channels'].append(ch)
        track['samplers'].extend(clip['samplers'])
    doc['animations']=[track]
    chunk=bytearray(raw[20+l:])
    for idx in {t['input'] for t in track['samplers']}:
        a=doc['accessors'][idx];v=doc['bufferViews'][a['bufferView']]
        assert a['count']==205 and a['type']=='SCALAR' and a['componentType']==5126
        offset=8+v.get('byteOffset',0)+a.get('byteOffset',0)
        struct.pack_into('<205f',chunk,offset,*[j/24 for j in range(205)])
        a['min']=[0.0];a['max']=[8.5]
    h=json.dumps(doc,separators=(',',':')).encode()
    h+=b' '*(-len(h)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(h)+len(chunk),len(h),b'JSON')+h+chunk)
def save():
    path=out/code;path.mkdir(exist_ok=True)
    col.asset_mark();col.asset_data.description='7274 | '+col.name+' | 24 fps | 1-205'
    scene.frame_set(88);bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True);bpy.context.view_layer.objects.active=root
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active
                v.overlay.show_overlays=False;v.shading.color_type='MATERIAL';v.clip_start=.0002
                v.region_3d.view_distance=.48
                v.region_3d.view_rotation=Vector((.35,1,-.35)).to_track_quat('-Z','Y')
                v.region_3d.view_perspective='ORTHO'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path/(code+'.blend')),compress=True)=={'FINISHED'}
    bpy.ops.object.select_all(action='SELECT')
    assert bpy.ops.export_scene.gltf(filepath=str(path/(code+'.glb')),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='SCENE',export_force_sampling=True,export_frame_range=True,export_optimize_animation_size=True,export_cameras=False,export_lights=False)=={'FINISHED'}
    merge_channels(path/(code+'.glb'))
    (path/'joints.json').write_text(json.dumps(dict(name=col.name,drives=log),indent=2)+'\n')
    print('SAVED',code,len(col.objects),flush=True)
for key,title,build in [('A','Double slide',rail),('B','Level lift',lift),('C','Z fold',fold),('D','Orbit',fan),('E','Wheel return',wheel),('F','Split shell',shell),('G','Guide and lock',dock)]:
    if argv[1:] and key not in argv[1:]:continue
    begin(key,title);build();save()
