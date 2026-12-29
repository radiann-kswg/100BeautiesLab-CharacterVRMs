"""Blender 5.3, background. Build the 72TS engraving die, normalized triangles and a test piece."""
import bpy
import bmesh
from mathutils import Vector, geometry
from pathlib import Path
import json
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
DS = HERE.parents[1] / "DesignSystem"
ART = DS / "components/Nameplate/ShohBai/ShohBai-stamp.svg"
HEIGHT = 24.0  # mm, proof only


def flatten(d, tol=0.42):
    """Adaptive cubic subdivision in SVG units. Keep compound-path holes separate."""
    def cubic(a, b, c, e):
        v = e - a
        if max(abs(v.cross(t-a)) for t in (b,c)) <= tol*v.length:
            ring.append(e)
            return
        p, q, r = (a+b)/2, (b+c)/2, (c+e)/2
        l, m = (p+q)/2, (q+r)/2
        mid = (l+m)/2
        cubic(a,p,l,mid)
        cubic(mid,m,r,e)

    for sub in d.split("Z"):
        if not sub.strip():
            continue
        ring = []
        for code, values in re.findall(r"([MLC])([^MLC]*)",sub):
            v = list(map(float,values.split()))
            pts = [Vector((x,-y)) for x,y in zip(v[::2],v[1::2])]
            if code == "C":
                cubic(ring[-1],*pts)
            else:
                ring.append(pts[0])
        yield ring[:-1] if ring[-1] == ring[0] else ring


