"""blender -b <原本> -P blturn.py -- <保存先> [軸の左右位置mm]   markturn.py と同じことを Blender 原本へ行う"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]; CX = float(a[1]) if len(a) > 1 else 0
o = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(("Roof_1", "Yoke_roof_1", "Address_1"))); me = o.data; nm = [m.name for m in me.materials]
S = {v for p in me.polygons if nm[p.material_index] in ("Milled", "Oxide") for v in p.vertices}; Z = [me.vertices[v].co.z for v in S]; zm = (min(Z) + max(Z)) / 2; assert all(set(p.vertices) <= S or not set(p.vertices) & S for p in me.polygons)
if CX:
    for mat, lo in (("Frame", 199), ("Armor", 190.5)):
        F = [p for p in me.polygons if nm[p.material_index] == mat]; q = {v for p in F for v in p.vertices if lo < abs(me.vertices[v].co.x) < 212.5 and abs(me.vertices[v].co.y) < 105 and abs(me.vertices[v].co.z - zm) < 50}
        while True:
            bad = {v for p in F if set(p.vertices) & q and not set(p.vertices) <= q for v in p.vertices} & q
            if not bad: break
            q -= bad
        print("BL", mat, sum(set(p.vertices) <= q for p in F)); S |= q
for v in S: c = me.vertices[v].co; c.x, c.y = (2 * CX * (1 if c.x > 0 else -1)) - c.x, -c.y
me.update(); print("BL", o.name, len(S), "custom normals", me.has_custom_normals); bpy.ops.wm.save_as_mainfile(filepath=a[0], compress=True)
