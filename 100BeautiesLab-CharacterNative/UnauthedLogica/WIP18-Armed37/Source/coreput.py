"""武装姿VRMの仮の球を、通常姿担当の軽いコアへ入れ替える。使い方: python coreput.py <武装姿.vrm> <core-lite.vrm> <出力.vrm> [骨の頭文字。合体は 284_ と 285_ で2回]
コアは骨 Core に付け、材質は既存の武装姿（82）の「IS Core …」にそろえる。ほかの網・骨・動きは変えない。元のファイルは読むだけ。"""
import sys, json, struct, re, numpy as np
REF = "D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Armed/7274IS82/7274IS82-Armored-WIP.vrm"
DT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def load(f): b = open(f, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; return json.loads(b[20:20 + n]), b[28 + n:]
def rd(g, B, i):
    a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; w = NC[a["type"]]; d = np.dtype(DT[a["componentType"]]); assert v.get("byteStride", w * d.itemsize) == w * d.itemsize and "sparse" not in a
    return np.frombuffer(B, d, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], w)
src, core, dst = sys.argv[1:4]; PRE = sys.argv[4] if len(sys.argv) > 4 else ""; G, B = load(src); K, KB = load(core); R = {m["name"]: m for m in load(REF)[0]["materials"]}
raw = bytearray(B[:G["buffers"][0]["byteLength"]]); V, A = G["bufferViews"], G["accessors"]
def put(a, kind, target, bounds=False):
    a = np.ascontiguousarray(a, DT[kind]); raw.extend(bytes(-len(raw) % 4)); V.append(dict(buffer=0, byteOffset=len(raw), byteLength=a.nbytes, target=target)); raw.extend(a.tobytes()); w = 1 if a.ndim == 1 else a.shape[1]
    A.append(dict(bufferView=len(V) - 1, componentType=kind, count=len(a), type={1: "SCALAR", 3: "VEC3", 4: "VEC4"}[w]) | (dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if bounds else {})); return len(A) - 1
S = G["skins"][0]["joints"]; J = [i for i, n in enumerate(S) if re.fullmatch(PRE + "Core_1" if PRE else r"(\w+_)?Core_1|Core", G["nodes"][n]["name"])]; assert len(J) == 1, J; J = J[0]
q0 = [x[on] for m in G["meshes"] for p in m["primitives"] if G["materials"][p["material"]]["name"] == "IS Core" for x, on in [(rd(G, B, p["attributes"]["POSITION"]), rd(G, B, p["attributes"]["JOINTS_0"])[:, 0] == J)] if on.any()]; assert len(q0) == 1; c = (q0[0].min(0) + q0[0].max(0)) / 2      # 仮の球の中心
old, cut, kept = [], 0, 0
for m in G["meshes"]:
    for p in m["primitives"][:]:                       # 仮の球（骨 Core だけに付く面）を外す
        j = rd(G, B, p["attributes"]["JOINTS_0"])[:, 0]; i = rd(G, B, p["indices"]).reshape(-1, 3); x = rd(G, B, p["attributes"]["POSITION"]); on = (j[i] == J).all(1); q = on & (np.linalg.norm(x[i] - c, axis=2) < .1772).all(1); kept += int((on & ~q).sum())      # 球と一緒に動く受けは残す
        if not q.any(): continue
        old.append(rd(G, B, p["attributes"]["POSITION"])[np.unique(i[q])]); cut += int(q.sum())
        if q.all(): m["primitives"].remove(p)
        else: p["indices"] = put(i[~q].ravel(), 5125, 34963)
old = np.concatenate(old); r = np.linalg.norm(old - c, axis=1).max()
by = {}
for n in K["nodes"]:
    if "mesh" not in n: continue
    for p in K["meshes"][n["mesh"]]["primitives"]: by.setdefault(re.sub(r"\.\d+$", "", K["materials"][p["material"]]["name"]), []).append((rd(K, KB, p["attributes"]["POSITION"]), rd(K, KB, p["attributes"]["NORMAL"]), rd(K, KB, p["indices"]).ravel().astype(np.int64), p["material"]))
