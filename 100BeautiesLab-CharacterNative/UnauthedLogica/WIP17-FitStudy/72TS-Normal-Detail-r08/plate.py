"""Blender 5.3. GPU-only Cycles inspection plate from the GLBs at frame 102."""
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
sc.cycles.samples = 16
sc.cycles.max_bounces = 3
sc.render.threads_mode,sc.render.threads = "FIXED",1
print("DEVICE",sc.cycles.device,[(x.name,x.type) for x in prefs.devices if x.use],
      sc.cycles.denoiser,sc.cycles.denoising_use_gpu,flush=True)
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage = 1800,1100,100
sc.view_settings.view_transform = "AgX"
sc.world = bpy.data.worlds.new("Softbox")
sc.world.color = (.38,.45,.58)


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


cam = sc.camera = obj("Detail",bpy.data.cameras.new("Inspection"))
cam.data.type,cam.data.ortho_scale = "ORTHO",1.8
cam.location = (0,0,4)
for pos,power,size in [((-1.8,2.5,2),170,1.6),((2,.2,2),88,2),((.3,-1.5,.4),36,1)]:
    lamp = obj("Light",bpy.data.lights.new("Area","AREA"))
    lamp.data.energy,lamp.data.size = power,size
    lamp.location = pos
    lamp.rotation_euler = (-Vector(pos)).to_track_quat("-Z","Y").to_euler()

bg = material("slate",(.012,.021,.035))
ink = material("paper",(.74,.84,.96),True)
accent = material("accent",(.28,.78,.70),True)
mesh("back",[(-2,-1,-.8),(2,-1,-.8),(2,1,-.8),(-2,1,-.8)],[(0,1,2,3)],bg)


def label(body,x,y,size,color=ink):
    font = bpy.data.curves.new("Caption","FONT")
    font.body,font.align_x,font.align_y,font.size = body,"CENTER","CENTER",size*.001
    ob = obj(body,font)
    ob.location = (x*.001,y*.001,.53)
    font.materials.append(color)


def load(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I",raw,12)[0]
    d = json.loads(raw[20:20+size])
    def array(i):
        a = d["accessors"][i]
        off = d["bufferViews"][a["bufferView"]].get("byteOffset",0)+a.get("byteOffset",0)
        width = {"SCALAR":1,"VEC3":3,"VEC4":4}[a["type"]]
        dtype = {5126:"<f4",5125:"<u4",5123:"<u2"}[a["componentType"]]
        return np.frombuffer(raw,dtype,a["count"]*width,28+size+off).reshape(-1,width)
    anim, = d["animations"]
    for ch in anim["channels"]:
        sample = anim["samplers"][ch["sampler"]]
        i = np.searchsorted(array(sample["input"]).ravel(),102/24,"right")-1
        tgt = ch["target"]
        d["nodes"][tgt["node"]][tgt["path"]] = array(sample["output"])[max(i,0)]
    palette = [material(m["name"],m["pbrMetallicRoughness"]["baseColorFactor"][:3])
               for m in d["materials"][:7]]
    def rot(n):
        x,y,z,w = n["rotation"]
        return np.array(Quaternion((w,x,y,z)).to_matrix())
    boot = next(n for n in d["nodes"] if n["name"]=="X0__boot")
    parts = []
    for n in d["nodes"]:
        key = n["name"]
        if not (key.startswith("X0__") or key in
                ["Original__TS "+k+tail for k in ("hip cover","pivot cap") for tail in ("",".001")]):
            continue
        for prim in d["meshes"][n["mesh"]]["primitives"]:
            v = array(prim["attributes"]["POSITION"])@rot(n).T+n["translation"]
            local = (v-boot["translation"])@rot(boot)*1000+[0,0,10.5]
            f = array(prim["indices"]).reshape(-1,3)
            parts.append((key,local,f,palette[prim["material"]]))
    return parts


def place(parts,view,center,scale,x,y,mode="full"):
    eye = Vector(view).normalized()
    right = Vector((0,0,1)).cross(eye).normalized()
    basis = np.stack([right,eye.cross(right),eye],axis=1)
    shifts = {"lower10":22,"lowerPin":8,"lowerEnd":-8,"lowerCap":-23}
    for key,v,f,m in parts:
        if mode=="full" and "__rail" in key and not key.endswith("__rail4"):
            continue
        if mode=="ankle" and not (key=="X0__boot" or key.startswith("X0__toe") or
                key.split("__")[-1] in ("lower9","lower10","lowerEnd","lowerPin","lowerCap")):
            continue
        if mode=="exploded":
            if not key.startswith("X0__-1__") or key.split("__")[-1] not in shifts:
                continue
            v = v+[0,shifts[key.split("__")[-1]],0]
        xyz = ((v-center)@basis*scale+[x,y,0])*.001
        mesh(key,xyz.tolist(),f.tolist(),m)


old = load(HERE.parent/"72TS4030-Detail-r07/72TS4030-CoreDeploy205-r07.glb")
new = load(OUT/"72TS4030-CoreDeploy205-r08.glb")
label("72TS 4030     /     SCISSOR LEG",-480,497,37)
label("ANKLE     /     RIGID PARTS",398,497,32)
for parts,x,name in [(old,-675,"r07"),(new,-290,"r08")]:
    label(name,x,420,32,accent)
    place(parts,(-.39,-1,.13),(0,0,191),2.18,x,-42)
for parts,x,name in [(old,120,"r07"),(new,584,"r08")]:
    label(name,x,420,32,accent)
    place(parts,(.84,-1,.39),(0,0,19),2.40,x,246,"ankle")
label("r08    /    EXPLODED VIEW",396,34,28,accent)
place(new,(-1.8,-1,.24),(26,-27,26),13,392,-216,"exploded")
for x,caption in [(100,"Blade"),(294,"Pin"),(480,"Bearing"),(698,"Cap")]:
    label(caption,x,-461,25)
label("CoreDeploy    /    102 F",-481,-509,21,accent)
sc.render.filepath = str(OUT/"detail.png")
bpy.ops.render.render(write_still=True)
