"""Render VRM head relief on a local GPU, with fixed scale and raking soft light.

Only run in an isolated Blender background process. No .blend or settings are saved.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def render(source, dest, backend, yaw):
    bpy.ops.wm.read_homefile(use_empty=True)
    status = bpy.ops.wm.vrm_license_warning(import_anyway=True, filepath=str(source),
        extract_textures_into_folder=False, enable_mtoon_outline_preview=False)
    if status != {"FINISHED"}:
        raise RuntimeError(f"Import failed for {source}")
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = backend
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == backend
    gpu = [d.name for d in prefs.devices if d.use]
    if not gpu:
        raise RuntimeError(f"No {backend} GPU found")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = scene.render.resolution_y = 760
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (.09, .11, .15)
    clay = bpy.data.materials.new("Matte clay")
    clay.diffuse_color = (.55, .52, .48, 1)
    clay.roughness = .8
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.data.materials.clear()
            obj.data.materials.append(clay)

    center = Vector((0, -.08, .89))

    def place(data, position):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = position
        obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()
        return obj

    for name, pos, power, size in (("Key", (-1.4,-1.9,2.55), 135, 1.1),
                                   ("Fill", (1.4,-1.8,1.2), 45, 1.4),
                                   ("Rim", (.65,.9,2.0), 95, .8)):
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.energy, lamp.size = power, size
        place(lamp, pos)
    a = math.radians(yaw)
    camera = place(bpy.data.cameras.new("Head"), center + Vector((-3*math.sin(a), -3*math.cos(a), 0)))
    scene.camera = camera
    camera.data.type, camera.data.ortho_scale = "ORTHO", .87
    scene.render.filepath = str(dest)
    print("CYCLES GPU", backend, gpu, source.name, flush=True)
    if bpy.ops.render.render(write_still=True) != {"FINISHED"}:
        raise RuntimeError("Render failed")
    return dict(source=source.name, sha256=sha256(source.read_bytes()).hexdigest(), image=dest.name,
                blender=bpy.app.version_string, device=gpu, backend=backend, yaw=yaw, spanM=.87)


def main():
    if not bpy.app.background:
        raise RuntimeError("Use a separate --background process")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", default="OPTIX")
    parser.add_argument("--yaw", type=float, default=25)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("models", type=Path, nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    records = [render(p.resolve(), out / f"{i:02}-{p.stem}.png", args.backend, args.yaw)
               for i, p in enumerate(args.models)]
    (out / "clay.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
