"""blender -b --factory-startup -P vrm.py -- <機番>...   out/ の原本から VRM と動きを書き出し、読み直して測る (WIP09・WIP13 の道具を使う)"""
import sys, json, struct, runpy, pathlib; sys.dont_write_bytecode = True
ns = sys.argv[sys.argv.index("--") + 1:]; h = pathlib.Path(__file__).resolve().parent; r = h.parents[1]; t = r / "WIP09-Blender-Shared/JointLedger/series/tools"; o = str(h.parent / "out")
sys.argv = ["x", "--", o, "WIP18", *ns]; runpy.run_path(str(t / "export.py"))
sys.path.insert(0, str(h)); from lamps import lamps
for f in ("pack.py", "vproof.py"):
    sys.argv = [f, str(r / "WIP13"), o, *ns]; runpy.run_path(str(t / f))
    if f == "pack.py": assert all([lamps(pathlib.Path(o) / f"7274IS{n}/7274IS{n}-WIP.vrm") for n in ns if not n.endswith("A")])      # A は土台の機体の MToon を引き継ぐ
