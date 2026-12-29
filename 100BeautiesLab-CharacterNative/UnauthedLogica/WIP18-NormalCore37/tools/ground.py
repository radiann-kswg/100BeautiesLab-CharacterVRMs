"""blender -b --factory-startup -P ground.py -- <機番>...   全コマの最低点を測り、床より沈むコマだけ機体全体を持ち上げる (部品どうしの位置は変わらない)"""
import bpy, sys, pathlib, numpy as np
O = pathlib.Path(__file__).resolve().parent.parent / "out"
def lows(sc, ob):
    L = []
    for f in range(1, 206):
        sc.frame_set(f); A = arm.matrix_world; P = {b.name: np.array(A @ b.matrix @ arm.data.bones[b.name].matrix_local.inverted() @ A.inverted()) for b in arm.pose.bones}
        L.append(min(float((v @ P[b][2, :3]).min() + P[b][2, 3]) for b, v in ob))
    return np.array(L)
for n in sys.argv[sys.argv.index("--") + 1:]:
    p = O / f"7274IS{n}/7274IS{n}-jointed.blend"; bpy.ops.wm.open_mainfile(filepath=str(p)); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); ob = []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.vertex_groups or not o.data.vertices or o.hide_render: continue
        v = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", v); M = np.array(o.matrix_world); ob.append((o.vertex_groups[max(o.data.vertices[0].groups, key=lambda g: g.weight).group].name, v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]))
    z = lows(sc, ob); up = np.maximum(0, -z); print("GROUND", n, "low mm", round(z.min() * 1000, 3), "frames", [int(i) + 1 for i in np.where(up > 2e-4)[0]], "float mm", round(z[45:165].max() * 1000, 2))
    if up.max() < 2e-4: continue
    b = arm.pose.bones["hips"]; assert b.parent is None and all(q.parent for q in arm.pose.bones if q != b), "根の骨が一つでない"
    for f in np.where(up > 0)[0]:
        sc.frame_set(int(f) + 1); M = b.matrix.copy(); M.translation.z += float(up[f]); b.matrix = M; b.keyframe_insert("location", frame=int(f) + 1)
    z = lows(sc, ob); print("GROUND", n, "after", round(z.min() * 1000, 3)); assert z.min() > -3e-4; bpy.ops.wm.save_mainfile(compress=True)
