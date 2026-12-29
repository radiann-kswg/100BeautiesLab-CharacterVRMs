"""blender -b rig-241.blend -P view1.py -- 241   骨組みから武装姿・撃つ瞬間・コア取り出しを描く"""
import bpy, sys, pathlib
from math import radians, sin, cos
from mathutils import Vector as V
U = sys.argv[-1]; H = pathlib.Path(__file__).resolve().parent; sc = bpy.context.scene; arm = bpy.data.objects["rig"]
cam = bpy.data.objects.new("vc", bpy.data.cameras.new("vc")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; TOP = max((o.matrix_world @ V(q)).z for o in bpy.data.objects if o.type == "MESH" for q in o.bound_box); cam.data.ortho_scale = max(2350, TOP * 1.55); cam.data.clip_end = 20000; sc.camera = cam; r = sc.render; r.resolution_x, r.resolution_y = 1000, 800
for i, (act, f, yaw, p) in enumerate((("Arms", 1, 32, 16), ("Arms", 46, 32, 16), ("CoreTray", 100, 212, 20), ("Arms", 1, 270, 10))):
    arm.animation_data.action = bpy.data.actions[act]; sc.frame_set(f); y, q = radians(yaw), radians(p); look = V((-sin(y) * cos(q), -cos(y) * cos(q), sin(q))); cam.rotation_euler = look.to_track_quat("Z", "Y").to_euler(); cam.location = V((0, 0, max(560, TOP * .5))) + look * 5000; r.filepath = str(H / f"v-{U}-{i}.png"); bpy.ops.render.render(write_still=True)
