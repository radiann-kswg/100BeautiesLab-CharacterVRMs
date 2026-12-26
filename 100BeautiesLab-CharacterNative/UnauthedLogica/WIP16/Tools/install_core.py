"""Blender -b -P install_core.py -- <folder containing the normal VRMs> 181 05 ...
Only replace the WIP14 Core_* group in a copy of the ArmedKit file."""
import sys
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
wip = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(wip.parent / 'WIP13'))
from capture import Capture

def seat_tracks(scene, gear, n):
    # A single fixed assembly offset in the saved rest mesh. The motion, outer
    # shape of each part, and relative pose of the tread components stay intact.
    family = {"00":"crawler", "05":"crawler", "07":"sledge", "20":"track", "181":"track"}.get(n)
    if not family:
        return None
    group = [scene.objects[k] for k in gear if f" {family} " in k]
    cleats = [o for o in group if o.name.endswith("grousers and bolts")]
    assert len(cleats) == (4 if n == '00' else 2)
    graph = bpy.context.evaluated_depsgraph_get()
    def bottom(obj):
        ev = obj.evaluated_get(graph)
        return min((ev.matrix_world @ v.co).z for v in ev.data.vertices)
    lift = -min(map(bottom,cleats))
    assert 0 < lift < .0004, (n,lift)
    for o in group:
        assert o.data.users == 1 and not o.data.shape_keys
        assert "Foot" in o.vertex_groups[0].name or "LowerLeg" in o.vertex_groups[0].name or "ForeLower" in o.vertex_groups[0].name
        translation = o.matrix_world.to_3x3().inverted() @ Vector((0,0,lift))
        o.data.transform(Matrix.Translation(translation))
        o.data.update()
    bpy.context.view_layer.update()
    assert abs(min(map(bottom,cleats))) < .000002
    return dict(assembly=family, lift_mm=1000*lift, parts=[o.name for o in group])

def install(source, n, output=None):
    t = "7274IS" + n
    name = t + "-Armored"
    kit = wip.parent / "WIP09-Blender-Shared" / "ArmedKit" / t / (name + "-kit.blend")
    old = wip.parent / "WIP14" / "series14" / "Armored" / name / "audit.json"
    out = (output or wip / "series16" / "Armored") / name
    out.mkdir(exist_ok=True, parents=True)
    dest = out / (name + "-jointed.blend")
    assert not dest.exists(), dest
    center = json.loads(old.read_text(encoding="utf8"))["center_mm"]
    take = Capture(source / t)
    offset = (np.array(center) - [0, 0, 174.7]) * .001
    bpy.ops.wm.open_mainfile(filepath=str(kit), use_scripts=False, load_ui=False)
    s = bpy.context.scene
    s.frame_set(1)
    rig, = [o for o in s.objects if o.type == "ARMATURE"]
    assert rig.name == name and "CoreTray" in rig.data.bones
    old_parts = [o for o in s.objects if o.type == "MESH" and o.name.startswith("Core_")]
    assert old_parts and all(o.vertex_groups[0].name == "CoreTray" for o in old_parts)
    for obj in old_parts:
        bpy.data.objects.remove(obj, do_unlink=True)
    gear = sorted(o.name for o in s.objects if "ArmedKit" in o)
    assert gear
    floor_fix = seat_tracks(s, gear, n)
    palette = {}
    bindings = {}
    max_radius = 0.
    for k, (points, tris, color, _) in take.at(1).items():
        assert "shoulder badge" not in k and "badge no" not in k, k
        if color not in palette:
            def dist(mat):
                return sum((a-b)**2 for a,b in zip(color, mat.diffuse_color))
            mat = min(bpy.data.materials, key=dist)
            if dist(mat) > 1e-10:
                mat = bpy.data.materials.new("Internal " + k)
                mat.diffuse_color = color
            palette[color] = mat
        xyz = np.array(points) + offset
        max_radius = max(max_radius, np.linalg.norm(xyz * 1000 - center, axis=1).max())
        mesh = bpy.data.meshes.new("Core_" + k)
        mesh.from_pydata(xyz.tolist(), [], tris)
        mesh.update()
        mesh.materials.append(palette[color])
        obj = bpy.data.objects.new("Core_" + k, mesh)
        s.collection.objects.link(obj)
        bindings[obj.name] = k
        obj.parent = rig
        obj.modifiers.new("Rigid", "ARMATURE").object = rig
        obj.vertex_groups.new(name="CoreTray").add(list(range(len(points))), 1., "REPLACE")
    assert max_radius <= 175.001 and len(bindings) == len(take.V), max_radius
    s["Scope"] = "WIP16 | ArmedKit + folded normal VRM F1 at 1:1 on CoreTray"
    s["Source VRM SHA256"] = take.source
    rig.data.vrm_addon_extension.vrm1.meta.version = "WIP16"
    s.frame_set(88)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True) == {"FINISHED"}
    audit = dict(unit=n, center_mm=center, radius_mm=round(float(max_radius), 5),
                 kit_sha256=hashlib.sha256(kit.read_bytes()).hexdigest(),
                 core_vrm_sha256=take.source, gear=gear, core=bindings)
    if floor_fix:
        audit["floor_fix"] = floor_fix
    (out / "core.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("CORE", t, len(bindings), "gear", len(gear), max_radius, flush=True)

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    output = None
    if args[0] == "--output":
        output = Path(args[1]).resolve()
        args = args[2:]
    if not hasattr(bpy.types.Armature, "vrm_addon_extension"):
        assert bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.vrm") == {"FINISHED"}
    for number in args[1:]:
        root = wip / "series16" if number == "181" else Path(args[0]).resolve()
        install(root, number, output)
