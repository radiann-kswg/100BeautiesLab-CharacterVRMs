"""Sculpt Shichigo's Corefolder on the #4 expression starter in background Blender."""
import argparse
import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
for folder in (NATIVE / "Corefolder-Training", NATIVE / "Corefolder-6/Modeling",
               NATIVE / "Corefolder-49/Modeling"):
    sys.path.insert(0, str(folder))

from atlas_tail_sculpt import atlas_material, fit_outline
from corefolder_springs import add_collider_group, add_spring_chain, save_character
from face_articulation import finish_face
from model_6 import cheek_surface, fit_outfit_skin, map_drawn_eyes, mesh_uv
from model_6 import restore_reference_body, rings_mesh, strand, swept_scalp, texture
from model_49 import Sculpt
from modeling_draft import bind, mesh_object
from native_tail_profiles import fork_tip, load_tail, make_plume
from refine_models import linear, toon
from swept_hair import PROFILES, VALLEYS
from torso_profile import add_cranial_base

NUMBER = 75
GOLD = "#FFEE62"
FRINGE = [
    (-pi, .719, 0), (-2.61, .714, 0), (-2.08, .723, 0), (-1.72, .736, 0),
    (-1.54, .754, .012), (-1.38, .727, -.015), (-1.25, .755, .004),
    (-1.06, .806, .005), (-.94, .822, 0), (-.82, .783, -.010),
    (-.71, .789, -.010), (-.56, .835, -.010), (-.43, .869, 0),
    (-.28, .912, .012), (-.19, .921, .012), (-.14, .882, .010),
    (-.085, .831, .009), (-.018, .788, .006), (.020, .798, .007),
    (.100, .845, .012), (.190, .897, .014), (.240, .918, .016),
    (.315, .891, .015), (.472, .860, .006), (.590, .832, -.002),
    (.708, .794, -.013), (.798, .783, -.016), (.904, .797, .005),
    (1.00, .829, .007), (1.14, .803, .009), (1.28, .743, .012),
    (1.40, .723, .012), (1.64, .752, .012), (1.93, .751, .014),
    (2.26, .733, .009), (2.72, .716, .005), (pi, .719, 0),
]
VALLEY_LINES = [(-.85, -.43, .64), (-.16, .025, .56), (.23, .05, .62),
                (.82, .54, .70), (-1.35, -.98, .70), (1.40, 1.02, .73)]

# The true basis plume supplies the round sections. The atlas supplies their
# projected points. Layers nearer the back viewer cover roots behind them.
# (root altitude, broad-section depth, tip depth, transverse radius)
TAIL_SECTIONS = (
    (.39, .37, .275, .166), (.39, .37, .275, .166),
    (.332, .29, .205, .188), (.332, .29, .205, .188),
    (.285, .56, .522, .186),
    (.25, .405, .264, .194), (.25, .405, .264, .194),
)


def textured(name, path, outline=0, alpha=False, grade=.86):
    mat = texture("75 " + name, path, outline, alpha)
    ext = mat.vrm_addon_extension.mtoon1
    ext.pbr_metallic_roughness.base_color_factor = (grade, grade, grade, 1)
    style = ext.extensions.vrmc_materials_mtoon
    style.shade_color_factor = tuple(grade * c for c in style.shade_color_factor)
    return mat


def prepare_base(arm, col, face, maps):
    body = restore_reference_body(arm, col)
    body.data.materials.clear()
    body.data.materials.append(textured("white bib and yellow fur", maps / "75-body.png", .0008))
    for layer in list(body.data.uv_layers):
        body.data.uv_layers.remove(layer)

    def body_coordinates(index):
        x, y, z = body.data.vertices[index].co
        return .5 + atan2(x, -(y + .07)) / tau, z / .713

    mesh_uv(body, body_coordinates, "Mui cylindrical fur")
    body.data.uv_layers.active.name = "Shichigo yellow fur and white bib"
    face.data.materials.clear()
    face.data.materials.append(textured("expression atlas", maps / "75-face.png", alpha=True, grade=1))
    map_drawn_eyes(face, textured("left and right gold irises", maps / "75-eyes.png", alpha=True, grade=1))
    # #57 uses the #93 oral surface profile and #4 eye and head geometry.
    finish_face(57, face, arm)
    nape = add_cranial_base(arm, face, 57, col)
    nape.data.materials[0].name = "Corefolder Cranial Base #75"
    # Use the same sampled cheek-to-bib boundary as Yochika. The stroke tracks
    # the head and stays outside the oral morph envelope.
    guide = Sculpt.__new__(Sculpt)
    guide.arm = arm
    guide.collection = col
    guide.items = []
    jaw_ink = toon("75 fine warm chin line", "#947448", 0)
    guide.chin_edge(face, body, jaw_ink, .143, expressions=("a", "Joy"), edge_lift=.005)
    guide.items[0]["corefolder_layer"] = "Base"
    return body


