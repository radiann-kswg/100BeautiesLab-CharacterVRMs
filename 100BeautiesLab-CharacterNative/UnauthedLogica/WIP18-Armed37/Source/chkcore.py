"""コアと、静止した胴の重なりが、球の下の座面だけか。球の中心からの高さの範囲を出す"""
import bpy, sys
from mathutils.bvhtree import BVHTree
arm = bpy.data.objects["rig"]; sc = bpy.context.scene; U = sys.argv[-1]; arm.animation_data.action = bpy.data.actions["CoreTray"]; c = bpy.data.objects[f"{U}_Core_1"]; out = {}
def tr(o): m = arm.pose.bones[o.name].matrix @ arm.data.bones[o.name].matrix_local.inverted(); return [m @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
for f in range(1, 206, 6):
    sc.frame_set(f); v, p = tr(c); t = BVHTree.FromPolygons(v, p); z0 = (min(a.z for a in v) + max(a.z for a in v)) / 2
    for o in arm.children:
        if o == c: continue
        w, q = tr(o); h = t.overlap(BVHTree.FromPolygons(w, q))
        if h: zs = [v[k].z - z0 for i, _ in h for k in p[i]]; a = out.setdefault(o.name, [1e9, -1e9, 0]); a[0] = min(a[0], *zs); a[1] = max(a[1], *zs); a[2] += 1
print("CK", U, "core size", round(max(a.x for a in v) - min(a.x for a in v), 1), {k: [round(x, 1) for x in a] for k, a in out.items()})
