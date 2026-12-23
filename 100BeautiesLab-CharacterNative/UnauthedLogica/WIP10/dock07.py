"""Rigid 181 and 182 docking. Blender -b --factory-startup -P dock07.py -- series10"""
"""Render posed geometry, never a collage of thumbnails. Run with -- SERIES_ROOT [--catalog]."""
import math,json,sys,bpy
from pathlib import Path
from collections import defaultdict
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

base=Path(sys.argv[sys.argv.index("--")+1]).resolve()
arm=base/"Armored"
catalog="--catalog" in sys.argv
spec=json.loads((arm/"7274-armored-wip.json").read_text(encoding="utf8"))
palette={}
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
def read(num,armed):
    tag="7274IS"+num+("-Armored" if armed else "")
    return Capture((arm if armed else base)/tag).at(1 if armed or '--cores' in sys.argv else 88,not armed)
def studio():
    bpy.ops.wm.read_homefile(use_empty=True)
    global s
    s=bpy.context.scene
    s.world=bpy.data.worlds.new("Studio")

def emit(geo,label,transform):
    chunk=defaultdict(lambda:([],[]))
    for verts,polys,k,_ in geo.values():
        points,faces=chunk[k]
        index=len(points)
        points.extend(transform@v for v in verts)
        faces.extend(tuple(j+index for j in f) for f in polys)
    for key,(points,faces) in chunk.items():
        m=bpy.data.meshes.new(label)
        m.from_pydata(points,[],faces)
        m.update()
        ob=bpy.data.objects.new(label,m)
        s.collection.objects.link(ob)
        if key not in palette:
            mat=bpy.data.materials.new("Shell")
            mat.diffuse_color=key
            if not catalog:
                mat.use_nodes=True
                shader=next(node for node in mat.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
                shader.inputs["Base Color"].default_value=key
                shader.inputs["Metallic"].default_value=.22 if key[0]>.5 else .34
                shader.inputs["Roughness"].default_value=.42
            palette[key]=mat
        m.materials.append(palette[key])


"""Assembly of the two complete posed chassis. Each mesh is used exactly once.
Coordinates in metres and +Y toward rear. Rigid transformations only.
"""
def tr(start,target,rotation):
    return Matrix.Translation(Vector(target)) @ rotation @ Matrix.Translation(-Vector(start))
def align(a,b):
    return Vector(a).normalized().rotation_difference(Vector(b).normalized()).to_matrix().to_4x4()
def rotate(a,ax):
    return Matrix.Rotation(math.radians(a),4,ax)


I=Matrix.Identity(4)
T=Matrix.Translation
V=Vector
def ease(f,a,b):
    u=min(1,max(0,(f-a)/(b-a)))
    return u*u*(3-2*u)

def transforms(f):
    # Distances in metres. +Y rearward. The two backs face one another.
    d={}
    u=ease(f,7,65)
    yaw=rotate(180,"Z")
    approach=ease(f,72,147)
    lift=ease(f,8,49)
    m=T((0,1.37-.852*approach,.13*lift))@yaw
    d["181"]=I
    d["182"]=m
    drop=ease(f,131,150)
    stroke=ease(f,144,175)
    lock=ease(f,176,195)
    d["Tongue"]=T((0,-.329*stroke,-.109*drop+.045*lock))@m
    d["Rail"]=T((0,-.16*stroke,-.081*drop+.046*lock))@m
    d["Slide heel"]=T((0,-.026*stroke,-.075*drop+.036*lock))@m
    # After seating, the 31 mm pin ends at 597 mm in the 562..600 mm bore.
    for p,side in (("left",1),("right",-1)):
        q="right" if p=="left" else "left"
        a=V((side*.355,0,1.073))
        b=a-V((0,0,.232))
        up=tr(a,a,rotate(-u*16,"X"))
        fore=tr(b,up@b,rotate(-u*67,"X")@rotate(-side*5*u,"Y"))
        d[p+" upper"]=up
        d[p+" main"]=fore
        d[p+" barrel"]=fore@tr((side*.355,0,.58),(side*.355,0,.58),rotate(side*120*ease(f,155,197),"Z"))
        # Each leg root is locked to its own point on the swivelling axle.
        start=V((-side*.138,0,.547))
        a0=m@start
        r=ease(f,34,88)
        slide=ease(f,92,177)
        dest=V((side*(.138+.442*ease(f,18,58)),a0.y-.570*slide,a0.z+.425*r))
        rack=tr(start,dest,rotate(90*r,"X")@rotate(-side*90*r,"Y")@yaw)
        d[p+" rack"]=rack
        for key,pt,end,spin in (("bridge",(-side*.293,.007,.935),(side*.440,.231,1.102),-side*90),
                               ("motor",(-side*.288,0,.820),(side*.321,.365,1.103),-side*90)):
            r=ease(f,80,144)
            pt=V(pt)
            pt2=(m@pt).lerp(V(end),r)
            d[p+" "+key]=tr(pt,pt2,rotate(spin*r,"Z")@yaw)
        for front in (True,False):
            sign_y=-1 if front else 1
            title=p+(" high" if front else " low")
            root=V((-.224*side,sign_y*.135,.547))
            knee=V((-.224*side,sign_y*.280,.245 if front else .33016))
            axis=(knee-root).normalized()
            # Keep coupling rings on their original struts, no cut-through of a closed ring.
            aim=V((side*(.53 if front else .80),-1,.54 if front else -.17))
            out=V((side*(-.12 if front else .08),-1,.02 if front else .12))
            h=ease(f,56 if front else 59,124 if front else 136)
            rot=I.lerp(align(yaw.to_3x3()@axis,aim),h)@yaw
            # Both ends of each strut undergo the same rotation.
            arm=tr(root,rack@root,rot)
            hand=tr(knee,arm@knee,I.lerp(align((0,0,-1),out),ease(f,72,143))@yaw)
            d[title]=arm
            d[title+" hand"]=hand
    return d
def owner(alice,n,b):
    if alice:
        for p in ("left","right"):
            if b==p+"UpperArm":return p+" upper"
            if b==p+"LowerArm":return p+" main"
            if b==p+"Hand":return p+" barrel"
        return "181"
    if n in ("Waist tongue","Waist pin","Waist stop"):return "Tongue"
    if n=="Waist slide":return "Rail"
    if n=="Slide heel":return n
    for p in ("left","right"):
        side="right" if p=="left" else "left"
        if n!=p+" vent" and n.startswith((p+" mantle",p+" vent",p+" carry")):return side+" bridge"
        if n==p+" carrier":return side+" motor"
        if n==p+" leg axle":return side+" rack"
        if b==p+"UpperArm":return side+" high"
        if b in (p+"LowerArm",p+"Hand"):return side+" high hand"
        if b==p+"UpperLeg":return side+" low"
        if b in (p+"LowerLeg",p+"Foot"):return side+" low hand"
    return "182"

study=base/"DockStudy"
study.mkdir(exist_ok=True)
groups=defaultdict(dict)
for tag in ("181","182"):
    for n,g in read(tag,True).items():
        groups[owner(tag=="181",n,g[3])][tag+" "+n]=g
studio()
s.frame_start=1;s.frame_end=205;s.render.fps=24
parents={}
for key,parts in groups.items():
    ob=bpy.data.objects.new(key,None)
    s.collection.objects.link(ob)
    parents[key]=ob
    ob.rotation_mode="QUATERNION"
    before=set(s.objects)
    emit(parts,key,I)
    for child in set(s.objects)-before:child.parent=ob
last={}
for f in range(1,206):
    d=transforms(f)
    assert set(d)==set(groups),set(d)^set(groups)
    for name,mat in d.items():
        assert abs(mat.to_3x3().determinant()-1)<.00001
        ob=parents[name]
        q=mat.to_quaternion()
        if name in last:q.make_compatible(last[name])
        ob.location=mat.translation
        ob.rotation_quaternion=q
        last[name]=q
        ob.keyframe_insert("location",frame=f)
        ob.keyframe_insert("rotation_quaternion",frame=f)
for name,obj in parents.items():
    act=obj.animation_data.action
    for fc in act.layers[0].strips[0].channelbag(obj.animation_data.action_slot).fcurves:
        for k in fc.keyframe_points:k.interpolation="LINEAR"
for f,n in [(1,"START"),(60,"LIFT"),(147,"REAR"),(175,"SLIDE"),(195,"LOCK")]:
    s.timeline_markers.new(n,frame=f)
s.frame_set(205)
bpy.ops.wm.save_as_mainfile(filepath=str(study/"181-182-dock.blend"))
bpy.ops.export_scene.gltf(filepath=str(study/"181-182-dock.glb"),export_format="GLB",
        export_animations=True,export_animation_mode="SCENE", export_force_sampling=True,
        export_frame_range=True,export_optimize_animation_size=True)
# Blender writes a separate action for each owner. Rebase to zero seconds
# and combine the disjoint target channels into one glTF AnimationMixer clip.
import struct
path=study/"181-182-dock.glb"
raw=path.read_bytes()
L=struct.unpack_from("<I",raw,12)[0]
gltf=json.loads(raw[20:20+L])
buf=bytearray(raw[28+L:])
clip=dict(name="Dock181182",samplers=[],channels=[])
done=set()
for part in gltf["animations"]:
    for ch in part["channels"]:
        target=ch["target"]
        assert target["path"] in ("translation","rotation")
        samp=part["samplers"][ch["sampler"]]
        ix=samp["input"]
        t=gltf["accessors"][ix]
        offset=gltf["bufferViews"][t["bufferView"]].get("byteOffset",0)+t.get("byteOffset",0)
        if offset not in done:
            assert t["count"]==205
            struct.pack_into("<205f",buf,offset,*(i/24 for i in range(205)))
            done.add(offset)
        t["min"]=[0];t["max"]=[8.5]
        ch["sampler"]=len(clip["samplers"])
        clip["samplers"].append(samp)
        clip["channels"].append(ch)
gltf["animations"]=[clip]
header=json.dumps(gltf,separators=(",",":")).encode()
header+=b" "*(-len(header)%4)
path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,28+len(header)+len(buf),len(header),b"JSON")+header+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
def posed(f):
    D=transforms(f)
    return {n:([D[k]@v for v in pts],polys,col,b) for k,g in groups.items() for n,(pts,polys,col,b) in g.items()}
