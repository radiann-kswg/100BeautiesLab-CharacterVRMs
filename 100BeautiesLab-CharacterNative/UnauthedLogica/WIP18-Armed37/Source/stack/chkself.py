"""blender -b rig28x.blend -P chk28x.py -- 分担 分担数   二機の間とコアの通り道の当たり"""
import bpy, sys
from mathutils.bvhtree import BVHTree
i, n = map(int, sys.argv[sys.argv.index("--") + 1:]); arm = bpy.data.objects["284_285_rig"]; sc = bpy.context.scene
obs = [o for o in arm.children]; H = {}
R = {o: ([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons], [o.matrix_world @ v.co for v in o.data.vertices]) for o in obs}
jobs = [(a, f) for a, s in (("Arms_Solo", 6), ("Arms_Docked", 6)) for f in range(1, int(bpy.data.actions[a].frame_range[1]) + 1, s)][i::n]
for a, f in jobs:
    arm.animation_data.action = bpy.data.actions[a]; sc.frame_set(f); T = {}; B = {}
    for o in obs:
        pb = arm.pose.bones[o.name]; m = pb.matrix @ arm.data.bones[o.name].matrix_local.inverted(); vs = [m @ v for v in R[o][0]]; B[o] = [(min(v[k] for v in vs), max(v[k] for v in vs)) for k in range(3)]; T[o] = vs
    tr = {}
    def bvh(o): tr[o] = tr.get(o) or BVHTree.FromPolygons(T[o], R[o][1]); return tr[o]
    core = [o for o in obs if o.name[4:].startswith("Core") and "bed" not in o.name]
    pairs = [(p, q) for p in obs if p.name[:3] == "284" for q in obs if q.name[:3] == "285"] + ([(p, q) for p in core for q in obs if p != q] if a[:4] == "Core" else [])
    if a[:4] == "Arms": pairs += [(p, q) for x, p in enumerate(obs) for q in obs[x + 1:] if p.name[:3] == q.name[:3]]   # 武装の動き: 同じ機体の中も見る
    for p, q in pairs:
        if all(B[p][k][0] < B[q][k][1] and B[q][k][0] < B[p][k][1] for k in range(3)) and bvh(p).overlap(bvh(q)): H.setdefault((a, p.name, q.name), []).append(f)
for k, v in H.items(): print("PH", *k, *v)