def make_hair_and_ears(arm, col, face, maps):
    fur = toon("75 golden hair", GOLD, .00085)
    ext = fur.vrm_addon_extension.mtoon1
    ext.pbr_metallic_roughness.base_color_factor = (
        *(v * .87 for v in ext.pbr_metallic_roughness.base_color_factor[:3]), 1)
    PROFILES[NUMBER] = FRINGE
    VALLEYS[NUMBER] = VALLEY_LINES
    cap = swept_scalp(NUMBER, arm, col, fur)
    cap.name = "Hair crown with pointed forehead lock"

    ear_mat = textured("ivory inner ears and pale ear tufts", maps / "75-ears.png", .00085)
    sections = [
        (.887, .151, -.015, .044, .040), (.932, .163, -.027, .081, .073),
        (.980, .179, -.030, .102, .088), (1.037, .188, -.019, .088, .076),
        (1.096, .199, -.003, .062, .058), (1.149, .208, .009, .037, .043),
        (1.193, .218, .022, .018, .023), (1.22, .224, .031, .0026, .0038),
    ]
    sides = 24
    for sign, side in ((-1, "R"), (1, "L")):
        rings = []
        for z, cx, cy, rx, ry in sections:
            height = (z - sections[0][0]) / (sections[-1][0] - sections[0][0])
            ring = []
            for j in range(sides):
                angle = j * tau / sides
                recess = ry * .44 * np.exp(-((angle - .83) / .50) ** 2) * sin(pi * height) ** .7
                ring.append((sign * (cx + rx * sin(angle)), cy - ry * cos(angle) + recess, z))
            rings.append(ring)
        ear = rings_mesh("Fox ear " + side, rings, ear_mat, col)
        def uv(index):
            row, col_index = divmod(index, sides)
            return col_index / sides, (sections[row][0] - .887) / .333
        mesh_uv(ear, uv)
        layer = ear.data.uv_layers.active.data
        for poly in ear.data.polygons:
            loops = [layer[i] for i in poly.loop_indices]
            values = [loop.uv.x for loop in loops]
            if max(values) - min(values) > .5:
                for loop in loops:
                    if loop.uv.x < .5:
                        loop.uv.x += 1
        bind(ear, arm, "head_Ear" + side + "_001")
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    face_tree = BVHTree.FromObject(face, graph)
    hair_tree = BVHTree.FromObject(cap, graph)
    white = toon("75 cheek tuft ivory", "#FFFEF7", 0)
    cheek = [
        (.138, -.309, .790), (.187, -.279, .793), (.224, -.230, .798),
        (.256, -.194, .808), (.243, -.204, .780), (.219, -.222, .759),
        (.258, -.203, .766), (.240, -.210, .728), (.207, -.256, .698),
        (.184, -.276, .684), (.170, -.290, .713), (.144, -.306, .738),
    ]
    def seat_cheek(x, z, depth):
        origin, direction = Vector((x, -1, z)), Vector((0, 1, 0))
        face_hit = face_tree.ray_cast(origin, direction, 2)[0]
        hair_hit = hair_tree.ray_cast(origin, direction, 2)[0]
        if face_hit is not None and abs(x) < .157:
            return max(depth, face_hit.y + .009)
        surfaces = [hit.y for hit in (face_hit, hair_hit) if hit is not None]
        return min(depth, min(surfaces) - .002) if surfaces else depth

    for sign, side in ((-1, "R"), (1, "L")):
        outline = [(sign * x, y, z) for x, y, z in cheek]
        tuft = cheek_surface("Cheek fur " + side, outline, white, col, .008, front_limit=seat_cheek)
        bind(tuft, arm, "head")

    pony = [
        (.169, .055, .966, .027, .028), (.224, .076, .964, .056, .061),
        (.276, .085, .974, .078, .080), (.320, .077, .951, .090, .083),
        (.346, .051, .906, .086, .077), (.367, .014, .851, .074, .069),
        (.385, -.049, .790, .054, .050), (.396, -.126, .733, .039, .036),
        (.390, -.199, .682, .024, .021), (.358, -.260, .625, .0018, .0020),
    ]
    terminal = [
        (.322, .074, .923, .029, .033), (.376, .080, .906, .033, .032),
        (.408, .049, .887, .023, .020), (.427, .020, .891, .0018, .0020),
    ]
    ponytail = strand("Hair ponytail", pony, fur, col, radial_count=14, samples_per_span=3)
    fork = strand("Hair ponytail outer flick", terminal, fur, col, radial_count=10, samples_per_span=3)
    head = add_collider_group(arm, "Skull and cheeks", "head",
                              [((0, -.065, .87), .174),
                               ((-.080, -.228, .817), .128), ((.080, -.228, .817), .128)])
    add_spring_chain(arm, [ponytail, fork], "Hair_Ponytail",
                     [pony[i][:3] for i in (0, 2, 4, 6, 9)],
                     parent="head", kind="hair", radius=.013, colliders=[head], drag_force=.55)


