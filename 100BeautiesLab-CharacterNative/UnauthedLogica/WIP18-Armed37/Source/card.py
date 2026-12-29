"""blender -b --factory-startup -P card.py -- 04 10 ... 284 285 dock   機体表用の1機ずつの図（同じ向き・同じ縮尺。合体だけ縮尺が違う）"""
import bpy, sys, pathlib
from math import radians, sin, cos
from mathutils import Vector as V
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent)); from usegpu import gpu
H = pathlib.Path(__file__).resolve().parent; (H / "card").mkdir(exist_ok=True)
for U in sys.argv[sys.argv.index("--") + 1:]:
    st = U in ("284", "285", "dock"); bpy.ops.wm.open_mainfile(filepath=str(H.parent / "rig28x.blend" if st else H / f"rig-{U}.blend")); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    gpu()
    arm.animation_data.action = bpy.data.actions[("Arms_Docked" if U == "dock" else "Arms_Solo") if st else "Arms"]; sc.frame_set(1)
    ms = [o for o in arm.children if o.type == "MESH"]
    if st and U != "dock":
        for o in ms: o.hide_render = not o.name.startswith(U)
        ms = [o for o in ms if not o.hide_render]
    dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in ms: e = o.evaluated_get(dg); P += [e.matrix_world @ v.co for v in e.data.vertices]
    lo, hi = V(map(min, *P)), V(map(max, *P)); y, q = radians(32), radians(16); look = V((-sin(y) * cos(q), -cos(y) * cos(q), sin(q)))
    cam = bpy.data.objects.new("vc", bpy.data.cameras.new("vc")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = 3000 if U == "dock" else 2350; cam.data.clip_end = 20000; sc.camera = cam
    cam.rotation_euler = look.to_track_quat("Z", "Y").to_euler(); cam.location = (lo + hi) / 2 + look * 6000; r = sc.render; r.resolution_x = r.resolution_y = 1200; r.film_transparent = True; r.filepath = str(H / f"card/{U}.png"); bpy.ops.render.render(write_still=True); print("CARD", U, len(ms), round(hi.z - lo.z))
