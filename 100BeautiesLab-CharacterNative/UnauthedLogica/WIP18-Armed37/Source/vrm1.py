"""blender -b rig-241.blend -P vrm1.py -- 出力先 参照VRM 241   （単体の武装姿）
剛体の骨から VRM 1.0 と動作 JSON を書く。人型の骨は動かない支えで、部品の骨がその子になる。"""
import bpy, sys, json, struct, re, pathlib
import numpy as np
OUT, REF, KIND = sys.argv[-3:]; OUT = pathlib.Path(OUT); OUT.mkdir(parents=True, exist_ok=True)
arm = bpy.data.objects["rig"]; sc = bpy.context.scene; mesh = {o.name: o for o in arm.children}
for o in mesh.values(): o.modifiers.clear()
def pose(act, frames):                               # 骨ごとの、静止姿勢からの移り変わり（4x4、mm）
    arm.animation_data.action = bpy.data.actions[act]; out = {b.name: [] for b in arm.data.bones}
    for f in frames:
        sc.frame_set(f)
        for b in arm.pose.bones: out[b.name].append(np.array(b.matrix @ b.bone.matrix_local.inverted()))
    return {k: np.array(v) for k, v in out.items()}
dock = False; units = (KIND,); bones = [b.name for b in arm.data.bones]
CLIPS = {"tray": ("CoreTray", range(1, 206)), "cycle": ("Arms", range(1, 97))}
clips = {k: pose(*v) for k, v in CLIPS.items()}
D = {b: clips["cycle"][b][0] for b in bones}         # 既定の姿勢（単体は立ち姿、合体は合体後）
P = {}
for b in bones:
    m = mesh[b].data; co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); P[b] = co @ D[b][:3, :3].T + D[b][:3, 3]
z0 = min(p[:, 2].min() for p in P.values()); SH = np.eye(4); SH[2, 3] = -z0; P = {b: p - [0, 0, z0] for b, p in P.items()}
INFO = json.loads(pathlib.Path(bpy.data.filepath).with_suffix(".json").read_text())
def at(b, q): return (SH @ np.array([*q, 1.0]))[:3]
H = {}
for k, (x, y, z) in INFO["pose"].items():
    if k[0].isupper(): H["left" + k], H["right" + k] = (None, (x, y, z)), (None, (-x, y, z))
    else: H[k] = (None, (x, y, z))
