"""blender -b --factory-startup -P vrm.py -- <機番>...   out/ の原本から VRM と動きを書き出し、読み直して測る (WIP09・WIP13 の道具を使う)"""
import sys, json, struct, runpy, pathlib; sys.dont_write_bytecode = True
ns = sys.argv[sys.argv.index("--") + 1:]; h = pathlib.Path(__file__).resolve().parent; r = h.parents[1]; t = r / "WIP09-Blender-Shared/JointLedger/series/tools"; o = str(h.parent / "out")
sys.argv = ["x", "--", o, "WIP18", *ns]; runpy.run_path(str(t / "export.py"))
def lamps(p):                                          # 灯 (cyan・gold) を MToon にする。常灯なので地の色は 8%、色は発光に持たせる
    b = p.read_bytes(); n = struct.unpack_from("<I", b, 12)[0]; d = json.loads(b[20:20 + n]); hit = 0
    for m in d["materials"]:
        if m["name"].split(".")[0] not in ("cyan", "gold"): continue
        q = m["pbrMetallicRoughness"]; c = q["baseColorFactor"][:3]; ex = m.setdefault("extensions", {})
        if "VRMC_materials_mtoon" in ex: continue
        ex.pop("KHR_materials_emissive_strength", None); hit += 1; q.update(baseColorFactor=[v * .08 for v in c] + [1], metallicFactor=0, roughnessFactor=1); m["emissiveFactor"] = c
        ex["VRMC_materials_mtoon"] = dict(specVersion="1.0", transparentWithZWrite=False, renderQueueOffsetNumber=0, shadeColorFactor=[v * .044 for v in c], shadingToonyFactor=0, outlineWidthMode="none")
    assert hit; d["extensionsUsed"] = sorted({*d.get("extensionsUsed", ()), "VRMC_materials_mtoon"}); j = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); rest = b[20 + n:]
    p.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 20 + len(j) + len(rest), len(j), 0x4E4F534A) + j + rest)
for f in ("pack.py", "vproof.py"):
    sys.argv = [f, str(r / "WIP13"), o, *ns]; runpy.run_path(str(t / f))
    if f == "pack.py": [lamps(pathlib.Path(o) / f"7274IS{n}/7274IS{n}-WIP.vrm") for n in ns if not n.endswith("A")]      # A は土台の機体の MToon を引き継ぐ