def inside(p, ring):
    return sum((a.y>p.y) != (b.y>p.y) and
               p.x < (b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x
               for a,b in zip(ring,ring[1:]+ring[:1]))%2


def triangles(art=ART, hole_counts=(1,3,1,1,1)):
    """Constrain the triangulation with every boundary. Discard the uninked regions."""
    parts = [list(flatten(path.attrib["d"])) for path in ET.parse(art).findall("{*}path")]
    assert [len(p)-1 for p in parts] == list(hole_counts)
    verts, faces = [], []
    for part in parts:
        points, edges = [], []
        for ring in part:
            i = len(points)
            edges.extend((i+j, i+(j+1)%len(ring)) for j in range(len(ring)))
            points.extend(ring)
        vv, _, tris, *_ = geometry.delaunay_2d_cdt(points, edges, [], 0, 1e-5)
        assert len(vv)==len(points)
        offset = len(verts)
        verts.extend(vv)
        for i,j,k in tris:
            center = (vv[i]+vv[j]+vv[k])/3
            if sum(inside(center,r) for r in part)%2:
                assert (vv[j]-vv[i]).cross(vv[k]-vv[i])>0
                faces.append((offset+i,offset+j,offset+k))
    lo = Vector(tuple(min(v[d] for v in verts) for d in range(2)))
    hi = Vector(tuple(max(v[d] for v in verts) for d in range(2)))
    return [(v-(lo+hi)*.5)/(hi.y-lo.y) for v in verts], faces


def check(obj, expected_chi):
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
        assert all(f.calc_area()>0 for f in bm.faces)
        assert bm.calc_volume(signed=True)>0
        chi = len(bm.verts)-len(bm.edges)+len(bm.faces)
        assert chi == expected_chi, (obj.name, chi)
        print(obj.name, "Euler",chi,"triangles",len(bm.calc_loop_triangles()))
    finally:
        bm.free()


def die(vv, tris, height, label="ShohBai", solids=5, holes=7):
    # In meters. Top along +Y and outward normal along +Z.
    n = len(vv)
    verts = [(p.x*height*.001,p.y*height*.001,z) for z in (-.00032,.00088) for p in vv]
    faces = [(k,j,i) for i,j,k in tris] + [(i+n,j+n,k+n) for i,j,k in tris]
    edges = {(a,b) for f in tris for a,b in zip(f,f[1:]+f[:1])}
    faces.extend((a,b,b+n,a+n) for a,b in sorted(edges) if (b,a) not in edges)
    mesh = bpy.data.meshes.new(f"{label} | {solids} solids • {holes} through holes")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert not mesh.validate()
    tool = bpy.data.objects.new(f"{label} • {height:g} mm",mesh)
    bpy.context.collection.objects.link(tool)
    check(tool, 2*(solids-holes))
    return tool


def material(name, rgb, metal=0):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    m.diffuse_color = (*rgb,1)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb,1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = .43
    if name == "Stamp":
        bsdf.inputs["Specular IOR Level"].default_value = .1
    return m


def apply(obj, mod):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def engrave(plate, shape, ink):
    if not shape.data.materials:
        shape.data.materials.append(ink)
    mod = plate.modifiers.new("Engrave", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", shape
    mod.material_mode = "TRANSFER"
    before = len(plate.data.polygons)
    apply(plate, mod)
    assert len(plate.data.polygons) > before
    shape.hide_render = True
    shape.hide_set(True)


def proof(scene, cutter, ink):
    bpy.ops.mesh.primitive_cube_add(location=(0,0,-.002))
    plate = bpy.context.object
    plate.name = "72TS4030 • trial engraving"
    plate.dimensions = (.082,.036,.004)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    plate.data.materials.append(material("TS White",(.86,.85,.82),.05))
    bevel = plate.modifiers.new("Rounded enclosure", "BEVEL")
    bevel.width, bevel.segments = .0018, 8
    apply(plate, bevel)
    cutter.location.x = -.023
    engrave(plate,cutter,ink)
    bpy.ops.object.text_add()
    numbers = bpy.context.object
    numbers.data.font = bpy.data.fonts.load(str(DS/"fonts/PenchantManufacture-zero-numeral.otf"))
    numbers.data.body = "4030"
    numbers.data.resolution_u = 6
    numbers.data.extrude = .00032
    bpy.ops.object.convert(target="MESH")
    numbers = bpy.context.object
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY",center="BOUNDS")
    numbers.location = (.012,0,0)
    k = min(.043/numbers.dimensions.x,.013/numbers.dimensions.y)
    numbers.scale = (k,k,1)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bm = bmesh.new()
    bm.from_mesh(numbers.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(numbers.data)
    bm.free()
    engrave(plate,numbers,ink)
    bpy.data.objects.remove(numbers,do_unlink=True)
    assert sum(f.material_index==1 for f in plate.data.polygons)>100
    check(plate,2)
    # Check the actual recessed depth and the original height of each uncut hole.
    for x,y,depth in [(0,0,.00032),(0,.42,.00032),(0,.2,0),(0,-.2,0),
                      (.173,.1,0),(.173,-.1,0),(-.173,.1,0),(-.173,-.1,0)]:
        hit,pos,_,idx = plate.ray_cast((-.023+.024*x,.024*y,.01),(0,0,-1))
        assert hit and abs(pos.z-.002+depth)<1e-6 and plate.data.polygons[idx].material_index==int(depth>0)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.00405))
    bpy.context.object.data.materials.append(material("Graphite",(.067,.077,.091)))
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (.37,.37,.37)
    for x,y,z,power,size in [(-.043,.045,.068,.108,.052),(.032,-.021,.053,.035,.042)]:
        bpy.ops.object.light_add(type="AREA",location=(x,y,z))
        lamp = bpy.context.object
        lamp.rotation_euler = (-lamp.location).to_track_quat("-Z","Y").to_euler()
        lamp.data.energy, lamp.data.shape, lamp.data.size = power,"DISK",size
    bpy.ops.object.camera_add(location=(.004,-.045,.145))
    camera = scene.camera = bpy.context.object
    camera.rotation_euler = (-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type, camera.data.ortho_scale, camera.data.clip_start = "ORTHO",.101,.001
    scene.render.resolution_x,scene.render.resolution_y = 1250,660
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.filepath = str(HERE/"72TS4030-proof.png")
    bpy.ops.object.select_all(action="DESELECT")
    plate.select_set(True)
    bpy.context.view_layer.objects.active = plate


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    if hasattr(bpy.context.preferences.filepaths, "file_preview_type"):
        bpy.context.preferences.filepaths.file_preview_type = "NONE"
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    vv, faces = triangles()
    obj = die(vv,faces,HEIGHT)
    ink = material("Stamp",(.027,.032,.039))
    obj.data.materials.append(ink)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # Flat cap and wall normals split otherwise coincident vertices in glTF.
    # The die needs a welded boundary for boolean operations on re-import.
    bpy.ops.export_scene.gltf(filepath=str(HERE/"ShohBai-tool.glb"), use_selection=True,
                              export_format="GLB", export_normals=False, export_texcoords=False)
    data = [[[round(v,7) for v in vv[i]] for i in f] for f in faces]
    (HERE/"ShohBai-triangles.json").write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")
    print("Stamp triangles",len(faces))
    proof(scene,obj,ink)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"72TS4030-proof.blend"))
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

