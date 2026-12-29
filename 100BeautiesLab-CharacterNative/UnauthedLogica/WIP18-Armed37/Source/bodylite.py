"""武装姿VRMのコア以外から、「同じ骨の部品だけを取り出しても外から見えない」三角形を除く。骨ごとに単独で判定するので、どう動かしても中は現れない。
作り方と書き出しは corelite.py と同じ（そこから作った）。元のファイルは読むだけ。
blender -b --factory-startup -P bodylite.py -- <入力.vrm> <出力.vrm> [判定の向きの数]"""
import gpu, sys, json, math, struct, time, numpy as np
from mathutils import Matrix as M, Vector as V
from gpu_extras.batch import batch_for_shader
src, dst, *k_ = sys.argv[sys.argv.index("--") + 1:]; NV = int(k_[0]) if k_ else 640; PX = 2048; t0 = time.time()
raw = open(src, "rb").read(); assert raw[:4] == b"glTF"; n = struct.unpack_from("<I", raw, 12)[0]; G = json.loads(raw[20:20 + n]); BIN = raw[28 + n:28 + n + struct.unpack_from("<I", raw, 20 + n)[0]]
A, BV = G["accessors"], G["bufferViews"]; DT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def rd(i):
    a = A[i]; b = BV[a["bufferView"]]; assert "byteStride" not in b or b["byteStride"] == NC[a["type"]] * np.dtype(DT[a["componentType"]]).itemsize; assert "sparse" not in a
    return np.frombuffer(BIN, DT[a["componentType"]], a["count"] * NC[a["type"]], b.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], -1)
P = [p for m in G["meshes"] if not m.get("name", "").startswith("Core ") for p in m["primitives"]]; assert P, "core mesh not found"
use = {}                                               # 本体の accessor がほかと共有されていないこと
for m in G["meshes"]:
    for p in m["primitives"]:
        for i in [p["indices"], *p["attributes"].values()]: use[i] = use.get(i, 0) + 1
vw = {}; [vw.__setitem__(a["bufferView"], vw.get(a["bufferView"], 0) + 1) for a in A if "bufferView" in a]
for p in P: assert "targets" not in p and p.get("mode", 4) == 4 and all(use[i] == 1 and vw[A[i]["bufferView"]] == 1 for i in [p["indices"], *p["attributes"].values()])
I_ = [rd(p["indices"]).reshape(-1, 3).astype(np.int64) for p in P]; X_ = [rd(p["attributes"]["POSITION"]) for p in P]; T = np.concatenate([x[i] for x, i in zip(X_, I_)]); DS = np.concatenate([np.full(len(i), G["materials"][p["material"]].get("doubleSided", False)) for p, i in zip(P, I_)])
JT = np.concatenate([rd(p["attributes"]["JOINTS_0"])[i[:, 0], 0] for p, i in zip(P, I_)]); T0, DS0 = T, DS; KEEP = np.zeros(len(T), bool); FIN = [0, 0]; log = []
assert all((rd(p["attributes"]["WEIGHTS_0"])[:, 0] > .999).all() for p in P), "剛体でない"
gpu.init(); nf = gpu.types.GPUStageInterfaceInfo("vs"); nf.flat("FLOAT", "k"); I = gpu.types.GPUShaderCreateInfo(); I.push_constant("MAT4", "mvp"); I.vertex_in(0, "VEC3", "pos"); I.vertex_in(1, "FLOAT", "id"); I.vertex_out(nf); I.fragment_out(0, "VEC4", "col")
I.vertex_source("void main(){k=id;gl_Position=mvp*vec4(pos,1.0);}"); I.fragment_source("void main(){int q=int(k+0.5);col=vec4(float(q&255),float((q>>8)&255),float((q>>16)&255),255.0)/255.0;}"); S = gpu.shader.create_from_info(I)
def batch(q): return [(c, batch_for_shader(S, "TRIS", dict(pos=T[s].reshape(-1, 3), id=np.repeat(np.flatnonzero(s) + 1, 3).astype(np.float32)))) for c, s in (("NONE", q & DS), ("BACK", q & ~DS)) if s.any()]   # 片面の材質は裏を描かない（Unity と同じ見え方）
OFF = {q: (gpu.types.GPUOffScreen(q, q, format="RGBA8"), gpu.types.Buffer("UBYTE", q * q * 4)) for q in (1024, PX)}; ortho = None
def persp(d, s=1.6):                                   # 近くから見た透視
    f = 1 / math.tan(math.asin(1 / s) * 1.02); a, b = r * (s - 1) * .5, r * (s + 1.2); return M(((f, 0, 0, 0), (0, f, 0, 0), (0, 0, -(b + a) / (b - a), -2 * a * b / (b - a)), (0, 0, -1, 0))) @ (M.Translation(C + V(d) * r * s) @ V(d).to_track_quat("Z", "Y").to_matrix().to_4x4()).inverted()
