import bpy, sys
from mathutils.bvhtree import BVHTree
act, f, a, b = sys.argv[-4:]; arm = bpy.data.objects["rig"]; arm.animation_data.action = bpy.data.actions[act]; bpy.context.scene.frame_set(int(f))
def tr(o): m = arm.pose.bones[o.name].matrix @ arm.data.bones[o.name].matrix_local.inverted(); return [m @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
(v, p), (w, q) = tr(bpy.data.objects[a]), tr(bpy.data.objects[b]); h = BVHTree.FromPolygons(v, p).overlap(BVHTree.FromPolygons(w, q))
for n, vs, ps, i in ((a, v, p, 0), (b, w, q, 1)): z = [vs[k] for x in h for k in ps[x[i]]]; print("WH", n, [(round(min(t[k] for t in z)), round(max(t[k] for t in z))) for k in range(3)])
