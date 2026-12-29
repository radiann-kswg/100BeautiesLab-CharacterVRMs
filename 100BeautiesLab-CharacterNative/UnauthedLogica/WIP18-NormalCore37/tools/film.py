"""変形の動画と、通常姿・コアの画像を書き出す (GPU、EEVEE)。
blender -b <blend> -P film.py -- <出力フォルダ> <機番>      -> <機番>-transform.mp4 / -normal.png / -core.png   1080x1080、24 fps、204 コマ"""
import bpy, sys, math
from mathutils import Vector as V
out, n = sys.argv[sys.argv.index("--") + 1:][:2]; s = bpy.context.scene; r = s.render; r.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = 16; r.resolution_x = r.resolution_y = 1080; r.resolution_percentage = 100; r.fps = 24; s.frame_start, s.frame_end = 1, 204
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.76, .8, .88, 1); b.inputs[1].default_value = .8; s.view_settings.view_transform = "Standard"
for e, p in ((2.4, (-1.2, -2, 2.4)), (.9, (2, -1, 1)), (1.2, (.5, 2, 1.5))):
    l = bpy.data.lights.new("k", "SUN"); l.energy = e; l.angle = .15; o = bpy.data.objects.new("k", l); o.rotation_euler = (V((0, 0, .2)) - V(p)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = .88
y, p = math.radians(24), math.radians(9); d = V((-math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))); c.location = V((0, 0, .35)) + d * 3; c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
for f, k in ((103, "normal"), (1, "core")): s.frame_set(f); r.filepath = f"{out}/{n}-{k}.png"; bpy.ops.render.render(write_still=True)
i = r.image_settings; i.media_type = "VIDEO"; i.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.ffmpeg_preset = "GOOD"
r.filepath = f"{out}/{n}-transform.mp4"; bpy.ops.render.render(animation=True); m = bpy.data.movieclips.load(r.filepath); assert (m.size[0], m.size[1], m.frame_duration) == (1080, 1080, 204), (m.size[:], m.frame_duration); print("FILM", n, m.size[:], m.frame_duration)
