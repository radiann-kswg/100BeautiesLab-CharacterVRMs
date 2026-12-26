"""Refine the two related ear shells without repainting their packed atlases."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from corefolder_springs import save_character

MASTERS = {
    57: "0c6b18c331ca233f24f66241602f8f7ec51b2d1379cbd42eef0e0d1b9dc62263",
    75: "1f88611273c2e9b4881c32d11711f074e2ec5e25403484a5cb54cd4cf5409527",
}


def adjust(mesh, index, n):
    # design_57 and model_75 use 24 sides. Repeated cap UVs take up
    # 35 steps in the atlas. Leave the seam and the cap samples in place.
    loops = [i for p in mesh.polygons if p.material_index == index for i in p.loop_indices]
    coords = mesh.uv_layers.active.data
    origin = np.array((516, 4) if n == 57 else (4, 345))
    span = np.array((504, 333))
    uv = (np.array([coords[i].uv[:] for i in loops]) * 1024 - origin) / span
    if not np.allclose(uv.min(axis=0), 0) or not np.allclose(uv.max(axis=0), 1):
        raise ValueError("Review atlas layout")
    angle = uv[:, 0] * math.tau * 35 / 24
    h = uv[:, 1]
    # Expose the pale tuft above the hair. The tuft reaches further toward
    # the outside of the opening, with the top edge sweeping back down.
    pad = .36 if n == 57 else .40
    centre = .82 if n == 57 else .86
    middle = np.interp(h, [0,.12,.28,.46,.66,.93,1], [0,0,.8,1,.55,0,0])
    relief = np.interp(angle, [0,.25,.5,.8,1.1,1.45,1.75], [0,.25,.85,1,1,.5,0])
    crest = np.interp(angle, [0,.26,.5,.8,1.05,1.32,1.65], [0,0,.036,.075,.052,-.015,0])
    v = h - middle * (crest + .23 * (h-pad) * relief)
    u = angle - middle * relief * (.065 + .27 * (angle-centre))
    new = np.column_stack([u * 24 / (35 * math.tau), v])
    if not np.all((new >= 0) & (new <= 1.000001)):
        raise ValueError("Outside ear atlas")
    for corner, pair in zip(loops, (new * span + origin) / 1024, strict=True):
        coords[corner].uv = pair

    # Tighten the upper taper without pulling the root through the scalp.
    # #57 has joined ears with an irregular cut along the scalp.
    ids = {mesh.loops[i].vertex_index for i in loops}
    shared = {i for p in mesh.polygons if p.material_index != index for i in p.vertices}
    for i in ids - shared:
        p = mesh.vertices[i].co
        if n == 57:
            height = [1.10, 1.145, 1.187, 1.212]
            axis = [.24, .25, .261, .267]
        else:
            height = [1.065, 1.096, 1.149, 1.193, 1.22]
            axis = [.193, .199, .208, .218, .224]
        t = max(0., min(1., (p.z-height[0]) / (height[-1]-height[0])))
        x = np.interp(p.z, height, axis)
        sign = 1 if p.x > 0 else -1
        taper = .34 if n == 57 else .11
        p.x = sign * (x + (abs(p.x)-x)*(1-taper*t) + (.007 if n == 75 else .006)*t*t)
        p.z += .004*t*t
    mesh.update()


def fair_pony(obj):
    """Fair only the inner bend and two folded points near the root on #75."""
    mesh = obj.data
    p = np.array([v.co[:] for v in mesh.vertices]).reshape(28, 14, 3)
    for _ in range(2):
        p[7:12,5:9] = .16*(p[6:11,5:9]+p[8:13,5:9]) + .68*p[7:12,5:9]
    for i in range(7, 12):
        for j in range(5, 9):
            mesh.vertices[14*i+j].co = p[i,j]
    for i in (61, 62):
        mesh.vertices[i].co.x += .004
    mesh.update()


def main(n, out):
    src = HERE.parents[1] / f"Corefolder-{n}/Modeling/Corefolder-{n}.blend"
    if not bpy.app.background or out.exists() or hashlib.sha256(src.read_bytes()).hexdigest() != MASTERS[n]:
        raise ValueError("Expected a new directory and the December 2 master in background Blender")
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    arm = scene.objects["Armature"]
    meshes = [scene.objects[name] for name in json.loads(scene["corefolder_export_meshes"])]
    material = "Fivens • fur and inward ear bowl" if n == 57 else "75 ivory inner ears and pale ear tufts"
    ears = [(obj.data, idx) for obj in meshes for idx, m in enumerate(obj.data.materials)
            if m.name == material]
    if len(ears) != (1 if n == 57 else 2):
        raise ValueError("Check ear materials")
    for mesh, slot in ears:
        adjust(mesh, slot, n)
    if n == 75:
        fair_pony(scene.objects["Hair ponytail"])
    stem = out / f"Corefolder-{n}-Detail"
    result = save_character(arm, meshes, stem.with_suffix(".blend"), stem.with_suffix(".vrm"),
                            title=arm.data.vrm_addon_extension.vrm0.meta.title, version="0.1-detail-study")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    number, directory = sys.argv[sys.argv.index("--") + 1:]
    main(int(number), Path(directory).resolve())
