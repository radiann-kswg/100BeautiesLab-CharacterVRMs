import bpy, sys, re, json, pathlib
for U in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.open_mainfile(filepath=str(pathlib.Path(__file__).resolve().parent / f"rig-{U}.blend")); arm = bpy.data.objects["rig"]; arm.animation_data.action = bpy.data.actions["Arms"]; sc = bpy.context.scene
    L = {int(m.name[3:].split(".")[0]): o.name for o in arm.children for m in o.data.materials if m and re.match(r"Out\d", m.name)}; n = max(L, default=0) + 1; pos = {i: [] for i in L}
    for f in range(1, 97):
        sc.frame_set(f)
        for i, b in L.items(): pos[i].append(arm.pose.bones[b].matrix.translation.copy())
    bad = [(i, round(k / 96, 2), round(.16 + .68 * i / max(n - 1, 1), 2)) for i, p in sorted(pos.items()) for k in [max(range(96), key=lambda f: abs(p[f].y - p[0].y))] if abs(k / 96 - .16 - .68 * i / max(n - 1, 1)) > .03]
    j = pathlib.Path(bpy.data.filepath).with_suffix('.json'); d = json.loads(j.read_text()); d['peak'] = [max(range(96), key=lambda f: abs(pos[i][f].y - pos[i][0].y)) / 96 for i in sorted(pos)]; j.write_text(json.dumps(d, indent=1))
    print("LAMP", U, n if L else 0, bad or "ok")