d=transforms(205)
ends={}
for p,sign in (("left",1),("right",-1)):
    for title,point in [(" barrel",(sign*.355,0,1.073-.558)),(" high hand",(-sign*.224,-.28,0)),(" low hand",(-sign*.224,.28,0))]:
        k=p+title
        ends[k]=list(d[k]@V(point))
assert all(y<-.3 for x,y,z in ends.values()),ends
pin=d["Tongue"]@V((0,.189,.531))
assert (pin-V((0,0,.597))).length<1e-5
report=dict(study="rigid assembly",groups={k:len(v) for k,v in groups.items()},tips_m=ends,pin_m=list(pin),
            frames=205,fps=24,shoulder_slot="original 182 leg axle",socket_mm=[562,600],rear_plug_mm=[244,280])
(study/"pose.json").write_text(json.dumps(report,indent=2)+"\n")
studio()
palette.clear()
catalog=True
s.render.engine='BLENDER_WORKBENCH'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=80
s.render.dither_intensity=0
s.render.resolution_percentage=100
s.render.resolution_x=2352
s.render.resolution_y=1392
s.world.color=(.78,.852,.91)
s.view_settings.view_transform='Standard'
v=s.display.shading
v.light='STUDIO'
v.studio_light='paint.sl'
v.color_type='MATERIAL'
v.show_shadows=False
v.show_specular_highlight=True
v.show_cavity=True
v.cavity_type='BOTH'
v.curvature_ridge_factor=1.05
v.curvature_valley_factor=1.25
v.show_object_outline=True
v.object_outline_color=(.065,.095,.115)
s.display.render_aa='8'
camera=bpy.data.cameras.new('Camera')
cam=bpy.data.objects.new('Camera',camera)
s.collection.objects.link(cam)
s.camera=cam
camera.type='ORTHO'
camera.ortho_scale=4.90
cam.location=(0,-12,0)
cam.rotation_euler.x=math.pi/2

