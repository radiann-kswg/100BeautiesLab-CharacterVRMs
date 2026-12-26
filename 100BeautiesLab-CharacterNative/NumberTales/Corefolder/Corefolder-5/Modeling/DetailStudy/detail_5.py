"""Fit Izu's outward-facing ear folds and untwist the small left temple knot."""
import hashlib
import json
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MODEL = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(MODEL.parents[1] / "Corefolder-Training"),
                str(MODEL.parents[1] / "Corefolder-49/Modeling")]
from corefolder_springs import save_character
from model_49 import catmull


# Millimetres. The teal edge runs from the crown to the tip. The cream
# opening and the two-lobed mint marking follow the outside, above the wrap.
RIM = [(111,-118,1006), (134,-114,1092), (169,-93,1163),
       (205,-71,1206), (222,-59,1216), (239,-39,1182),
       (280,0,1085), (296,15,1004), (268,-39,949),
       (210,-119,932), (151,-135,959)]
LINING = [(178,-144,1031), (189,-125,1080), (202,-108,1140),
          (215,-84,1191), (221,-68,1207), (234,-52,1176),
          (273,-11,1082), (289,1,1004), (264,-51,961),
          (220,-109,970), (191,-133,1004)]
MINT = [(188,-117,1032), (191,-108,1052), (204,-89,1074),
        (217,-72,1085), (227,-57,1078), (239,-43,1069),
        (253,-29,1068), (257,-25,1041), (243,-46,1013),
        (221,-76,1000), (199,-101,1017)]


def fit(ear, sign):
    mesh = ear.data
    if len(mesh.vertices) != 134 or len(mesh.polygons) != 176:
        raise ValueError("Expected Izu's original 44-point ear rings")
    samples = [catmull(loop, i / 44, closed=True)
               for loop in (RIM, LINING, MINT) for i in range(44)]
    samples.extend(((221, -74, 1045), (212, -37, 1020)))
    for v, (x, y, z) in zip(mesh.vertices, samples, strict=True):
        v.co = Vector((sign * x, y, z)) * .001
    check_shell(mesh)


def untwist(knot):
    # At the tight return the old width axis reversed and the fabric crossed
    # itself. Keep the first two rings attached, follow the local tangent in a
    # single plane, and shorten just the inner radius through the fold.
    mesh = knot.data
    if len(mesh.vertices) != 112:
        raise ValueError("Expected 14 eight-sided sections")
    points = [v.co.copy() for v in mesh.vertices]
    centres = [sum(points[i:i+8], Vector()) / 8 for i in range(0, len(points), 8)]
    outer = (13, 16, 20, 24, 27, 28, 28, 27, 25, 18, 18, 15, 11, 8)
    inner = (13, 16, 20, 22, 22, 17, 14, 10, 6, 4, 6, 8, 8, 8)
    axis = Vector((1, .5, 0)).normalized()
    normal = Vector((.5, -1, 0)).normalized()
    for i in range(2, len(centres)):
        tangent = centres[min(i + 1, 13)] - centres[i - 1]
        out = (-tangent.z * axis + Vector((0, 0, tangent.dot(axis)))).normalized()
        for j in range(8):
            phase = j * tau / 8
            width = outer[i] if cos(phase) >= 0 else inner[i]
            offset = out * (cos(phase) * width) + normal * (sin(phase) * 5.5)
            mesh.vertices[i * 8 + j].co = centres[i] + offset * .001
    check_shell(mesh)


def check_shell(mesh):
    mesh.update()
    mesh.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], triangles, all_triangles=True)
    if any(set(triangles[i]).isdisjoint(triangles[j]) for i, j in tree.overlap(tree)):
        raise ValueError(f"Self-intersecting shell on {mesh.name}")


def main(out):
    source = MODEL / "Corefolder-5.blend"
    if hashlib.sha256(source.read_bytes()).hexdigest() != "b0e0c439bd557c99aec0ca2eb11b4fc2a99620d33004000d2ee9ae6795f48c6d":
        raise ValueError("Expected Izu's December 2 bandage fit revision")
    if not bpy.app.background or out.exists():
        raise ValueError("Use background Blender and a new directory")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    for side, sign in (("left", 1), ("right", -1)):
        fit(scene.objects["Hair | pointed fox ear " + side], sign)
    untwist(scene.objects["Bandage | tie at left temple"])
    bpy.context.view_layer.update()
    meshes = [scene.objects[n] for n in json.loads(scene["corefolder_export_meshes"])]
    stem = out / "Corefolder-5-Detail"
    result = save_character(scene.objects["Armature"], meshes, stem.with_suffix(".blend"),
                            stem.with_suffix(".vrm"), title="Corefolder-5 Izu",
                            version="0.1-detail-study")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
