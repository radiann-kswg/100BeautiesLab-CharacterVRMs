"""blender -b rig-241.blend -P chk1.py -- 241   静止時には重ならず、動きの途中でだけ重なる部品の組と、コアの当たり"""
import bpy, sys
from mathutils.bvhtree import BVHTree
arm = bpy.data.objects["rig"]; sc = bpy.context.scene; obs = list(arm.children); H = {}; R = {o: ([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in obs}
def hits(a, f):
    arm.animation_data.action = bpy.data.actions[a]; sc.frame_set(f); T = {}; B = {}; tr = {}
    for o in obs: m = arm.pose.bones[o.name].matrix @ arm.data.bones[o.name].matrix_local.inverted(); T[o] = [m @ v for v in R[o][0]]; B[o] = [(min(v[k] for v in T[o]), max(v[k] for v in T[o])) for k in range(3)]
    def bvh(o): tr[o] = tr.get(o) or BVHTree.FromPolygons(T[o], R[o][1]); return tr[o]
    return {(p.name, q.name) for i, p in enumerate(obs) for q in obs[i + 1:] if all(B[p][k][0] < B[q][k][1] and B[q][k][0] < B[p][k][1] for k in range(3)) and bvh(p).overlap(bvh(q))}
rest = hits("CoreTray", 1); core = {p for p in rest if any(x.startswith("Core_") or " Core_" in x or x[4:].startswith("Core_") for x in p)}
for a, s in (("CoreTray", 6), ("Arms", 3)):
    for f in range(1, int(bpy.data.actions[a].frame_range[1]) + 1, s):
        for p in hits(a, f) - rest: H.setdefault((a, *p), []).append(f)
print("CK", sys.argv[-1], "core at rest", sorted(core))
for k, v in H.items(): print("CK", *k, f"{v[0]}-{v[-1]}", len(v))