ink=bpy.data.materials.new("Ink")
ink.diffuse_color=(.009,.032,.048,1)
accent=bpy.data.materials.new("Accent")
accent.diffuse_color=(.016,.23,.24,1)
def caption(x,z,string,size,mat=ink,align='CENTER'):
    d=bpy.data.curves.new("Label","FONT")
    d.body=string
    d.align_x=align
    d.align_y="CENTER"
    d.size=size
    d.materials.append(mat)
    o=bpy.data.objects.new("Label",d)
    s.collection.objects.link(o)
    o.rotation_euler.x=math.pi/2
    o.location=(x,-4,z)

def view(parts,name,x,z,az,el,scale=1):
    mat=Matrix.Rotation(math.radians(el),4,'X') @ Matrix.Rotation(math.radians(-az),4,'Z') @ Matrix.Scale(scale,4)
    vs=[mat@v for verts,_,_,_ in parts.values() for v in verts]
    mid=Vector([(min(v[i] for v in vs)+max(v[i] for v in vs))/2 for i in range(3)])
    emit(parts,name,Matrix.Translation(Vector((x,0,z))-mid) @ mat)

s.render.resolution_x=2688
s.render.resolution_y=1728
camera.ortho_scale=7.3
caption(-3.42,2.02,"7274IS181   +   182",.20,ink,"LEFT")
caption(3.42,2.04,"DOCKING     /     WIP 10     +     24 FPS",.093,accent,"RIGHT")
for f,x,a,n in [(1,-2.42,74,"01    /    SEPARATE"),(82,0,55,"02    /    SWING"),(150,2.42,75,"03    /    SLIDE")]:
    view(posed(f),n,x,.98,a,9,.87)
    caption(x,.10,n,.073,ink)
pair=posed(205)
view(pair,"front",-1.73,-1.03,5,7,1.22)
view(pair,"rear",1.73,-1.03,132,15,1.22)
caption(-1.73,-2.16,"04    /    SIX ARMS      +      TWIN TRACKS",.079,accent)
caption(1.73,-2.16,"05    /    REAR LOCK      +      WAIST PIN",.079,accent)
s.render.filepath=str(study/"181-182-fit.png")
bpy.ops.render.render(write_still=True)
for o in list(s.objects):
    if o.type in {"MESH","FONT"}:bpy.data.objects.remove(o,do_unlink=True)
s.render.resolution_x=1700;s.render.resolution_y=1440
camera.ortho_scale=2.45
view(pair,"docked",0,0,20,10,1)
s.render.filepath=str(study/"181-182-dock.png")
bpy.ops.render.render(write_still=True)
