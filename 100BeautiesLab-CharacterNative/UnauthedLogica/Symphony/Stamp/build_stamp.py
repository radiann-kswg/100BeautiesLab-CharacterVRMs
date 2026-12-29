"""Blender 5.3: build the two Symphony tools and engrave separate test pieces."""
from pathlib import Path
import bpy
import bmesh
import json
import sys

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(root / '72TSAutomatons/Stamp'))
from stamp import apply, material, engrave, check, triangles, die, DS

art = DS/'components/Nameplate/Symphony'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
if hasattr(bpy.context.preferences.filepaths, "file_preview_type"):
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "MILLIMETERS"
ink = material("Stamp",(.015,.019,.025))
white = material("Shell",(.86,.85,.82),.05)


def make_tool(key):
    # The counters of p and o are the only enclosed negative spaces.
    vv, tris = triangles(art/(key+'-stamp.svg'),[int(i in (6,8)) for i in range(20)])
    bpy.ops.object.select_all(action="DESELECT")
    obj = die(vv,tris,24,key,20,2)
    obj.data.materials.append(ink)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=str(here/(key+'-tool.glb')),use_selection=True,
                              export_format='GLB',export_normals=False,export_texcoords=False)
    data = [[[round(v,7) for v in vv[i]] for i in f] for f in tris]
    print(key,len(data),"triangles")
    (here/(key+'-triangles.json')).write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf8')
    return obj


def serial(plate,x):
    bpy.ops.object.text_add()
    text = bpy.context.object
    text.data.font = bpy.data.fonts.load(str(DS/'fonts/PenchantManufacture-zero-numeral.otf'))
    text.data.body = 'AM-LG 72TS4030'
    text.data.resolution_u = 5
    text.data.extrude = .00032
    bpy.ops.object.convert(target='MESH')
    text = bpy.context.object
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
    text.location = (x,-.0132,0)
    k = .032/text.dimensions.x
    text.scale = (k,k,1)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bm = bmesh.new()
    bm.from_mesh(text.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(text.data)
    bm.free()
    engrave(plate,text,ink)
    bpy.data.objects.remove(text,do_unlink=True)


for key,x in [('Symphony-XVI',-.022),('Symphony-X',.022)]:
    tool = make_tool(key)
    armed = key=='Symphony-XVI'
    bpy.ops.mesh.primitive_cube_add(location=(x,0,-.0018))
    plate = bpy.context.object
    plate.name = '72TS4030 | Symphony.XVI' if armed else 'Symphony.X | standalone'
    plate.dimensions = (.040,.040,.0036)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    plate.data.materials.append(white)
    mod = plate.modifiers.new('Edge','BEVEL')
    mod.width,mod.segments = .0017,12
    apply(plate,mod)
    tool.location = (x,.003 if armed else 0,0)
    engrave(plate,tool,ink)
    check(plate,2)
    if armed:
        serial(plate,x)
        check(plate,2)
    for v,expected in [(-.011,1),(.0091,1),(.0061,0),(0,1)]:
        hit,pos,_,idx = plate.ray_cast((0,tool.location.y+v,.01),(0,0,-1))
        assert hit and abs(pos.z-.0018+expected*.00032)<1e-6, (key,v,pos)
        assert plate.data.polygons[idx].material_index == expected

bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.00365))
bpy.context.object.data.materials.append(material('Ground',(.07,.08,.098)))
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (.37,.37,.37)
for x,y,z,power,size in [(-.043,.045,.068,.108,.052),(.032,-.021,.053,.035,.042)]:
    bpy.ops.object.light_add(type="AREA",location=(x,y,z))
    lamp = bpy.context.object
    lamp.rotation_euler = (-lamp.location).to_track_quat("-Z","Y").to_euler()
    lamp.data.energy, lamp.data.shape, lamp.data.size = power,"DISK",size
bpy.ops.object.camera_add(location=(0,-.038,.154))
camera = scene.camera = bpy.context.object
camera.rotation_euler = (-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type, camera.data.ortho_scale, camera.data.clip_start = "ORTHO",.095,.001
scene.render.resolution_x,scene.render.resolution_y = 1520,810
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.filepath = str(here/"Symphony-proof.png")
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=str(here/"Symphony-proof.blend"))
if "--render" in sys.argv:
    if "--optix" in sys.argv:
        devices = bpy.context.preferences.addons["cycles"].preferences
        devices.compute_device_type = "OPTIX"
        devices.refresh_devices()
        for device in devices.devices:
            device.use = device.type == "OPTIX"
            if device.use:
                print("Rendering on",device.name)
        assert any(d.use for d in devices.devices)
        scene.cycles.device = "GPU"
    bpy.ops.render.render(write_still=True)