order = ["hips", "spine", "chest", "neck", "head"] + [s + n for s in ("left", "right") for n in ("Shoulder", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]
HP = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck"}
for s in ("left", "right"): HP |= {s + "Shoulder": "chest", s + "UpperArm": s + "Shoulder", s + "LowerArm": s + "UpperArm", s + "Hand": s + "LowerArm", s + "UpperLeg": "hips", s + "LowerLeg": s + "UpperLeg", s + "Foot": s + "LowerLeg"}
pos = {k: at(*H[k]) for k in order}
host = lambda b: arm.data.bones[b]["host"]
PAR = {**{b: host(b) for b in bones}, **HP}; pos |= {b: at(b, arm.data.bones[b].head_local) for b in bones}; keys = order + bones; J = {k: i for i, k in enumerate(keys)}
xyz = lambda p: [p[0] / 1000, p[2] / 1000, -p[1] / 1000]
raw = bytearray(); views, acc = [], []
def put(v, kind=5126, bounds=False, target=None):
    a = np.asarray(v, dtype={5126: "<f4", 5123: "<u2", 5125: "<u4"}[kind]); raw.extend(bytes(-len(raw) % 4)); w = a.shape[1] if a.ndim == 2 else 1
    views.append(dict(buffer=0, byteOffset=len(raw), byteLength=a.nbytes) | ({"target": target} if target else {})); raw.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=kind, count=len(a), type={1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[w])
    if bounds: d |= dict(min=a.reshape(-1, w).min(0).tolist(), max=a.reshape(-1, w).max(0).tolist())
    acc.append(d); return len(acc) - 1
nodes = [dict(name=k, translation=[a - b for a, b in zip(xyz(pos[k]), xyz(pos[PAR[k]]) if k in PAR else (0, 0, 0))]) | ({"children": c} if (c := [J[q] for q in keys if PAR.get(q) == k]) else {}) for k in keys]
ib = np.zeros((len(keys), 16)); ib[:, [0, 5, 10, 15]] = 1
for i, k in enumerate(keys): ib[i, 12:15] = [-v for v in xyz(pos[k])]
skin = dict(joints=list(range(len(keys))), skeleton=0, inverseBindMatrices=put(ib))
TS = len(KIND) == 4; MODEL = f"72{'TS' if TS else '74IS'}{KIND}-Armored"
C3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # Blender → glTF
def quats(Rm):                                       # 回転行列の列 → 連続した四元数 xyzw
    from mathutils import Matrix
    out = []; p = None
    for r in Rm: q = Matrix(r.tolist()).to_quaternion(); q = -q if p and q.dot(p) < 0 else q; p = q; out.append([q.x, q.y, q.z, q.w])
    return np.array(out)
anims = []
for name, C in clips.items():
    n = len(C[bones[0]]); t = put(np.arange(n) / 24, bounds=True); an = dict(name=name, channels=[], samplers=[]); tr = []
    for b in bones:
        W = SH @ C[b] @ np.linalg.inv(D[b]) @ np.linalg.inv(SH); p = W[:, :3, :3] @ pos[b] + W[:, :3, 3]; T_ = np.array([xyz(q) for q in p]) - xyz(pos[PAR[b]]); Q = quats(C3 @ W[:, :3, :3] @ C3.T)
        for prop, arr, flip, rest in (("translation", T_, [-1, 1, 1], nodes[J[b]]["translation"]), ("rotation", Q, [1, -1, -1, 1], [0, 0, 0, 1])):
            an["channels"].append(dict(sampler=len(an["samplers"]), target=dict(node=J[b], path=prop))); an["samplers"].append(dict(input=t, output=put(arr), interpolation="LINEAR")); tr.append(dict(bone=b, rotation=prop == "rotation", data=(arr * flip).ravel().round(7).tolist()))
    anims.append(an); (OUT / f"{MODEL}-{name}.json").write_text(json.dumps(dict(model=MODEL, frames=n, fps=24, tracks=tr), separators=(",", ":")) + "\n", encoding="utf8")
truth = {}                                           # Unity と照合する外形（m、Unity の座標）
for name, C in clips.items():
    n = len(C[bones[0]]); rows = []
    for f in sorted({*range(0, n, 12), n - 1}):
        lo, hi = np.full(3, 9e9), np.full(3, -9e9)
        for b in bones: W = SH @ C[b][f] @ np.linalg.inv(D[b]) @ np.linalg.inv(SH); q = P[b] @ W[:3, :3].T + W[:3, 3]; lo = np.minimum(lo, q.min(0)); hi = np.maximum(hi, q.max(0))
        rows.append(dict(frame=f + 1, min=[-hi[0] / 1000, lo[2] / 1000, -hi[1] / 1000], max=[-lo[0] / 1000, hi[2] / 1000, -lo[1] / 1000]))
    truth[name] = rows
(OUT / f"{MODEL}-truth.json").write_text(json.dumps(dict(clips=[dict(name=k, rows=v) for k, v in truth.items()])), encoding="utf8")
# 材質は既存の武装姿と同じ値。合図の灯は消灯が暗い水色、表情で点く
b_ = open(REF, "rb").read(); ref = json.loads(b_[20:20 + struct.unpack("<I", b_[12:16])[0]]); RM = {m["name"][3:]: m for m in ref["materials"]}
FIN = {"Armor": (0, .40), "Plate": (0, .45), "Frame": (0, .45), "Rubber": (0, .70), "Steel": (1, .33), "Input": (.92, .30)}   # デザインシステムのそろえる値
def mat(k):
    lampy = re.match(r"(Out|Heat)(\d|Idle)", k)
    if k.startswith("TS") or TS and lampy:               # 72TS の色。元の材質の型を写し、色と金属感だけ入れ替える
        sel = k.startswith("TS selection"); q = next(x for x in bpy.data.materials if x.name.split(".")[0] == k).node_tree.nodes["Principled BSDF"].inputs; c = list(q["Base Color"].default_value)[:3]; m = json.loads(json.dumps(RM["Output" if lampy or sel or "Lamp" in k else "Armor"])); m["name"] = "IS " + k; pb = m["pbrMetallicRoughness"]; pb["baseColorFactor"] = [*c, 1]; pb["metallicFactor"], pb["roughnessFactor"] = float(q["Metallic"].default_value), float(q["Roughness"].default_value)
        if "emissiveFactor" in m and (lampy or "Lamp" in k): m["emissiveFactor"] = [v * (.18 if lampy else .8) for v in c]
        if sel: m["emissiveFactor"] = [0, 0, 0]          # 色の合図は MToon でだけ Unity に効く
        t = m.get("extensions", {}).get("VRMC_materials_mtoon", {})
        if "shadeColorFactor" in t: t["shadeColorFactor"] = [v * .55 for v in c]
        return m
    m = json.loads(json.dumps(RM["Output" if lampy and k[0] == "O" else "Heat" if lampy else "Core v2_ivory" if k == "Core" else k])); m["name"] = "IS " + k
    if lampy: m["emissiveFactor"] = [v * .18 for v in m["emissiveFactor"]]
    if k == "Heat": m["emissiveFactor"] = [v * .08 for v in m["emissiveFactor"]]
    if k in FIN: m["pbrMetallicRoughness"]["metallicFactor"], m["pbrMetallicRoughness"]["roughnessFactor"] = FIN[k]
    return m
mats, mid, meshes = [], {}, []
for u in units:                                      # 機ごとに一枚。材質ごとに面を分け、各頂点は一本の骨へ重み1
    acc_ = {}
    for b in bones:
        m = mesh[b].data; m.calc_loop_triangles(); nt = len(m.loop_triangles); lo = np.empty(nt * 3, "i"); m.loop_triangles.foreach_get("loops", lo); mi = np.empty(nt, "i"); m.loop_triangles.foreach_get("material_index", mi)
        vi = np.empty(len(m.loops), "i"); m.loops.foreach_get("vertex_index", vi); no = np.empty(len(m.loops) * 3); m.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3) @ D[b][:3, :3].T; v = P[b][vi[lo]].reshape(-1, 3, 3); N = no[lo].reshape(-1, 3, 3)
        area = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1); fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]) / np.maximum(area, 1e-9)[:, None]; bad = np.linalg.norm(N, axis=2) < .9; N[bad] = np.repeat(fn[:, None], 3, 1)[bad]
        for s in range(len(m.materials)):
            ok = (mi == s) & (area > 1e-4)
            if ok.any(): acc_.setdefault(m.materials[s].name.split(".")[0], []).append((v[ok].reshape(-1, 3), N[ok].reshape(-1, 3), np.full(ok.sum() * 3, J[b])))
    prims = []
    for k, L_ in acc_.items():
        v, N, j = (np.concatenate(x) for x in zip(*L_)); _, first, idx = np.unique(np.hstack([v.round(3), N.round(4), j[:, None]]), axis=0, return_index=True, return_inverse=True); G = lambda a: a[first][:, [0, 2, 1]] * [1, 1, -1]
        nn = G(N); nn /= np.linalg.norm(nn, axis=1, keepdims=True); jj = np.zeros((len(first), 4)); jj[:, 0] = j[first]; ww = np.zeros((len(first), 4)); ww[:, 0] = 1
        if k not in mid: mid[k] = len(mats); mats.append(mat(k))
        prims.append(dict(attributes=dict(POSITION=put(G(v) / 1000, bounds=True, target=34962), NORMAL=put(nn, target=34962), JOINTS_0=put(jj, 5123, target=34962), WEIGHTS_0=put(ww, target=34962)), indices=put(idx.ravel(), 5125, target=34963), material=mid[k]))
    nodes.append(dict(name=MODEL[:-8], mesh=len(meshes), skin=0)); meshes.append(dict(name=MODEL[:-8], primitives=prims))
