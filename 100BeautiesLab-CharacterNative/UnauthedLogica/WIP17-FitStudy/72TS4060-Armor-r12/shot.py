import bpy,sys,re
from math import *
from mathutils import Vector
A=sys.argv[sys.argv.index("--")+1:]; W=A[0]; DR="draft" in A; ON=[a for a in A if re.fullmatch(r"\d\d",a)]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine="CYCLES"; pf=bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type="OPTIX"; pf.refresh_devices()
for d in pf.devices: d.use=d.type=="OPTIX"
assert any(d.use for d in pf.devices)
c=sc.cycles; c.device="GPU"; c.samples=16 if DR else 96; c.max_bounces=5; c.use_denoising=True; c.denoiser="OPTIX"; c.denoising_use_gpu=True; sc.render.threads_mode="FIXED"; sc.render.threads=2
sc.view_settings.view_transform="Khronos PBR Neutral"; sc.view_settings.exposure=-.85; sc.world=bpy.data.worlds.new("W"); sc.world.use_nodes=True; sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.62,.65,.72,1); sc.world.node_tree.nodes["Background"].inputs[1].default_value=.55; sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=W+"/72TS4060-Armor-r12.glb",merge_vertices=False)
for o in bpy.data.objects:
    if o.type=="MESH" and not o.name.startswith("Head"): o.data.shade_flat()
m=bpy.data.materials.new("floor"); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(.62,.65,.71,1); b.inputs["Roughness"].default_value=.55
me=bpy.data.meshes.new("f"); me.from_pydata([(-20,-20,-.0001),(20,-20,-.0001),(20,20,-.0001),(-20,20,-.0001)],[],[(0,1,2,3)]); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("f",me))
for p,e,s,q in(((-1.1,-1.4,1.8),60,1.1,(1,.94,.86)),((1.3,-.6,1),26,1.4,(.84,.91,1)),((.4,.8,1.45),60,1,(1,.97,.93))):
    L=bpy.data.lights.new("a","AREA"); L.energy=e; L.size=s; L.color=q; o=bpy.data.objects.new("a",L); sc.collection.objects.link(o); o.location=p; o.rotation_euler=(Vector((0,0,.22))-o.location).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type="ORTHO"; cam.data.clip_end=60
sc.render.resolution_x=sc.render.resolution_y=1200; sc.render.resolution_percentage=60 if DR else 100
C=(0,0,.1747)
for n,f,v,at,s in(("01",0,(0,-1,.06),C,.412),("02",0,(.72,-1,.53),C,.412),("03",0,None,C,.412),("04",48,(.62,-1,.42),(0,0,.30),1.25),("05",102,(0,-1,.09),(0,0,.295),.70),("06",102,(.62,-1,.34),(0,0,.28),.80),("07",102,(1,.75,.35),(0,.03,.28),.80),("08",102,(.55,-1,.5),(.1,-.05,.16),.40),("09",80,(.62,-1,.42),(0,0,.30),1.25),("11",12,(.62,-1,.42),(0,0,.28),1.5),("12",26,(.62,-1,.42),(0,0,.28),1.5),("13",40,(.62,-1,.42),(0,0,.28),1.5),("14",54,(.62,-1,.42),(0,0,.28),1.5),("15",68,(.62,-1,.42),(0,0,.28),1.5),("16",84,(.62,-1,.42),(0,0,.28),1.5)):
    if ON and n not in ON: continue
    sc.frame_set(f); d=Vector(v).normalized() if v else Vector((0,0,1)); cam.location=Vector(at)+d*6; cam.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler() if v else (0,0,0); cam.data.ortho_scale=s; sc.render.filepath=f"{W}/{n}.png"; bpy.ops.render.render(write_still=True)
