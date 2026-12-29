"""武装姿VRMの格納コアから、外のどこからも見えない三角形だけを除く。コア以外の網・骨・材質・動きは変えない。元のファイルは読むだけ。
blender -b --factory-startup -P corelite.py -- <入力.vrm> <出力.vrm> [判定の向きの数]"""
import gpu, sys, json, math, struct, time, numpy as np
from mathutils import Matrix as M, Vector as V
from gpu_extras.batch import batch_for_shader
src, dst, *k_ = sys.argv[sys.argv.index("--") + 1:]; NV = int(k_[0]) if k_ else 640; PX = 2048; t0 = time.time()
raw = open(src, "rb").read(); assert raw[:4] == b"glTF"; n = struct.unpack_from("<I", raw, 12)[0]; G = json.loads(raw[20:20 + n]); BIN = raw[28 + n:28 + n + struct.unpack_from("<I", raw, 20 + n)[0]]
A, BV = G["accessors"], G["bufferViews"]; DT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def rd(i):
    a = A[i]; b = BV[a["bufferView"]]; assert "byteStride" not in b or b["byteStride"] == NC[a["type"]] * np.dtype(DT[a["componentType"]]).itemsize; assert "sparse" not in a
    return np.frombuffer(BIN, DT[a["componentType"]], a["count"] * NC[a["type"]], b.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], -1)
P = [p for m in G["meshes"] if m.get("name", "").startswith("Core ") for p in m["primitives"]]; assert P, "core mesh not found"
use = {}                                               # コアの accessor がほかと共有されていないこと
for m in G["meshes"]:
    for p in m["primitives"]:
        for i in [p["indices"], *p["attributes"].values()]: use[i] = use.get(i, 0) + 1
vw = {}; [vw.__setitem__(a["bufferView"], vw.get(a["bufferView"], 0) + 1) for a in A if "bufferView" in a]
for p in P: assert "targets" not in p and p.get("mode", 4) == 4 and all(use[i] == 1 and vw[A[i]["bufferView"]] == 1 for i in [p["indices"], *p["attributes"].values()])
I_ = [rd(p["indices"]).reshape(-1, 3).astype(np.int64) for p in P]; X_ = [rd(p["attributes"]["POSITION"]) for p in P]; T = np.concatenate([x[i] for x, i in zip(X_, I_)]); DS = np.concatenate([np.full(len(i), G["materials"][p["material"]].get("doubleSided", False)) for p, i in zip(P, I_)])
lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); C = V(((lo + hi) / 2).tolist()); r = float(np.linalg.norm(T - np.array(C), axis=2).max()) * 1.004
gpu.init(); nf = gpu.types.GPUStageInterfaceInfo("vs"); nf.flat("FLOAT", "k"); I = gpu.types.GPUShaderCreateInfo(); I.push_constant("MAT4", "mvp"); I.vertex_in(0, "VEC3", "pos"); I.vertex_in(1, "FLOAT", "id"); I.vertex_out(nf); I.fragment_out(0, "VEC4", "col")
I.vertex_source("void main(){k=id;gl_Position=mvp*vec4(pos,1.0);}"); I.fragment_source("void main(){int q=int(k+0.5);col=vec4(float(q&255),float((q>>8)&255),float((q>>16)&255),255.0)/255.0;}"); S = gpu.shader.create_from_info(I)
def batch(q): return [(c, batch_for_shader(S, "TRIS", dict(pos=T[s].reshape(-1, 3), id=np.repeat(np.flatnonzero(s) + 1, 3).astype(np.float32)))) for c, s in (("NONE", q & DS), ("BACK", q & ~DS)) if s.any()]   # 片面の材質は裏を描かない（Unity と同じ見え方）
OFF = {q: (gpu.types.GPUOffScreen(q, q, format="RGBA8"), gpu.types.Buffer("UBYTE", q * q * 4)) for q in (1024, PX)}; ortho = M(((1 / r, 0, 0, 0), (0, 1 / r, 0, 0), (0, 0, -1 / (r * 1.2), 0), (0, 0, 0, 1)))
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
ALL = batch(np.ones(len(T), bool)); seen = np.zeros(len(T) + 1, bool)
for k_, q_, h_ in ((NV, PX, 0), (NV * 7, 1024, .6)):    # 細かい画素で広く、粗い画素で向きを密に
    for i, d in enumerate(dirs(k_, h_)): seen[look(ALL, flat(d) if i % 3 else persp(d, 1.3 if i % 2 else 2.2), q_)] = True
def check(ph, k=60):                                   # 判定に使っていない向きで、除く前と画素を比べる
    B = batch(seen[1:]); w = []; new = np.zeros(len(T) + 1, bool)
    for i, d in enumerate(dirs(k, ph)):
        m = persp(d, 1.3) if i % 2 else flat(d); a, b = look(ALL, m), look(B, m); q = a != b; w.append(int(q.sum())); new[a[q]] = True
    return max(w), sum(w), int((new & ~seen).sum()), new
log = []
for t in range(6):                                     # 見えた面は戻し、別の向きで確かめ直す
    a, b, c, new = check(1.1 + .37 * t); log.append((a, b, c)); seen |= new
    if t >= 2 and a < 40: break
fin = check(3.3, 90)[:3]; K = seen[1:]; data = {}; k = 0
for p, i in zip(P, I_):
    q = K[k:k + len(i)].copy(); k += len(i)
    if not q.any(): q[0] = True                        # 空の網を作らない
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
print("LITE", json.dumps(dict(file=src.replace("\\", "/").split("/")[-1], core=len(T), after=int(K.sum()), all=sum(A[p["indices"]]["count"] // 3 for m in G["meshes"] for p in m["primitives"]), mb=[round(len(raw) / 1e6, 1), round((28 + len(js) + len(out)) / 1e6, 1)], loops=log, unused90=fin, r=round(r / 1.004 * 1000, 1), single=round(float((~DS).mean()), 2), sec=round(time.time() - t0))))
