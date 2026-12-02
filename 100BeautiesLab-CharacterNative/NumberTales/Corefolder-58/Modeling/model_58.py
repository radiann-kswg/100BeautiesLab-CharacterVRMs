"""Build an editable Isōya Corefolder from the shared VRM 0.x starter."""
import argparse
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
ROOT = HERE.parents[3]
sys.path.insert(0, str(NATIVE / "Corefolder-Training"))
sys.path.insert(0, str(NATIVE / "Corefolder-49/Modeling"))

from atlas_tail_sculpt import atlas_material, fit_outline
from corefolder_springs import add_collider_group, add_spring_chain, save_character
from crown_surface import make_crown
from face_articulation import PROFILES, finish_face
from model_49 import Sculpt, catmull, independent_iris_uv, restore_body_surface, reverse_if_inward
from modeling_draft import bind, mesh_object
from native_tail_profiles import fork_tip, load_tail, make_plume
from refine_models import linear, toon
from torso_profile import add_cranial_base, fit_common_torso

FUR = "#C48455"
TIP = "#EF9D46"
WORK = ROOT / ".cache/corefolder-trial-20261202"


def material(name, color, *, image=None, outline=.00065, masked=False):
    mat = toon("58 " + name, color, outline)
    ext = mat.vrm_addon_extension.mtoon1
    ext.alpha_mode = "MASK" if masked else "OPAQUE"
    ext.alpha_cutoff = .48
    shade = ext.extensions.vrmc_materials_mtoon
    shade.outline_color_factor = linear("#5A3827")
    shade.shading_shift_factor = .55 if image else .30
    if image:
        shade.shade_color_factor = (.91, .89, .87)
        tex = bpy.data.images.load(str(image), check_existing=True)
        ext.pbr_metallic_roughness.base_color_texture.index.source = tex
        shade.shade_multiply_texture.index.source = tex
    return mat


