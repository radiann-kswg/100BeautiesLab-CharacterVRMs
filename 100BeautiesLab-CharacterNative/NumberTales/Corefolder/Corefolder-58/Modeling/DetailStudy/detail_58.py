"""Refine the ear opening and hair of Isoya's December 2 Corefolder model.

blender --background --disable-autoexec --offline-mode --threads 2 \
    --python-exit-code 1 --python detail_58.py -- <new-output-folder>
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MODEL = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(MODEL.parents[1] / "Corefolder-Training"))
from corefolder_springs import save_character


# Millimetres in head rest pose, from the medial edge clockwise. Project both
# drawings through the same mirrored opening. The side fur recedes from the
# camera as it approaches the outer ear, exposing the lining in three-quarter view.
COAT = ((128, -109, 973), (155, -101, 1056), (212, -92, 1111),
        (284, -73, 1149), (313, -59, 1158), (321, -30, 1109),
        (318,   15, 1004), (284, -32, 908), (239, -144, 910), (176, -149, 938))
OPENING = ((209, -166, 1003), (244, -133, 1057), (275, -104, 1105),
           (295, -86, 1138), (310, -66, 1152), (316, -37, 1106),
           (312, 2, 1006), (280, -44, 921), (256, -121, 950), (227, -154, 974))
TUFT = ((217, -139, 1008), (235, -120, 1038), (252, -100, 1060),
        (269, -77, 1062), (281, -59, 1048), (288, -44, 1032),
        (301, -23, 1028), (289, -40, 992), (265, -80, 974), (233, -120, 985))


def loop(points):
    control = list(map(Vector, points))
    for i, b in enumerate(control):
        a, c, d = control[i - 1], control[(i + 1) % len(points)], control[(i + 2) % len(points)]
        for t in (0., .25, .5, .75):
            yield b + .5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*(b-c) + d-a)))


def refit(ear, sign):
    mesh = ear.data
    if len(mesh.vertices) != 122 or len(mesh.polygons) != 160:
        raise ValueError("Expected three rings of 40 vertices and two centre points")
    points = [p for curve in (COAT, OPENING, TUFT) for p in loop(curve)]
    points.extend(((255, -93, 1016), (225, 8, 994)))
    for v, (x, y, z) in zip(mesh.vertices, points, strict=True):
        # Leave the nape flick behind the ear. Pull the back of the shell
        # forward at low elevations without changing the projected opening.
        lower = min(1., max(0., (1090 - z) / 100))
        y -= 59 * lower * min(1., max(0., (y + 160) / 140))
        v.co = (x * sign / 1000, y / 1000, z / 1000)
    mesh.update()
    check_surface(ear)


def check_surface(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], triangles, all_triangles=True)
    cuts = [(a,b) for a,b in tree.overlap(tree) if a < b and set(triangles[a]).isdisjoint(triangles[b])]
    if cuts:
        raise ValueError(f"{obj.name} self-intersection: {cuts[:12]}")


# Inner and outer edges of a lock (millimetres) in the front view. A separate
# thickness controls its profile. Keeping the section angles explicit at the
# cheek and the outward curl avoids a twist at the turn of each lock.
# (inner x, inner y, inner z, outer x, outer y, outer z, half depth)
CHEEK = (
    (66, -168, 1008, 95, -156, 1039, 11),
    (59, -232, 1004, 141, -191, 1051, 23),
    (66, -293, 990, 184, -224, 1040, 32),
    (86, -326, 964, 226, -238, 1015, 36),
    (111, -336, 939, 263, -241, 975, 37),
    (137, -337, 914, 288, -240, 931, 35),
    (156, -335, 889, 300, -240, 889, 29),
    (169, -328, 862, 302, -242, 851, 26),
    (174, -323, 837, 295, -245, 817, 24),
    (175, -319, 811, 281, -248, 788, 21),
    (172, -315, 781, 257, -254, 763, 18),
    (171, -308, 745, 231, -263, 739, 15),
    (177, -290, 708, 208, -268, 708, 8),
    (191, -265, 671, 193, -264, 671, 1),
)
FLICK = (
    (149, -36, 970, 192, -36, 998, 21),
    (173, -34, 940, 229, -28, 990, 30),
    (195, -36, 912, 262, -20, 973, 36),
    (214, -43, 881, 286, -15, 950, 41),
    (231, -52, 853, 304, -13, 923, 45),
    (246, -55, 828, 316, -15, 897, 45),
    (260, -49, 804, 325, -16, 874, 41),
    (275, -34, 785, 333, -13, 855, 36),
    (292, -11, 774, 342, -5, 839, 31),
    (311, 13, 768, 352, 9, 827, 25),
    (332, 33, 769, 364, 26, 818, 19),
    (354, 48, 774, 377, 42, 813, 13),
    (376, 56, 786, 391, 53, 810, 8),
    (402, 66, 807, 403, 65, 809, 1),
)


def shape_lock(obj, guide, sign):
    verts = obj.data.vertices
    if len(verts) != 8 * len(guide):
        raise ValueError(obj.name)
    for ring, row in enumerate(guide):
        inside, outside = Vector(row[:3]), Vector(row[3:6])
        center = (inside + outside) / 2
        span = outside - center
        depth = Vector((span.y * span.x, -span.x**2 - span.z**2, span.z * span.y))
        depth.normalize()
        for j in range(8):
            angle = math.tau * j / 8
            p = center + span * (sign * math.cos(angle)) + depth * (row[6] * math.sin(angle))
            p.x *= sign
            verts[ring * 8 + j].co = p / 1000
    obj.data.update()


def refine_lock(obj):
    # One smoothing pass only on the short eight-sided lofts, ahead of the
    # armature and MToon outline. The spring weights follow the surface.
    if len(obj.data.vertices) != 112 or len(obj.data.polygons) != 106:
        raise ValueError(obj.name)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Round the shaft and soften the root", "SUBSURF")
    modifier.levels = 1
    bpy.ops.object.modifier_move_to_index(modifier=modifier.name, index=0)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    check_surface(obj)


def round_nape(obj):
    # Continue the crown down behind the ears. Follow the back of the neck,
    # leaving the forehead, the eyelids and the common skull intact.
    mesh = obj.data
    columns = 84
    if len(mesh.vertices) != 1 + columns * 19:
        raise ValueError(obj.name)
    for column in range(columns):
        edge = mesh.vertices[1 + columns * 17 + column].co.copy()
        angle = abs(math.degrees(math.atan2(edge.x, -edge.y - .065)))
        t = min(1., max(0., (angle - 65) / 35))
        influence = t * t * (3 - 2*t)
        if influence == 0:
            continue
        side = min(1., max(0., (130 - angle) / 38))
        lower = (.689 + .014 * side - edge.z) * influence
        for row, descent, inset in ((13, .019, -.003), (14, .072, -.013), (15, .206, -.024),
                                    (16, .54, -.019), (17, 1., .036), (18, 1., .036)):
            v = mesh.vertices[1 + row * columns + column]
            scale = 1. - inset * influence * side
            v.co.x *= scale
            v.co.y = (v.co.y + .065) * scale - .065
            v.co.z += descent * lower
    mesh.update()
    check_surface(obj)


def main(out):
    source = MODEL / "Corefolder-58.blend"
    if hashlib.sha256(source.read_bytes()).hexdigest() != "e04c7052becc5fb4fbbf4367b53a89f5d70f70f01b3c21f5ff65699461d89703":
        raise ValueError("Expected the December 2 Isoya revision")
    if not bpy.app.background or out.exists():
        raise ValueError("Use background Blender and a new directory")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    for side, sign in (("L", 1), ("R", -1)):
        refit(scene.objects["Hair | pricked fox ear " + side], sign)
        shape_lock(scene.objects["Hair | face-framing wave " + side], CHEEK, sign)
        shape_lock(scene.objects["Hair | upper nape flick " + side], FLICK, sign)
        for name in ("face-framing wave", "upper nape flick", "long nape layer 1", "long nape layer 2"):
            refine_lock(scene.objects[f"Hair | {name} {side}"])
    refine_lock(scene.objects["Hair | swept central lock"])
    round_nape(scene.objects["Hair | swept scalp"])
    bpy.context.view_layer.update()
    meshes = [scene.objects[n] for n in json.loads(scene["corefolder_export_meshes"])]
    stem = out / "Corefolder-58-Detail"
    result = save_character(scene.objects["Armature"], meshes, stem.with_suffix(".blend"),
                            stem.with_suffix(".vrm"), title="Corefolder-58 Isoya",
                            version="0.1-detail-study")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
