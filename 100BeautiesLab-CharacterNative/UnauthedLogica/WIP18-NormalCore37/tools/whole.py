"""組んだ機体と土台の機体の、部品どうしの当たりを全88コマで比べ、増えた組だけを出す。
blender -b --factory-startup -P whole.py -- 521 82"""
import bpy, sys, re, collections; sys.path.insert(0, __file__.rsplit("whole.py")[0]); sys.dont_write_bytecode = True
import gclash; from pathlib import Path; from mathutils import Matrix as M
R = Path(__file__).resolve().parents[1]; n, s = sys.argv[sys.argv.index("--") + 1:]; K = M.Scale(1000, 4); out = []; MV = []
for k, f in ((s, R.parent / f"7274Automatons/Normal/7274IS{s}/7274IS{s}-jointed.blend"), (n, R / f"out/7274IS{n}A/7274IS{n}A-jointed.blend")):
    bpy.ops.wm.open_mainfile(filepath=str(f)); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); P = {}; ps = []
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups and o.data.polygons and not o.hide_render]:
        me = o.data.copy(); me.transform(K @ o.matrix_world); q = bpy.data.objects.new("c", me); q["bone"] = o.vertex_groups[max(o.data.vertices[0].groups, key=lambda g: g.weight).group].name; q["b"] = q["bone"]; q["k"] = re.sub(rf"(?<!\d){k}(?!\d)", "#", o.name); ps.append(q)
    for fr in range(1, 89): sc.frame_set(fr); bpy.context.view_layer.update(); P[fr] = {b.name: K @ arm.matrix_world @ b.matrix @ arm.data.bones[b.name].matrix_local.inverted() @ (K @ arm.matrix_world).inverted() for b in arm.pose.bones}
    nm = {q.name: q["k"] for q in ps}
    MV.append(({q["k"]: q["b"] for q in ps}, P))
    class U: parts = ps; links = set()
    out.append({tuple(sorted(nm[x] for x in k_)): set(v) for k_, v in gclash.clash(U, P, range(1, 89)).items()}); names = set(nm.values()); out.append(names)
a, an, b, bn = out; lab = {" | ".join(k): sorted(v)[:4] for k, v in a.items() if any("LTI_" in q for q in k)}; print("LABEL", lab); d = {k: sorted(v - a.get(k, set())) for k, v in b.items() if k[0] in an and k[1] in an and v - a.get(k, set())}
rel = lambda i, k, f: (lambda m, P: P[f][m[k[0]]].inverted() @ P[f][m[k[1]]])(*MV[i])      # 相対の動きが土台と同じ組は、もとから触れている面の丸め誤差
d = {k: v for k, v in d.items() if any(abs((rel(0, k, f) - rel(1, k, f))[i][3]) > .01 for f in v for i in range(3))}
print("WHOLE", n, "base", len(a), "now", len(b), "added(inherited parts)", len(d), sorted(((len(v), v[0], v[-1], " | ".join(k)) for k, v in d.items()), reverse=True)[:12])