class IsoyaSculpt(Sculpt):
    def __init__(self, arm, body, face, maps):
        self.arm, self.collection = arm, body.users_collection[0]
        self.items = [body, face]
        self.fur = material("chestnut hair and outer ears", FUR)
        self.under = material("lower hair layers", "#AD6F4C", outline=.00055)
        self.ear_lining = material("ear lining", "#FFFCED", outline=0)
        self.ear_tuft = material("orange ear tuft", TIP, outline=0)
        self.tail_fur = atlas_material(58, HERE)
        tail = self.tail_fur.vrm_addon_extension.mtoon1
        tail.pbr_metallic_roughness.base_color_factor = (.90, .90, .90, 1)
        tail.extensions.vrmc_materials_mtoon.outline_width_mode = "worldCoordinates"
        tail.extensions.vrmc_materials_mtoon.outline_width_factor = .00065
        self.bib = material("white belly and brown body", "#FFFFFF", image=maps / "58-body.png")
        self.skin = material("white face and turquoise eyes", "#FFFFFF",
                             image=maps / "58-face.png", outline=0, masked=True)

    def add_body(self, body):
        restore_body_surface(body)
        bpy.context.view_layer.objects.active = body
        decimate = body.modifiers.new("Native torso density", "DECIMATE")
        decimate.decimate_type = "UNSUBDIV"
        decimate.iterations = 2
        bpy.ops.object.modifier_move_to_index(modifier=decimate.name, index=0)
        bpy.ops.object.modifier_apply(modifier=decimate.name)
        fit_common_torso(body)
        body.data.materials.clear()
        body.data.materials.append(self.bib)
        mesh = body.data
        while mesh.uv_layers:
            mesh.uv_layers.remove(mesh.uv_layers[0])
        uvs = mesh.uv_layers.new(name="Cylindrical bib")
        for polygon in mesh.polygons:
            polygon.material_index = 0
            polygon.use_smooth = True
            points = [mesh.vertices[i].co for i in polygon.vertices]
            uv = [(.5 + math.atan2(p.x, -(p.y + .07)) / math.tau,
                   max(0., min(1., p.z / .713))) for p in points]
            seam = max(u for u, _ in uv) - min(u for u, _ in uv) > .5
            for i, (u, v) in zip(polygon.loop_indices, uv):
                uvs.data[i].uv = (u + int(seam and u < .5), v)

    def add_face(self, face):
        if len(face.data.vertices) != 926:
            raise ValueError("Corefolder-58 needs the canonical 926-vertex face")
        face.data.materials.clear()
        face.data.materials.append(self.skin)
        for polygon in face.data.polygons:
            polygon.material_index = 0
            polygon.use_smooth = True
        independent_iris_uv(face)
        # The official expressions show a compact mouth. #16 supplies its
        # source opening and cavity while #4 supplies the head/eye fit.
        PROFILES[58] = (16, .96, .68)
        finish_face(58, face, self.arm)
        cranial = add_cranial_base(self.arm, face, 85, self.collection)
        # The shared routine's #85 profile uses the same official coat swatch.
        cranial.data.materials[0].name = "Corefolder Cranial Base #58"
        self.items.append(cranial)

    def add_crown(self):
        # The cap clears the eyelids. Its brow hem is higher than the
        # independent long central lock and falls to either temple.
        angle_keys = [-math.pi, -2.3, -1.7, -1.26, -.94, -.62, -.35, 0.,
                      .35, .64, .95, 1.29, 1.7, 2.3, math.pi]
        hem_keys = [.725, .729, .747, .786, .808, .872, .932, .949,
                    .927, .860, .804, .780, .748, .725, .725]
        angles = sorted({-math.pi + i * math.tau / 72 for i in range(72)} | set(angle_keys[:-1]))

        def surface(angle, t):
            hem = np.interp(angle, angle_keys, hem_keys)
            sweep = math.acos((hem - .873) / .210) * t
            radius = math.sin(sweep)
            return Vector((.260 * radius * math.sin(angle),
                           -.065 - .278 * radius * math.cos(angle),
                           .873 + .210 * math.cos(sweep)))

        make_crown(self, "Hair | swept scalp", angles, 18, surface, self.fur, self.under)

    def add_ears(self):
        # A slanted triangular scoop on each side. The folded coat, pale
        # interior and orange tuft share a single surface.
        for sign, label in ((-1, "R"), (1, "L")):
            offset = .010 if sign > 0 else 0.
            rim = [(.122, -.128, .969), (.161, -.120, 1.062),
                   (.296, -.071, 1.188 + offset), (.330, -.039, 1.117 + offset),
                   (.336, -.022, 1.019), (.309, -.071, .929),
                   (.250, -.157, .910), (.185, -.172, .936)]
            rim = [(sign * x, y, z) for x, y, z in rim]
            ring = [catmull(rim, i / 40, True) for i in range(40)]
            center = Vector((sign * .256, -.092, 1.006))
            rings = [[p.copy() for p in ring],
                     [center.lerp(p, .84) + Vector((0, -.001, 0)) for p in ring],
                     [center.lerp(p, .48) + Vector((0, .013, 0)) for p in ring]]
            vertices = [p for section in rings for p in section]
            vertices += [center + Vector((0, .006, 0)), center + Vector((0, .047, 0))]
            faces, materials = [], []
            count = len(ring)
            for i in range(count):
                nxt = (i + 1) % count
                faces.extend([(i, nxt, count + nxt, count + i),
                              (count + i, count + nxt, 2 * count + nxt, 2 * count + i),
                              (2 * count + i, 2 * count + nxt, 3 * count),
                              (nxt, i, 3 * count + 1)])
                materials.extend([0, 1, 2, 0])
            obj = self.mesh("Hair | pricked fox ear " + label, vertices, faces, self.fur)
            obj.data.materials.append(self.ear_lining)
            obj.data.materials.append(self.ear_tuft)
            for polygon, index in zip(obj.data.polygons, materials):
                polygon.material_index = index
            bind(obj, self.arm)

    def add_hair(self):
        cheeks = add_collider_group(self.arm, "58 cheek", "head",
                                    [((0, -.038, .869), .158)])
        back = add_collider_group(self.arm, "58 nape", "head",
                                  [((0, .059, .674), .201)])
        fringe = [(.072, -.264, 1.034), (.031, -.329, 1.004),
                  (.014, -.358, .946), (.005, -.375, .888), (-.038, -.390, .837)]
        obj = self.tube("Hair | swept central lock", fringe,
                        [.052, .060, .065, .037, .001],
                        [.022, .026, .024, .018, .001], (1, 0, 0), self.fur)
        bind(obj, self.arm)
        for sign, label in ((-1, "R"), (1, "L")):
            def mirror(path):
                return [(sign * x, y, z) for x, y, z in path]

            front = mirror([(.128, -.246, 1.026), (.179, -.263, .964),
                            (.219, -.271, .894), (.233, -.267, .812),
                            (.224, -.270, .755), (.239, -.256, .705)])
            obj = self.tube("Hair | face-framing wave " + label, front,
                            [.041, .059, .072, .057, .034, .001],
                            [.020, .030, .029, .025, .017, .001], (.88, .43, 0), self.fur)
            add_spring_chain(self.arm, obj, "Hair58_cheek_" + label, front[3:],
                             parent="head", kind="hair", radius=.011, colliders=[cheeks])
            temple = mirror([(.203, -.002, .972), (.265, .010, .912), (.299, .027, .843),
                             (.311, .045, .775), (.343, .092, .742)])
            obj = self.tube("Hair | upper nape flick " + label, temple,
                            [.065, .071, .057, .034, .001],
                            [.038, .041, .036, .020, .001], (1, 0, 0), self.fur)
            bind(obj, self.arm)

            roots = [
                ([(.085, .098, 1.003), (.153, .157, .882), (.246, .174, .743),
                  (.358, .128, .574), (.440, .062, .417), (.502, .013, .356)],
                 [.066, .112, .142, .146, .099, .001], [.038, .060, .078, .088, .061, .001]),
                ([(.128, .158, .942), (.187, .225, .815), (.253, .254, .697),
                  (.340, .202, .513), (.409, .115, .343), (.463, .023, .262)],
                 [.065, .109, .131, .128, .091, .001], [.041, .054, .062, .074, .049, .001]),
            ]
            for i, (path, width, depth) in enumerate(roots):
                path = mirror(path)
                obj = self.tube(f"Hair | long nape layer {i + 1} {label}", path,
                                width, depth, (1, 0, 0), self.fur if i == 0 else self.under)
                add_spring_chain(self.arm, obj, f"Hair58_nape_{i + 1}_{label}", path[2:],
                                 parent="head", kind="hair", radius=.020, colliders=[back])

    def add_tails(self, depth_scale):
        atlas = json.loads((HERE / "Tails-58.json").read_text(encoding="utf-8"))
        width, height = atlas["size"]
        scale = 1.395 / (width - 12)
        source = load_tail()
        collider = add_collider_group(self.arm, "58 back", "hips", [((0, -.044, .355), .258)])
        # root height, bulb Y, tip Y and ring radius for the visible atlas rows.
        sections = [(.43, .40, .29, .212), (.43, .40, .29, .212),
                    (.35, .24, .07, .193), (.35, .24, .07, .193),
                    (.42, .59, .53, .222), (.30, .318, -.034, .223),
                    (.30, .318, -.034, .223), (.28, .48, .38, .221)]

        def position(pt, y):
            return np.array(((pt[0] - width / 2) * scale, y, .023 + (height - 7 - pt[1]) * scale))

        for index, (record, section) in enumerate(zip(atlas["plumes"], sections, strict=True)):
            root_z, bulb_y, tip_y, radius = section
            name = f"Tail_{'Upper' if index < 5 else 'Lower'}_{index + 1:02d}"
            bulb = position(record["center"], .224 + (bulb_y - .224) * depth_scale)
            tip_y = .224 + (tip_y - .224) * depth_scale
            tips = [position(pixel, tip_y) for pixel in record["visibleDistalLandmarks"]]
            if len(tips) == 2:
                tips[1][1] += .025
            root = np.array([bulb[0] * .31, .224, root_z])
            xyz, faces, guide = make_plume(source, root, bulb, np.mean(tips, axis=0),
                                           radius, radius * .89, .092)
            if len(tips) == 2:
                xyz, faces, distance = fork_tip(source, xyz, faces, *tips)
            else:
                distance = np.empty(len(xyz))
                for ids, fraction, *_ in source[0]:
                    distance[ids] = fraction
            outline = np.array([position(pixel, 0)[[0, 2]] for pixel in record["outline"]])
            correction = fit_outline(xyz, faces, distance, bulb[[0, 2]], outline)
            xyz[:, [0, 2]] += correction
            for point, band in zip(guide, (0, 4, 7, 10, 14)):
                differences = abs(distance - source[0][band][1])
                shift = correction[differences <= differences.min() + 1.e-7].mean(axis=0)
                point.x += shift[0]
                point.z += shift[1]
            obj = self.mesh(name, xyz.tolist(), faces, self.tail_fur)
            obj["atlas_plume"] = record["name"]
            obj["distal_lobes"] = len(tips)
            mesh = obj.data
            topology = bmesh.new()
            topology.from_mesh(mesh)
            closed = all(edge.is_manifold for edge in topology.edges)
            area = min(polygon.calc_area() for polygon in topology.faces)
            topology.free()
            if not closed or area < 1e-10:
                raise ValueError(f"Degenerate or open geometry in {name}")
            uv = mesh.uv_layers.new(name="Official tail color atlas")
            x0, y0, x1, y1 = record["crop"]
            tx, ty = record["tile"]
            px = xyz[:, 0] / scale + width / 2
            py = height - 7 - (xyz[:, 2] - .023) / scale
            u = (tx + .5 + 251 * np.clip((px - x0) / (x1 - x0), 0, 1)) / 1024
            v = 1 - (ty + .5 + 251 * np.clip((py - y0) / (y1 - y0), 0, 1)) / 1024
            for loop in mesh.loops:
                uv.data[loop.index].uv = (u[loop.vertex_index], v[loop.vertex_index])
            subdiv = obj.modifiers.new("Basis plume smoothing", "SUBSURF")
            subdiv.levels = 1
            with bpy.context.temp_override(object=obj, active_object=obj):
                bpy.ops.object.modifier_apply(modifier=subdiv.name)
            add_spring_chain(self.arm, obj, name, guide, radius=.015, colliders=[collider])


