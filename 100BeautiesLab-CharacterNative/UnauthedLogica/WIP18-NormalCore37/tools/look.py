"""blender -b <blend> -P look.py -- <出力の頭> <コマ,...> [向き,...] [幅]   GPU (EEVEE) の確認画像"""
import bpy, sys, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; s = bpy.context.scene; s.render.engine = "BLENDER_EEVEE"; s.render.resolution_x = s.render.resolution_y = int(a[3]) if len(a) > 3 else 700
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .7, .78, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75; s.view_settings.view_transform = "Standard"
for e, k, p in ((3, 3, (-1.2, -2, 2.4)), (1.2, 4, (2, -1, 1)), (1.5, 3, (.5, 2, 1.5))):
    l = bpy.data.lights.new("k", "SUN"); l.energy = e; l.angle = .15; o = bpy.data.objects.new("k", l); o.rotation_euler = (V((0, 0, .2)) - V(p)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera = c; c.data.type = "ORTHO"
views = {"q": (30, 14), "f": (0, 4), "b": (205, 14), "t": (20, 65), "u": (30, -30), "s": (90, 4)}
for f in map(int, a[1].split(",")):
    s.frame_set(f); core = f in (1, 205)
    for v in (a[2] if len(a) > 2 else "q"):
        y, p = map(math.radians, views[v]); d = V((-math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))); c.data.ortho_scale = .42 if core else .78
        c.location = V((0, 0, .175 if core else .25)) + d * 3; c.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); s.render.filepath = f"{a[0]}{f:03d}{v}.png"; bpy.ops.render.render(write_still=True)