# 合図: 桁の灯は板や裾が動く時に点き、熱線は刃が振られる時に光る（位相は armed.py の pulse と同じ中心）
def pu(c, f, w): x = max(0, 1 - abs((((f / 96) - c + .5) % 1) - .5) / w); return x * x * (3 - 2 * x)
ex = {}; NO = INFO["outs"]
for k in sorted((k for k in mid if re.match(r"(Out|Heat)\d", k)), key=lambda k: int(re.sub(r"\D", "", k))): i_ = int(re.sub(r"\D", "", k)); c = INFO["peak"][i_] if INFO.get("peak") else .16 + .68 * i_ / max(NO - 1, 1); ex[k.lower()] = (k, [1, .03, .04] if TS else RM["Output" if k[0] == "O" else "Heat"]["emissiveFactor"], [round(pu(c - .012, f, min(.05, .4 / max(NO - 1, 1))), 4) for f in range(96)])   # 砲口が先に点き、撃って下がる
for k in sorted(k for k in mid if k.startswith("TS selection")):      # 4052: 選ばれた刃だけ金から赤へ。Blender のドライバーの式を全コマで解く
    ds = [d.driver for d in bpy.data.materials[k].node_tree.animation_data.drivers if d.data_path.endswith("inputs[0].default_value")]; m_ = re.match(r'pose\.bones\["(.+)"\]\.location\[(\d)\]', ds[0].variables[0].targets[0].data_path); arm.animation_data.action = bpy.data.actions["Arms"]; w_ = []
    v_ = [d.expression.split(" if ")[0] for d in ds]; mats[mid[k]]["pbrMetallicRoughness"]["baseColorFactor"] = [*(.62 * float(d.expression.split(" else ")[1]) for d in ds), 1]   # MToon は金属の暗さが出ないため、ほかの金に明るさを寄せる; mats[mid[k]]["extensions"]["VRMC_materials_mtoon"]["shadeColorFactor"] = [x * .55 for x in mats[mid[k]]["pbrMetallicRoughness"]["baseColorFactor"][:3]]
    for f in range(1, 97): sc.frame_set(f); w_.append(float(eval(ds[0].expression.split(" if ")[1].split(" else ")[0], dict(x=arm.pose.bones[m_[1]].location[int(m_[2])]))))
    ex["select" + k[-1]] = (k, [float(x) for x in v_], w_)