allp = np.concatenate([x[0] for L in by.values() for x in L]); kc = np.array([0, .1747, 0], "f4"); kr = np.linalg.norm(allp - kc, axis=1).max(); assert kr < .1755 and abs(r - .175) < .004, (kr, r)
tri = 0
for k, L in by.items():
    at = np.cumsum([0] + [len(x[0]) for x in L]); P = np.concatenate([x[0] for x in L]) - kc + c; N = np.concatenate([x[1] for x in L]); I = np.concatenate([x[2] + o for x, o in zip(L, at)]); tri += len(I) // 3
    m = json.loads(json.dumps(R.get("IS Core " + k) or K["materials"][L[0][3]])); m["name"] = "IS Core " + k; assert not re.search(r'"index"', json.dumps(m)); at_ = next((i for i, x in enumerate(G["materials"]) if x == m), None)
    if at_ is None: at_ = len(G["materials"]); G["materials"].append(m)
    j = np.zeros((len(P), 4)); j[:, 0] = J; w = np.zeros((len(P), 4)); w[:, 0] = 1
    G["meshes"].append(dict(name="Core " + k, primitives=[dict(attributes=dict(POSITION=put(P, 5126, 34962, True), NORMAL=put(N, 5126, 34962), JOINTS_0=put(j, 5123, 34962), WEIGHTS_0=put(w, 5126, 34962)), indices=put(I, 5125, 34963), material=at_)]))
    G["scenes"][0]["nodes"].append(len(G["nodes"])); G["nodes"].append(dict(name="Core " + k, mesh=len(G["meshes"]) - 1, skin=0))
for a in G["animations"]: a["name"] = {"tray": "CoreTray", "cycle": "ArmsCycle", "fuse": "Dock"}.get(a["name"], a["name"])      # CreationsDB の既存機と同じ名前
G["animations"].sort(key=lambda a: a["name"] != "Dock")      # 合体は既存機と同じく先頭
G["extensionsUsed"] = sorted({*G["extensionsUsed"], *(e for m in G["materials"] for e in m.get("extensions", {}))})
ref = sorted({x for m in G["meshes"] for p in m["primitives"] for x in [p["indices"], *p["attributes"].values()]} | {x for a in G["animations"] for s in a["samplers"] for x in (s["input"], s["output"])} | {s["inverseBindMatrices"] for s in G["skins"]}); mp = {x: i for i, x in enumerate(ref)}      # 使われなくなったデータを落とす
for m in G["meshes"]:
    for p in m["primitives"]: p["indices"] = mp[p["indices"]]; p["attributes"] = {k: mp[x] for k, x in p["attributes"].items()}
for a in G["animations"]:
    for s in a["samplers"]: s["input"], s["output"] = mp[s["input"]], mp[s["output"]]
for s in G["skins"]: s["inverseBindMatrices"] = mp[s["inverseBindMatrices"]]
out, NV, NA = bytearray(), [], []
for x in ref: a = dict(A[x]); v = dict(V[a["bufferView"]]); d = raw[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]; out.extend(bytes(-len(out) % 4)); v["byteOffset"] = len(out); out.extend(d); a["bufferView"] = len(NV); NV.append(v); NA.append(a)
G["accessors"], G["bufferViews"] = NA, NV; out.extend(bytes(-len(out) % 4)); G["buffers"] = [dict(byteLength=len(out))]
js = json.dumps(G, ensure_ascii=False, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); open(dst, "wb").write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(js) + len(out), len(js), 0x4E4F534A) + js + struct.pack("<II", len(out), 0x004E4942) + out)
print("PUT", dst.split("/")[-1], "placeholder", cut, "carrier", kept, "r", round(float(r) * 1000, 1), "core", tri, "r", round(float(kr) * 1000, 2), "total", sum(NA[p["indices"]]["count"] // 3 for m in G["meshes"] for p in m["primitives"]), "center", c.round(4).tolist(), "MB", round(len(out) / 1e6, 1))
