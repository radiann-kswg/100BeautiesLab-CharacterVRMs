"""Blender 5.3. GPU-only Cycles inspection plate from the GLBs of the articulated armor."""
from pathlib import Path
import sys
import struct
import json
import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[sys.argv.index("--")+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX","CUDA"):
    prefs.compute_device_type = backend
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type==backend and "5060 Ti" in dev.name
    if any(d.use for d in prefs.devices):
        break
else:
    raise RuntimeError("no GPU")
sc.cycles.device = "GPU"
sc.cycles.denoiser = "OPTIX" if backend=="OPTIX" else "OPENIMAGEDENOISE"
sc.cycles.denoising_use_gpu = sc.cycles.use_denoising = True
sc.cycles.samples = 12
sc.cycles.max_bounces = 3
sc.render.threads_mode,sc.render.threads = "FIXED",1
print("DEVICE",sc.cycles.device,[(x.name,x.type) for x in prefs.devices if x.use],
      sc.cycles.denoiser,sc.cycles.denoising_use_gpu,flush=True)
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage = 1200,1200,100
sc.view_settings.view_transform = "AgX"
sc.world = bpy.data.worlds.new("Softbox")
sc.world.color = (.72,.76,.85)


def obj(name,dat):
    o = bpy.data.objects.new(name,dat)
    sc.collection.objects.link(o)
    return o


def material(name,rgb,emit=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value = [*rgb,1]
    n.inputs["Metallic"].default_value = .5 if name in ("steel","gold","mist") else .08
    n.inputs["Roughness"].default_value = .35
    if emit:
        n.inputs["Emission Color"].default_value = [*rgb,1]
        n.inputs["Emission Strength"].default_value = 1.
    return mat


def mesh(name, v, f, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(v,[],f)
    data.update()
    data.materials.append(mat)
    return obj(name,data)


sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
from probe import decode

cam = sc.camera = obj("Study",bpy.data.cameras.new("Study"))
cam.data.type = "ORTHO"
for pos,power,size,color in [((-1.1,-1.4,1.8),55,1.1,(1,.93,.83)),
        ((1.3,-.6,1),25,1.4,(.81,.9,1)),((.4,.8,1.45),70,1.,(1,.96,.91))]:
    lamp = obj("Softbox",bpy.data.lights.new("Area","AREA"))
    lamp.data.energy,lamp.data.size,lamp.data.color = power,size,color
    lamp.location = pos
    lamp.rotation_euler = (Vector((0,0,.22))-Vector(pos)).to_track_quat("-Z","Y").to_euler()
floor = material("Floor",(.86,.89,.95))
mesh("Floor",[(-20,-20,-.0001),(20,-20,-.0001),(20,20,-.0001),(-20,20,-.0001)],[(0,1,2,3)],floor)
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.exposure = -.95
floor.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value = (.9,.92,1.,1.)
floor.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = 1.2
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"


def setup(k):
    path = HERE/k/"CoreDeploy.glb"
    if not path.exists():
        path = OUT/(k+".glb")
    g,world = decode(path)
    raw = path.read_bytes()
    start = 28+struct.unpack_from("<I",raw,12)[0]
    view = g["bufferViews"][g["images"][0]["bufferView"]]
    start += view.get("byteOffset",0)
    tex = OUT/(k+"-texture.png")
    tex.write_bytes(raw[start:start+view["byteLength"]])
    mats = []
    for m in g["materials"]:
        p = m["pbrMetallicRoughness"]
        rgb = p["baseColorFactor"][:3]
        mat = material(m["name"],rgb,m["name"]=="eyes")
        if "baseColorTexture" in p:
            nodes = mat.node_tree.nodes
            src = nodes.new("ShaderNodeTexImage")
            src.image = bpy.data.images.load(str(tex))
            src.extension = "EXTEND"
            mix = nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.
            mix.inputs[1].default_value = [*rgb,1]
            mat.node_tree.links.new(src.outputs[0],mix.inputs[2])
            mat.node_tree.links.new(mix.outputs[0],nodes.get("Principled BSDF").inputs["Base Color"])
        mats.append(mat)
    return world,mats


def pose(world,mats,frame):
    groups = {}
    for key,v,f,m,uv in world(frame):
        groups.setdefault(m,[]).append((v[f],uv[f] if uv is not None else None))
    items,points = [],[]
    for m,group in groups.items():
        v = np.vstack([x for x,_ in group]).reshape(-1,3)*.001
        points.append(v)
        ob = mesh(str(m),v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),mats[m])
        if group[0][1] is not None:
            uv = np.vstack([x for _,x in group]).reshape(-1,2).copy()
            uv[:,1] = 1-uv[:,1]
            ob.data.uv_layers.new(name="Serial").data.foreach_set("uv",uv.ravel())
        items.append(ob)
    return items,np.vstack(points)


for k in ("4030","4052"):
    world,mats = setup(k)
    for frame,views in [(0,[(1,(0,-1,.06)),(2,(.72,-1,.53)),(3,(0,0,1))]),
                        (23,[(4,(.44,-1,.42))]),(102,[(5,(0,-1,.09)),(6,(.39,-1,.34))])]:
        if "--draft" in sys.argv:
            views = [(i,v) for i,v in views if i in (2,3,4,6)]
            sc.render.resolution_percentage = 54
            sc.cycles.samples = 5
        if not views:
            continue
        items,pts = pose(world,mats,frame)
        if frame==23:
            import guide
            links = {}
            for name,root,start,end in guide.assemblies(world,frame):
                for v,f,m in guide.cylinders(start,end):
                    items.append(mesh(name,(v*.001).tolist(),f,mats[m]))
                links[name] = dict(root=root,from_mm=start.tolist(),to_mm=end.tolist())
            print("GUIDES",k,len(links),flush=True)
            (OUT/(k+"-guides.json")).write_text(json.dumps(links,indent=2)+"\n","utf8",newline="\n")
        for i,view in views:
            angle = Vector(view).normalized()
            q = (-angle).to_track_quat("-Z","Y") if i!=3 else Quaternion((1,0,0,0))
            screen = np.asarray(q.to_matrix())
            bounds = pts@screen
            center = screen@((bounds.min(0)+bounds.max(0))*.5)
            cam.location = Vector(center)+angle*2.5
            cam.rotation_euler = q.to_euler()
            cam.data.ortho_scale = .412 if frame==0 else max(np.ptp(bounds[:,:2],axis=0))*1.15
            sc.render.filepath = str(OUT/f"{k}-{i:02}.png")
            bpy.ops.render.render(write_still=True)
        for item in items:
            data = item.data
            bpy.data.objects.remove(item,do_unlink=True)
            bpy.data.meshes.remove(data)
