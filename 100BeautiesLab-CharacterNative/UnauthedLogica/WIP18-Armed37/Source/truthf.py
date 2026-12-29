"""既存機の軽い版を隔離Unityで見比べる材料を作る。元のVRMの姿勢から外形を計算し、元(o付き)と軽い版を同じフォルダへ置く。python truth27.py <出力> <VRM…>"""
import sys, json, struct, shutil, pathlib, numpy as np
DT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = dict(SCALAR=1, VEC3=3, VEC4=4, MAT4=16); O = pathlib.Path(sys.argv[1]); O.mkdir(exist_ok=True)
def load(f):
    b = open(f, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; g = json.loads(b[20:20 + n]); B = b[28 + n:]
    def rd(i): a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; w = NC[a["type"]]; return np.frombuffer(B, DT[a["componentType"]], a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)
    return g, rd
def rot(q): x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
for f in map(pathlib.Path, sys.argv[2:]):
    g, rd = load(f); par = {c: i for i, x in enumerate(g["nodes"]) for c in x.get("children", [])}; X, J, W = [], [], []; ib = {}
    for sk in g["skins"]:
        for j, m in zip(sk["joints"], rd(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)): ib[j] = m.astype(float)
    for n in g["nodes"]:
        if "mesh" in n:
            jt = np.array(g["skins"][n["skin"]]["joints"])
            for p in g["meshes"][n["mesh"]]["primitives"]: a = p["attributes"]; X.append(rd(a["POSITION"])); J.append(jt[rd(a["JOINTS_0"]).astype(int)]); W.append(rd(a["WEIGHTS_0"]))
    X, J, W = (np.concatenate(q) for q in (X, J, W)); assert (W.max(1) > .999).all(), "剛体でない"; J = J[np.arange(len(J)), W.argmax(1)]; clips = []
    for nm, a in zip(("tray", "cycle", "fuse"), sorted(g["animations"], key=lambda a: a["name"] == "Dock")):   # 2つ目は機体ごとに名前が違う（Arms・Gun・Blade・Turret）
        assert a["name"] == {"tray": "CoreTray", "fuse": "Dock"}.get(nm, a["name"]); ch = [(c["target"]["node"], c["target"]["path"], rd(a["samplers"][c["sampler"]]["input"]).ravel(), rd(a["samplers"][c["sampler"]]["output"])) for c in a["channels"]]; rows = []
        for fr in (range(0, round(max(g["accessors"][q["input"]]["max"][0] for q in a["samplers"]) * 24) + 1, 12) if any(q["name"] == "Dock" for q in g["animations"]) else sorted({*range(0, 205 if nm == "tray" else 96, 24 if nm == "tray" else 48), 96 if nm == "tray" else 48})):
            L = [dict(translation=n.get("translation", [0, 0, 0]), rotation=n.get("rotation", [0, 0, 0, 1])) for n in g["nodes"]]
            for n, p, k, v in ch: L[n][p] = v[int(np.argmin(abs(k - fr / 24)))]
            M = {}
            def w(i):
                if i not in M: m = np.eye(4); m[:3, :3] = rot(np.array(L[i]["rotation"], float)); m[:3, 3] = L[i]["translation"]; M[i] = w(par[i]) @ m if i in par else m
                return M[i]
            lo, hi = np.full(3, 9e9), np.full(3, -9e9)
            for j in np.unique(J): T = w(j) @ ib[j]; q = X[J == j] @ T[:3, :3].T + T[:3, 3]; lo = np.minimum(lo, q.min(0)); hi = np.maximum(hi, q.max(0))
            rows.append(dict(frame=fr + 1, min=[-hi[0], lo[1], lo[2]], max=[-lo[0], hi[1], hi[2]]))
        clips.append(dict(name=nm, rows=rows))
    b = f.name[:-8]; t = json.dumps(dict(clips=clips))
    for tag, src in ((b, pathlib.Path("full") / f.name), *()):
        shutil.copyfile(src, O / f"{tag}-WIP.vrm"); (O / f"{tag}-truth.json").write_text(t, encoding="utf8")
        for s in ("tray", "cycle", "lights", *(["fuse"] if (f.parent / f"{b}-fuse.json").exists() else [])): (O / f"{tag}-{s}.json").write_text((f.parent / f"{b}-{s}.json").read_text(encoding="utf8").replace(b, tag, 1), encoding="utf8")
    print(b, len(clips[0]["rows"]), flush=True)