def make_band(arm, col, body, maps):
    bpy.context.view_layer.update()
    torso = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())

    def on_shoulder(u, v, clearance=.006):
        angle = .60 + .83 * u
        z = .503 + .119 * v + (.126 - .047 * v) * (u - .5)
        origin = Vector((0, -.065, z))
        point, normal, _, _ = torso.ray_cast(origin, Vector((sin(angle), -cos(angle), 0)), 1)
        if point is None:
            raise ValueError("Armband corner missed the canonical left shoulder")
        return point + normal * clearance

    columns, rows = 19, 7
    points = [on_shoulder(j / (columns - 1), i / (rows - 1))
              for i in range(rows) for j in range(columns)]
    corners = [i * columns + j for i in range(rows - 1) for j in range(columns - 1)]
    faces = [(a, a + 1, a + columns + 1, a + columns) for a in corners]
    cloth = textured("white left armband / blue figure 75", maps / "75-band.png", grade=1)
    backing = mesh_object("75 left shoulder armband", points, faces, [cloth], col)
    mesh_uv(backing, lambda i: (i % columns / (columns - 1), i // columns / (rows - 1)))
    ink = toon("75 fabric edge and fastener", "#826527", 0)
    edging = [
        tuple((u, v) for u in np.linspace(0, 1, 8)) for v in (0, 1)
    ] + [
        tuple((u, v) for v in np.linspace(0, 1, 5)) for u in (0, 1)
    ]
    fittings = [backing]
    for i, guide in enumerate(edging):
        path = [(*on_shoulder(u, v, .0068), .0015, .0013) for u, v in guide]
        fittings.append(strand(f"75 armband fabric edge {i + 1}", path, ink, col, radial_count=6))
    loop = [(.67, .92), (.66, 1.02), (.62, 1.11), (.58, 1.13),
            (.54, 1.10), (.53, 1.03), (.55, .94), (.57, .90)]
    guide = [(*on_shoulder(u, v, .0105), .0025, .0022) for u, v in loop]
    fittings.append(strand("75 armband U fastener", guide, ink, col, radial_count=8))
    for obj in fittings:
        bind(obj, arm, "chest")
    fit_outfit_skin(body, fittings)


def make_tails(arm, col, atlas_folder):
    atlas = json.loads((atlas_folder / "Tails-75.json").read_text(encoding="utf8"))
    width, height = atlas["size"]
    x_scale, z_scale = 1.151 / (width - 12), .921 / (height - 12)
    plumes = atlas["plumes"]
    if len(plumes) != 7 or atlas["officialTailsUnit"]["Count"] != len(plumes):
        raise ValueError("Shichigo needs two upper and five lower independent plumes")
    atlas_mat = atlas_material(NUMBER, atlas_folder)
    style = atlas_mat.vrm_addon_extension.mtoon1.extensions.vrmc_materials_mtoon
    style.outline_width_mode = "worldCoordinates"
    style.outline_width_factor = .00065
    style.outline_color_factor = linear("#7D6826")
    source = load_tail()
    rump = add_collider_group(arm, "Rump", "hips", [((0, -.015, .34), .225)])

    def landmark(point, depth):
        return np.array([(point[0] - width / 2) * x_scale, depth,
                         .011 + (height - 7 - point[1]) * z_scale])

    for i, (record, section) in enumerate(zip(plumes, TAIL_SECTIONS, strict=True)):
        root_z, bulb_y, tip_y, radius = section
        bulb = landmark(record["center"], bulb_y)
        root = np.array([bulb[0] * .34, .220, root_z])
        tips = [landmark(point, tip_y - .019 * j)
                for j, point in enumerate(record["visibleDistalLandmarks"])]
        target = np.mean(tips, axis=0)
        points, faces, guide = make_plume(source, root, bulb, target, radius, radius * .66, .066)
        if len(tips) == 2:
            points, faces, distances = fork_tip(source, points, faces, *tips)
        else:
            distances = np.empty(len(points))
            for indices, position, *_ in source[0]:
                distances[indices] = position
        rear_outline = np.array([landmark(p, 0)[[0, 2]] for p in record["outline"]])
        offsets = fit_outline(points, faces, distances, bulb[[0, 2]], rear_outline)
        points[:, [0, 2]] += offsets
        for point, band in zip(guide, (0, 4, 7, 10, 14)):
            distances_to_band = abs(distances - source[0][band][1])
            correction = offsets[distances_to_band <= distances_to_band.min() + 1.e-7].mean(axis=0)
            point.x += correction[0]
            point.z += correction[1]
        group = "Upper" if i < 2 else "Lower"
        name = f"Tail_{group}_{i + 1:02}"
        obj = mesh_object(name, points.tolist(), faces, [atlas_mat], col)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if any(not edge.is_manifold for edge in bm.edges):
            raise ValueError(f"{name} does not have a closed surface")
        bm.to_mesh(obj.data)
        bm.free()
        x0, y0, x1, y1 = record["crop"]
        tx, ty = record["tile"]
        px = points[:, 0] / x_scale + width / 2
        py = height - 7 - (points[:, 2] - .011) / z_scale
        u = (tx + .5 + 251 * np.clip((px - x0) / (x1 - x0), 0, 1)) / 1024
        v = 1 - (ty + .5 + 251 * np.clip((py - y0) / (y1 - y0), 0, 1)) / 1024
        mesh_uv(obj, lambda index: (u[index], v[index]), "Individual rear plume")
        sculpting = obj.modifiers.new("Basis plume smoothing", "SUBSURF")
        sculpting.levels = 1
        with bpy.context.temp_override(object=obj, active_object=obj):
            bpy.ops.object.modifier_apply(modifier=sculpting.name)
        add_spring_chain(arm, obj, name, [tuple(point) for point in guide],
                         radius=.015, colliders=[rump])


def build(starter, maps, atlas_folder, output):
    bpy.ops.wm.open_mainfile(filepath=str(starter.resolve()), use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    arm = bpy.data.objects["Armature"]
    face = bpy.data.objects["Face"]
    col = bpy.data.objects["Body"].users_collection[0]
    body = prepare_base(arm, col, face, maps)
    make_hair_and_ears(arm, col, face, maps)
    make_band(arm, col, body, maps)
    make_tails(arm, col, atlas_folder)
    meshes = [face, *(obj for obj in col.objects if obj.type == "MESH" and obj != face)]
    bpy.context.scene.name = "Corefolder 75 - Shichigo"
    result = save_character(arm, meshes, output / "Corefolder-75.blend", output / "Corefolder-75.vrm",
                            title="Corefolder-75 Shichigo", character_number=NUMBER)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--starter", type=Path, required=True)
    parser.add_argument("--maps", type=Path, required=True)
    parser.add_argument("--tails", type=Path, default=HERE)
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    build(args.starter.resolve(), args.maps.resolve(), args.tails.resolve(), args.out.resolve())