def flat(d): return ortho @ (M.Translation(C) @ V(d).to_track_quat("Z", "Y").to_matrix().to_4x4()).inverted()
def look(B, m, q=PX):
    off, buf = OFF[q]
    with off.bind():
        fb = gpu.state.active_framebuffer_get(); fb.clear(color=(0, 0, 0, 0), depth=1.); gpu.state.depth_test_set("LESS"); gpu.state.depth_mask_set(True); S.bind(); S.uniform_float("mvp", m)
        for c, b in B: gpu.state.face_culling_set(c); b.draw(S)
        fb.read_color(0, 0, q, q, 4, 0, "UBYTE", data=buf)
    return np.array(buf, np.uint8, copy=False).ravel().view("<u4") & 0xFFFFFF
def dirs(k, ph): return [(math.sqrt(1 - z * z) * math.cos(t), math.sqrt(1 - z * z) * math.sin(t), z) for i in range(k) for z, t in [(1 - 2 * (i + .5) / k, i * 2.399963 + ph)]]
def check(ph, k=60):                                   # 判定に使っていない向きで、除く前と画素を比べる
    B = batch(seen[1:]); w = []; new = np.zeros(len(T) + 1, bool)
    for i, d in enumerate(dirs(k, ph)):
        m = persp(d, 1.3) if i % 2 else flat(d); a, b = look(ALL, m, PX1), look(B, m, PX1); q = a != b; w.append(int(q.sum())); new[a[q]] = True
    return max(w), sum(w), int((new & ~seen).sum()), new
PX1, NV = 1024, min(NV, 200)
for j_ in np.unique(JT):
    g_ = np.flatnonzero(JT == j_); T, DS = T0[g_], DS0[g_]
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); C = V(((lo + hi) / 2).tolist()); r = float(np.linalg.norm(T - np.array(C), axis=2).max()) * 1.004
    ortho = M(((1 / r, 0, 0, 0), (0, 1 / r, 0, 0), (0, 0, -1 / (r * 1.2), 0), (0, 0, 0, 1))); ALL = batch(np.ones(len(T), bool)); seen = np.zeros(len(T) + 1, bool)
    for i, d in enumerate(dirs(NV, 0)): seen[look(ALL, flat(d) if i % 3 else persp(d, 1.3 if i % 2 else 2.2), PX1)] = True
    for t in range(4):
        a, b, c, new = check(1.1 + .37 * t, 30); seen |= new
        if t >= 1 and a < 20: break
    KEEP[g_] = seen[1:]; a, b, c, new = check(3.3, 24); FIN = [max(FIN[0], a), FIN[1] + b]; log.append((int(j_), len(T), int(seen[1:].sum()), a))
K = KEEP; data = {}; k = 0
for p, i in zip(P, I_):
    q = K[k:k + len(i)].copy(); k += len(i)
    if not q.any(): q[0] = True                        # 空の網を作らない。平らな面の余分な分割は武装側に無い（374で0枚）ので、まとめる処理は入れていない
    j = i[q]; v, inv = np.unique(j, return_inverse=True); inv = inv.reshape(-1).astype(np.uint32 if len(v) > 65535 else np.uint16)
    a = A[p["indices"]]; a["count"] = len(inv); a["componentType"] = 5125 if inv.dtype == np.uint32 else 5123; data[a["bufferView"]] = inv.tobytes(); a.pop("byteOffset", 0)
    for s, x in p["attributes"].items():
        y = rd(x)[v]; a = A[x]; a["count"] = len(v); a.pop("byteOffset", 0); data[a["bufferView"]] = y.tobytes()
        if "min" in a: a["min"], a["max"] = y.min(0).tolist(), y.max(0).tolist()
out = bytearray()
for i, b in enumerate(BV):
    x = data.get(i) or BIN[b.get("byteOffset", 0):b.get("byteOffset", 0) + b["byteLength"]]; out += b"\0" * (-len(out) % 4); b["byteOffset"] = len(out); b["byteLength"] = len(x); out += x
out += b"\0" * (-len(out) % 4); G["buffers"][0]["byteLength"] = len(out); js = json.dumps(G, ensure_ascii=False, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
open(dst, "wb").write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(js) + len(out), len(js), 0x4E4F534A) + js + struct.pack("<II", len(out), 0x004E4942) + out)
print("LITE", json.dumps(dict(file=src.replace("\\", "/").split("/")[-1], core=len(T), after=int(K.sum()), all=sum(A[p["indices"]]["count"] // 3 for m in G["meshes"] for p in m["primitives"]), mb=[round(len(raw) / 1e6, 1), round((28 + len(js) + len(out)) / 1e6, 1)], bones=len(set(JT)), unused=FIN, sec=round(time.time() - t0))))