def build(starter, maps, out, depth_scale):
    bpy.ops.wm.open_mainfile(filepath=str(starter.resolve()), load_ui=False, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    arm, body, face = [bpy.data.objects[name] for name in ("Armature", "Body", "Face")]
    sculpt = IsoyaSculpt(arm, body, face, maps)
    sculpt.add_body(body)
    sculpt.add_face(face)
    sculpt.add_crown()
    sculpt.add_ears()
    sculpt.add_hair()
    sculpt.add_tails(depth_scale)
    bpy.context.scene.name = "Corefolder 58 - Isoya"
    result = save_character(arm, sculpt.items, out / "Corefolder-58.blend", out / "Corefolder-58.vrm",
                            title="Corefolder-58 Isoya", version="0.1", character_number=58)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--starter", type=Path, default=WORK / "starters/Corefolder-58/Corefolder-58-Starter.blend")
    parser.add_argument("--maps", type=Path, default=WORK / "model58")
    parser.add_argument("--out", type=Path, default=HERE)
    # The saved rough has a shallower rump and lower plumes sweeping forward.
    # Match the direction of that curl while retaining the atlas's rear array.
    parser.add_argument("--tail-depth-scale", type=float, default=.81)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    build(args.starter, args.maps, args.out, args.tail_depth_scale)