custom = {k: dict(isBinary=False, materialColorBinds=[dict(material=mid[m], type="color" if m.startswith("TS selection") else "emissionColor", targetValue=[*c, 1])] + ([dict(material=mid[m], type="shadeColor", targetValue=[*(x * .55 for x in c), 1])] if m.startswith("TS selection") else [])) for k, (m, c, _) in ex.items()}
(OUT / f"{MODEL}-lights.json").write_text(json.dumps(dict(model=MODEL, frames=96, fps=24, expressions=list(ex), weights=[[e[2][f] for e in ex.values()] for f in range(96)]), separators=(",", ":")) + "\n", encoding="utf8")
vrm = dict(specVersion="1.0", meta=dict(ref["extensions"]["VRMC_vrm"]["meta"], name=MODEL, version="WIP18-2"), humanoid=dict(humanBones={k: dict(node=J[k]) for k in order}), expressions=dict(custom=custom))
raw.extend(bytes(-len(raw) % 4)); used = sorted({e for m in mats for e in m.get("extensions", {})})
doc = dict(asset=dict(version="2.0", generator="7274IS Armored / Blender"), scene=0, scenes=[dict(nodes=[0] + list(range(len(keys), len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, skins=[skin], animations=anims, extensionsUsed=["VRMC_vrm"] + used, extensions=dict(VRMC_vrm=vrm), accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(raw))])
j = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
f = OUT / f"{MODEL}-WIP.vrm"; f.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(j) + len(raw), len(j), b"JSON") + j + struct.pack("<I4s", len(raw), b"BIN\0") + raw)
allv = np.concatenate(list(P.values())); print("VRM", f.name, round(f.stat().st_size / 1e6, 1), "MB bones", len(keys), "mats", list(mid), "tri", sum(acc[p["indices"]]["count"] for m in meshes for p in m["primitives"]) // 3, "size mm", (allv.max(0) - allv.min(0)).round())
print("HOST", {h: [b for b in bones if PAR[b] == h][:40] for h in dict.fromkeys(PAR[b] for b in bones)})
