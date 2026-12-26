"""Build the #85 detail candidate from the packed December 2 master in offline Blender."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "Corefolder-Training"))
from atlas_tail_sculpt import SECTIONS, TIPS, fit_outline
from corefolder_springs import bind_to_chain, export_mesh_groups
from create_corefolder_base import split_donor_leg_weights
from native_tail_profiles import fork_tip, load_tail, make_plume


def cheek_uv(obj):
    """Restore the 18 x 12 tube's packed corner UVs after material reassignment."""
    mesh = obj.data
    if len(mesh.vertices) != 216:
        raise ValueError("Unexpected cheek topology")
    layer = mesh.uv_layers.active.data
    fixed = 0
    for poly in mesh.polygons:
        if mesh.materials[poly.material_index].name != "85 Chestnut strands":
            continue
        # The wrapped cap in Sculpt.tube spans u=0..17/12 before packing.
        sides = [i % 12 for i in poly.vertices]
        wrap = max(sides) - min(sides) > 6
        for index in poly.loop_indices:
            row, side = divmod(mesh.loops[index].vertex_index, 12)
            if wrap and side < 6:
                side += 12
            target = np.array([4 + 504 * side / 17, 686 + 334 * row / 17]) / 1024
            uv = layer[index].uv
            if np.allclose(uv, target, atol=1e-6, rtol=0):
                continue
            if not np.allclose(uv, (side / 12, row / 17), atol=1e-6, rtol=0):
                raise ValueError("Unexpected UV edit on " + obj.name)
            layer[index].uv = target
            fixed += 1
    return fixed


def ears(obj):
    """Keep both joined rims, while tapering the last four rings to each tip."""
    mesh = obj.data
    layer = mesh.uv_layers.active.data
    levels = {"85 Fur ear R": {}, "85 Fur ear L": {}}
    for poly in mesh.polygons:
        name = mesh.materials[poly.material_index].name
        if name not in levels:
            continue
        for index in poly.loop_indices:
            uv = layer[index].uv
            t = (uv.y * 1024 - 345) / 333
            levels[name].setdefault(round(t * 10), set()).add(mesh.loops[index].vertex_index)
            if name != "85 Fur ear R":
                continue
            # Spend more of the cone's height on the orange tuft. Both
            # endpoints stay on their original rows of the packed ear cell.
            v = np.interp(t, [0, .15, .30, .60, .78, 1], [0, .26, .445, .60, .76, 1])
            uv.y = (345 + 333 * v) / 1024
    for name, rings in levels.items():
        tip, = rings[10]
        apex = mesh.vertices[tip].co
        right = name == "85 Fur ear R"
        if right:
            apex.z += .021
            apex.y -= .012
        for i in range(1, 10):
            ids = sorted(rings[i])
            if len(ids) != len(rings[5]):
                raise ValueError("Unequal ear rings")
            for j, vertex in enumerate(ids):
                p = mesh.vertices[vertex].co
                if i <= 5 and right:
                    p.x -= .011 * np.sin(np.pi * i / 10)
                    p.y -= .0012 * i
                    p.z += .0021 * i
                elif i > 5:
                    # Avoid the fold caused by the previous outward offset
                    # increasing faster than the radius near the apex.
                    base = mesh.vertices[sorted(rings[5])[j]].co
                    mesh.vertices[vertex].co = base.lerp(apex, (i - 5) / 5)
    mesh.update()


def fair_tuft(obj, passes):
    """Smooth along the length of the lock, preserving both end rings and skin."""
    mesh = obj.data
    rings = np.array([v.co[:] for v in mesh.vertices]).reshape(18, 12, 3)
    for _ in range(passes):
        rings[1:-1] = .25 * (rings[:-2] + 2 * rings[1:-1] + rings[2:])
    for v, co in zip(mesh.vertices, rings.reshape(-1, 3)):
        v.co = co
    mesh.update()


