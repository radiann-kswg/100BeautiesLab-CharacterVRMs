"""Offline Blender 5.3 ear study. Pass -- --out <new directory> to write a separate pair."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "Corefolder-Training"))
from corefolder_springs import export_mesh_groups


# #49's two corefolder illustrations agree on the pointed outer lining and
# pale inner curl. Depth is inferred from the existing scalp and side view.
# Keys run clockwise on a 64-step loop. Coordinates are in millimetres.
RIM = [
    (0, 153, -159, 1045), (6, 209, -129, 1050), (13, 289, -86, 1056),
    (19, 357, -24, 1060), (21, 390, 17, 1061), (22, 391, 23, 1048),
    (25, 388, 17, 984), (28, 384, 9, 922), (32, 368, -17, 868),
    (36, 351, -60, 829), (40, 331, -99, 803), (41, 324, -111, 802),
    (44, 309, -145, 857), (49, 277, -215, 915), (53, 240, -261, 947),
    (56, 207, -261, 975), (59, 170, -243, 1015), (62, 140, -187, 1041)]
LINING = [
    (0, 292, -172, 957), (7, 317, -133, 977), (14, 348, -76, 1010),
    (20, 378, -9, 1047), (21, 386, 11, 1055), (23, 387, 9, 1018),
    (27, 382, 3, 950), (32, 368, -30, 882), (36, 354, -67, 845),
    (40, 335, -110, 814), (41, 330, -119, 812), (44, 325, -139, 855),
    (48, 311, -171, 897), (51, 287, -203, 924), (54, 257, -224, 940),
    (57, 270, -206, 944)]
TUFT = [
    (0, 289, -177, 953), (7, 312, -140, 970), (12, 326, -125, 965),
    (17, 337, -117, 949), (22, 345, -105, 925), (26, 352, -90, 912),
    (28, 360, -73, 909), (31, 354, -83, 889), (35, 344, -101, 869),
    (40, 334, -127, 862), (43, 330, -133, 863), (44, 327, -138, 866),
    (47, 311, -174, 895), (51, 288, -204, 922), (54, 263, -220, 939),
    (57, 272, -206, 942)]
HUB = np.array([321, -143, 918])


def curve(knots, t):
    """Periodic cubic Hermite interpolation with centred finite differences."""
    q = np.asarray(knots, dtype=float)
    step = [64, 0, 0, 0]
    q = np.vstack((q[-1] - step, q, q[0] + step, q[1] + step))
    i = np.searchsorted(q[:, 0], t, side="right") - 1
    a, b, c, d = q[i-1:i+3]
    s = (t - b[0]) / (c[0] - b[0])
    slope = ((1-s)*(c-a)/(c[0]-a[0]) - s*(d-b)/(d[0]-b[0])) * (c[0]-b[0])
    return (b + (c-b)*s*s*(3-2*s) + s*(1-s)*slope)[1:]


def reshape(mesh):
    if (len(mesh.vertices), len(mesh.polygons)) != (2235, 1907):
        raise ValueError("Unexpected crown topology")
    if [m.name for m in mesh.materials][2:] != ["49 Sky fur", "49 Ear lining", "49 Inner ear blue"]:
        raise ValueError("Unexpected ear materials")
    # The openings in crown_surface.make_crown use different angular samples
    # on each side. Match the four perimeter corners, keeping the seam fixed.
    for sign, start, first_face, n in ((-1, 1855, 1403, 62), (1, 2042, 1651, 64)):
        mirror = np.array([sign, 1, 1])
        top = n // 2 - 11

        def phase(i):
            k = i if sign == 1 else (top - i) % n
            return np.interp(k, [0, top, top+11, n-11, n], [0, 21, 32, 53, 64])

        for i in range(n):
            t = phase(i)
            perimeter = mesh.polygons[first_face+i]
            previous = mesh.polygons[first_face+(i-1) % n]
            seam, outer = sorted(set(perimeter.vertices) & set(previous.vertices))
            if outer != start+i or seam >= 1855:
                raise ValueError("Unexpected ear seam")
            base = np.array(mesh.vertices[seam].co) * mirror * 1000
            rim, lining, tuft = (curve(knots, t) for knots in (RIM, LINING, TUFT))
            # Blend the temple into each side's actual forehead to avoid
            # reversing the narrow band of polygons above the opening.
            u = np.interp(t, [0, 4, 48, 54, 62, 64], [.8, 0, 0, 1, 1, .8])
            rim = rim*(1-u) + u*(base*.6 + lining*.4 + [3, -10, 8])
            w = np.interp(t, [0, 7, 43, 46, 64], [1, 0, 0, 1, 1])
            tuft = tuft*(1-w) + w*(lining*.89 + HUB*.11)
            for j, point in enumerate((rim, lining, tuft)):
                mesh.vertices[start+n*j+i].co = point * mirror / 1000
            # The forehead side stays blue. Both materials are solid colours.
            if not 7 <= phase(i+.5) <= 44:
                mesh.polygons[first_face+2*n+i].material_index = 2
        mesh.vertices[start+3*n].co = HUB * mirror / 1000
    mesh.update()
    triangles = [tri.vertices[:] for tri in mesh.loop_triangles]
    tree = BVHTree.FromPolygons([v.co[:] for v in mesh.vertices], triangles, all_triangles=True)
    if any(set(triangles[i]).isdisjoint(triangles[j]) for i, j in tree.overlap(tree)):
        raise ValueError("Non-neighbour crown self-intersection")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source = HERE.parent / "Corefolder-49.blend"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if not bpy.app.background or digest != "c8e41ce8f5043857b86f7171d5b3b9e384e0fa85d42a4c86597c4a53e3a28e3f":
        raise ValueError("Use a background process with the reviewed #49 master")
    path = args.out.resolve() / "Corefolder-49-Detail"
    path.parent.mkdir(parents=True, exist_ok=True)
    if any(path.with_suffix(ext).exists() for ext in (".blend", ".vrm")):
        raise FileExistsError("Choose an unused output directory")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    objects = bpy.data.objects
    arm = objects["Armature"]
    scene = bpy.context.scene
    export = [objects[name] for name in json.loads(scene["corefolder_export_meshes"])]
    reshape(objects["Hair | swept crown and fox ears"].data)
    scene["detail_study_49"] = json.dumps(dict(sourceBlend=digest, changed="ear vertices and lining"))
    bpy.context.view_layer.update()
    with export_mesh_groups(arm, export):
        status = bpy.ops.export_scene.vrm(filepath=str(path.with_suffix(".vrm")),
                                          use_addon_preferences=False, export_only_selections=True,
                                          armature_object_name=arm.name, ignore_warning=True)
        if status != {"FINISHED"}:
            raise RuntimeError("VRM export failed")
    if bpy.ops.wm.save_as_mainfile(filepath=str(path.with_suffix(".blend")), copy=True) != {"FINISHED"}:
        raise RuntimeError("Blend save failed")


if __name__ == "__main__":
    main()
