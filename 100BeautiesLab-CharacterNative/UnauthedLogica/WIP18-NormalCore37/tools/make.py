"""blender -b --factory-startup -P make.py -- <機番> [check|full]   出力は ../out/7274IS<機番>/"""
import sys, json, time; sys.path.insert(0, __file__.rsplit("make.py")[0]); sys.dont_write_bytecode = True
import bpy
from kit import *; import kit, gclash
a = sys.argv[sys.argv.index("--") + 1:]; n = a[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
import importlib
mod = next(m for m in map(importlib.import_module, ("deco", "twin", "bus", "sel", "ctr", "reg", "bip")) if n in m.SPEC)
t = time.time(); un = mod.build(n)
if "raw" not in a: import detail, fill; fill.fill(un, 1 if mod.__name__ == "bus" else 5); detail.apply(un)
if hasattr(un, "opt"): import dress; dress.prune(un)
print("parts", len(un.parts), "bones", len(un.bones), round(time.time() - t, 1), "s")
out = HERE.parent / "out" / ("7274IS" + n); ver = {o: np.array([v.co[:] for v in o.data.vertices]) for o in un.parts}
W = lambda f, o, P: ver[o] @ np.array(P[f][o["bone"]])[:3, :3].T + np.array(P[f][o["bone"]])[:3, 3]
P = {f: pose((f - 1) / 87, un, ver) for f in range(1, 89)}
c = np.array([0, 0, P[1]["hips"][2][3]]); rr = {o.name: float(np.linalg.norm(W(1, o, P) - c, axis=1).max()) for o in un.parts}
st = np.vstack([W(88, o, P) for o in un.parts]); jump = max(float(np.linalg.norm(W(f + 1, o, P) - W(f, o, P), axis=1).max()) for f in range(1, 88) for o in un.parts)
rep = dict(unit=n, parts=len(un.parts), bones=len(un.bones), tris=sum(len(p.vertices) - 2 for o in un.parts for p in o.data.polygons), coreRadius=round(max(rr.values()), 2), over=[k for k, v in rr.items() if v > 174.5],
           stand=[round(float(x), 1) for x in st.max(0) - st.min(0)], zmin=round(float(st[:, 2].min()), 3), maxStep=round(jump, 1), open=[o.name for o in un.parts if (lambda b: (b.from_mesh(o.data), any(not e.is_manifold for e in b.edges))[1])(bmesh.new())])
fr = range(1, 89) if "full" in a else [1, 88] + (list(range(4, 88, 3)) if "check" in a else []); C = gclash.clash(un, P, fr)
rep["clash"] = {f"{k[0]} | {k[1]}": v for k, v in sorted(C.items(), key=lambda q: -max(q[1].values()))}
finish(un, out / f"7274IS{n}-jointed.blend"); (out / "check.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), "utf8")
print(json.dumps({k: v for k, v in rep.items() if k != "clash"}, ensure_ascii=False)); print(len(rep["clash"]), *list(rep["clash"].items())[:60], sep="\n"); print(round(time.time() - t, 1), "s")