def plume_surface(xyz, faces):
    """Use the original one-level subdivision, including its UV interpolation."""
    mesh = bpy.data.meshes.new("Lower centre plume")
    mesh.from_pydata(xyz.tolist(), [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if any(not edge.is_manifold for edge in bm.edges) or bm.calc_volume(signed=True) <= 0:
        raise ValueError("Open or inverted plume")
    bm.to_mesh(mesh)
    bm.free()
    layer = mesh.uv_layers.new(name="Local plume atlas")
    for poly in mesh.polygons:
        poly.use_smooth = True
    for loop in mesh.loops:
        layer.data[loop.index].uv = xyz[loop.vertex_index, [0, 2]]
    temp = bpy.data.objects.new("Plume subdivision", mesh)
    bpy.context.scene.collection.objects.link(temp)
    try:
        mod = temp.modifiers.new("Basis tail smoothing", "SUBSURF")
        mod.levels = 1
        with bpy.context.temp_override(object=temp, active_object=temp):
            if bpy.ops.object.modifier_apply(modifier=mod.name) != {"FINISHED"}:
                raise RuntimeError("Plume subdivision failed")
    finally:
        bpy.data.objects.remove(temp, do_unlink=True)
    return mesh


def lower_centre_fork(arm, export):
    """#85 has five two-tuft lower plumes. Both tips share the existing spring."""
    obj, = (o for o in export if o.name == "Tail_Lower_08")
    old = obj.data
    atlas = json.loads((HERE.parent / "Tails-85.json").read_text(encoding="utf-8"))
    width, height = atlas["size"]
    plume = atlas["plumes"][7]
    scale = 1.22 / (width - 12)

    def landmark(pixel, y):
        return np.array([(pixel[0] - width / 2) * scale, y, .014 + (height - 6 - pixel[1]) * scale])

    # Recover the existing control cage before subdivision and preserve its rump.
    root_z, bulb_y, tip_y, radius = SECTIONS[85][7]
    bulb = landmark(plume["center"], bulb_y)
    source = load_tail()
    xyz, faces, _ = make_plume(source, [bulb[0] * .32, .225, root_z], bulb,
                               landmark(TIPS[85][7], tip_y), radius, radius * .91, .095)
    distances = np.empty(len(xyz))
    for indices, s, *_ in source[0]:
        distances[indices] = s
    contour = np.array([landmark(pixel, 0)[[0, 2]] for pixel in plume["outline"]])
    xyz[:, [0, 2]] += fit_outline(xyz, faces, distances, bulb[[0, 2]], contour)
    original = plume_surface(xyz, faces)

    def coordinates(mesh):
        return np.array([v.co[:] for v in mesh.vertices])

    def projection(mesh):
        return np.array([(*p.uv, 1.) for p in mesh.uv_layers.active.data])

    if not np.allclose(coordinates(original), coordinates(old), rtol=0, atol=1e-6):
        raise ValueError("Lower centre plume no longer matches the source cage")
    # Recover the affine atlas transform from subdivided loop coordinates, not
    # final vertex positions. UV and surface smoothing differ near the tips.
    projected, packed = projection(original), projection(old)[:, :2]
    transform = np.linalg.lstsq(projected, packed, rcond=None)[0]
    if np.max(abs(projected @ transform - packed)) > 1e-6:
        raise ValueError("Unexpected lower plume UV mapping")
    bpy.data.meshes.remove(original)

    # Two adjacent lower extremities of the recorded outline. Depth is inferred:
    # offset them along Y so both survive the nearly coincident rear projection.
    a = landmark(plume["outline"][8], tip_y - .009)
    b = landmark(plume["outline"][6], tip_y + .059)
    points, faces, distances = fork_tip(source, xyz, faces, a, b)
    start = source[0][8][1]
    t = np.clip((distances - start) / (1 - start), 0, 1)
    # The central plume already curls back. Reduce the standard outward bow
    # and raise the underside between the rim and tips to avoid folding.
    points += (4 * t * (1 - t))[:, None] * [0, -.034, .024]
    mesh = plume_surface(points, faces)
    uv = projection(mesh) @ transform
    if np.any(uv * 1024 < [898, 686]) or np.any(uv * 1024 > [1020, 846]):
        raise ValueError("UV outside the lower centre plume tile")
    for corner, pair in zip(mesh.uv_layers.active.data, uv, strict=True):
        corner.uv = pair
    mesh.materials.append(old.materials[0])
    mesh.update()
    triangles = [tri.vertices[:] for tri in mesh.loop_triangles]
    tree = BVHTree.FromPolygons(coordinates(mesh), triangles, all_triangles=True)
    if len(triangles) != 1880 or any(set(triangles[i]).isdisjoint(triangles[j])
                                     for i, j in tree.overlap(tree)):
        raise ValueError("Unexpected topology or self-intersection on the centre plume")
    obj.data = mesh
    if not old.users:
        bpy.data.meshes.remove(old)
    bones = [f"{obj.name}.{i:03d}" for i in range(1, 5)] + [obj.name + "_end"]
    bind_to_chain(arm, obj, bones)
    # The fork straddles the bend at .004. Share its rotation with .003
    # to avoid pinching the saddle during sideways flexion.
    groups = obj.vertex_groups
    distal = {groups[name].index for name in bones[-2:]}
    for vertex in mesh.vertices:
        shares = [(g.group, g.weight) for g in vertex.groups if g.group in distal]
        if shares:
            for i, weight in shares:
                groups[i].add([vertex.index], weight * .55, "REPLACE")
            groups[bones[2]].add([vertex.index], .45 * sum(w for _, w in shares), "ADD")
    return dict(name=obj.name, vertices=len(mesh.vertices), triangles=len(triangles),
                tipControls=[a.tolist(), b.tolist()])


def weights(arm):
    body = bpy.data.objects["Body"]
    split = split_donor_leg_weights(body, arm)
    if set(split) != {"UpperLeg", "Toes"}:
        raise ValueError("Expected the unsplit #4 donor groups")
    cord = bpy.data.objects["Necklace | fitted silver cord"]
    # Remove legs from the silver cord, keep the original neck contribution
    # and put the remainder back on the main torso control.
    groups = cord.vertex_groups
    changed = 0
    for vertex in cord.data.vertices:
        legs = [g for g in vertex.groups if groups[g.group].name in ("upper_leg.R", "toes.R")]
        if not legs:
            continue
        total = sum(g.weight for g in legs)
        indices = [g.group for g in legs]
        for i in indices:
            groups[i].remove([vertex.index])
        groups["hips"].add([vertex.index], total, "ADD")
        changed += 1
    # The midline may acquire two additional groups. Make the same four
    # influences authoritative in the editable scene and the exported VRM.
    for vertex in body.data.vertices:
        if len(vertex.groups) <= 4:
            continue
        ordered = sorted(((g.weight, g.group) for g in vertex.groups), reverse=True)
        total = sum(w for w, _ in ordered[:4])
        for _, i in ordered[4:]:
            body.vertex_groups[i].remove([vertex.index])
        for w, i in ordered[:4]:
            body.vertex_groups[i].add([vertex.index], w / total, "REPLACE")
    for obj in (cord, body):
        for v in obj.data.vertices:
            if len(v.groups) > 4 or abs(sum(g.weight for g in v.groups) - 1) > 1e-5:
                raise ValueError(f"Invalid skin on {obj.name} vertex {v.index}")
    return dict(split=split, cordVertices=changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.app.background:
        raise RuntimeError("Use a separate --background process")
    source = HERE.parent / "Corefolder-85.blend"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != "d6f429b8d7bcad95a93adf4e2bd572ecc77799029ba75b092fb0b755269b6558":
        raise ValueError("Inspect the revised master before using this study")
    path = args.out.resolve() / "Corefolder-85-Detail"
    path.parent.mkdir(parents=True, exist_ok=True)
    if any(path.with_suffix(ext).exists() for ext in (".blend", ".vrm")):
        raise FileExistsError("Use an empty output directory")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    objects = bpy.data.objects
    arm = objects["Armature"]
    export = [objects[name] for name in json.loads(bpy.context.scene["corefolder_export_meshes"])]
    result = dict(sourceBlend=digest, weights=weights(arm),
                  cheekCorners={s: cheek_uv(objects["Hair cheek " + s]) for s in ("L", "R")})
    ears(objects["Hair crown, ears and swept fringe"])
    fair_tuft(objects["Hair ponytail"], 4)
    fair_tuft(objects["Hair ponytail fork"], 5)
    result["lowerCentre"] = lower_centre_fork(arm, export)
    bpy.context.scene["detail_study_85"] = json.dumps(result)
    bpy.context.view_layer.update()
    with export_mesh_groups(arm, export):
        status = bpy.ops.export_scene.vrm(filepath=str(path.with_suffix(".vrm")),
                                          use_addon_preferences=False, export_only_selections=True,
                                          armature_object_name=arm.name, ignore_warning=True)
        if status != {"FINISHED"}:
            raise RuntimeError("VRM export failed")
    bpy.ops.wm.save_as_mainfile(filepath=str(path.with_suffix(".blend")), copy=True)
    print("DETAIL", result)


if __name__ == "__main__":
    main()
