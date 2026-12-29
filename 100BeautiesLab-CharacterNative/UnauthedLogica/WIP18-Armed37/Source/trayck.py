"""コアを軽くする前後のVRMを、出し入れの途中の姿勢で描き、画素を比べる。元のファイルは読むだけ。
blender -b --factory-startup -P trayck.py -- <前.vrm> <後.vrm>"""
import os, gpu, sys, json, math, struct, time, numpy as np
from mathutils import Matrix as M, Vector as V, Quaternion as Q
from gpu_extras.batch import batch_for_shader
f0, f1 = sys.argv[sys.argv.index("--") + 1:][:2]; t0 = time.time(); DT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16); PX = 1024
class G:
    def __init__(s, f):
        b = open(f, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; s.g = json.loads(b[20:20 + n]); s.b = b[28 + n:]; g = s.g; s.par = {c: i for i, x in enumerate(g["nodes"]) for c in x.get("children", [])}
        s.X, s.N, s.J, s.W, s.D, s.C = [], [], [], [], [], []
        for x in g["nodes"]:
            if "mesh" not in x: continue
            sk = g["skins"][x["skin"]]; jt = np.array(sk["joints"])
            for p in g["meshes"][x["mesh"]]["primitives"]:
                i = s.rd(p["indices"]).ravel(); a = p["attributes"]; s.X.append(s.rd(a["POSITION"])[i]); s.N.append(s.rd(a["NORMAL"])[i]); s.J.append(jt[s.rd(a["JOINTS_0"])[i].astype(int)]); s.W.append(s.rd(a["WEIGHTS_0"])[i])
                m = p["material"]; s.D.append(np.full(len(i) // 3, g["materials"][m].get("doubleSided", False))); s.C.append(np.full(len(i), (m * 37 % 251 + 1) / 255, "f4"))
        s.X, s.N, s.J, s.W, s.D, s.C = (np.concatenate(q) for q in (s.X, s.N, s.J, s.W, s.D, s.C)); s.ib = {}
        for sk in g["skins"]:
            for j, m in zip(sk["joints"], s.rd(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)): s.ib[j] = m.astype(float)
        a = next(a for a in g["animations"] if a["name"] in (os.environ.get("CLIP") or "CoreTray tray").split()); s.ch = [(c["target"]["node"], c["target"]["path"], s.rd(a["samplers"][c["sampler"]]["input"]).ravel(), s.rd(a["samplers"][c["sampler"]]["output"])) for c in a["channels"]]; s.end = max(c[2][-1] for c in s.ch)
    def rd(s, i):
        a = s.g["accessors"][i]; v = s.g["bufferViews"][a["bufferView"]]; d = np.dtype(DT[a["componentType"]]); w = NC[a["type"]]; return np.frombuffer(s.b, d, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], w)
    def pose(s, t):
        L = [dict(translation=n.get("translation", [0, 0, 0]), rotation=n.get("rotation", [0, 0, 0, 1]), scale=n.get("scale", [1, 1, 1])) for n in s.g["nodes"]]
        for n, p, k, v in s.ch: L[n][p] = v[int(np.argmin(abs(k - t)))]
        W = {}
        def w(i):
            if i not in W: r = L[i]["rotation"]; m = np.array(M.LocRotScale(V(map(float, L[i]["translation"])), Q((float(r[3]), *map(float, r[:3]))), V(map(float, L[i]["scale"])))); W[i] = w(s.par[i]) @ m if i in s.par else m
            return W[i]
        T = np.zeros((len(s.g["nodes"]), 4, 4)); 
        for j in s.ib: T[j] = w(j) @ s.ib[j]
        X = np.zeros((len(s.X), 3)); N = np.zeros_like(X)
        for k in range(4):
            q = s.W[:, k] > 0
            if q.any(): m = T[s.J[q, k]]; u = s.W[q, k, None]; X[q] += u * (np.einsum("nij,nj->ni", m[:, :3, :3], s.X[q]) + m[:, :3, 3]); N[q] += u * np.einsum("nij,nj->ni", m[:, :3, :3], s.N[q])
        return X.astype("f4"), N.astype("f4")
gpu.init(); nf = gpu.types.GPUStageInterfaceInfo("vs"); nf.smooth("VEC4", "k"); I = gpu.types.GPUShaderCreateInfo(); I.push_constant("MAT4", "mvp"); I.vertex_in(0, "VEC3", "pos"); I.vertex_in(1, "VEC4", "id"); I.vertex_out(nf); I.fragment_out(0, "VEC4", "col")
I.vertex_source("void main(){k=id;gl_Position=mvp*vec4(pos,1.0);}"); I.fragment_source("void main(){col=vec4(normalize(k.xyz)*0.5+0.5,k.w);}"); S = gpu.shader.create_from_info(I); off = gpu.types.GPUOffScreen(PX, PX, format="RGBA8"); buf = gpu.types.Buffer("UBYTE", PX * PX * 4)
def batches(g, t):
    X, N = g.pose(t); o = []
    for c, s in (("NONE", g.D), ("BACK", ~g.D)):
        q = np.repeat(s, 3)
        if q.any(): o.append((c, batch_for_shader(S, "TRIS", dict(pos=X[q], id=np.column_stack([N[q], g.C[q]]).astype("f4")))))
    return o, X
def look(B, m):
    with off.bind():
        fb = gpu.state.active_framebuffer_get(); fb.clear(color=(0, 0, 0, 0), depth=1.); gpu.state.depth_test_set("LESS"); gpu.state.depth_mask_set(True); S.bind(); S.uniform_float("mvp", m)
        for c, b in B: gpu.state.face_culling_set(c); b.draw(S)
        fb.read_color(0, 0, PX, PX, 4, 0, "UBYTE", data=buf)
    return np.array(buf, np.uint8, copy=True).reshape(PX, PX, 4).astype(int)
a, b = G(f0), G(f1); core = np.zeros(len(a.X), bool); cn = [i for i, n in enumerate(a.g["nodes"]) if n.get("name", "").split("_")[-1] == "Core" or n.get("name", "").endswith("Core_1") or n.get("name") == "Core"]; worst = [0, 0, 0]; tot = 0; views = 0; shown = 0
for fr in ([1 + round(i * a.end * 24 / 12) for i in range(13)] if os.environ.get("CLIP") else (1, 25, 33, 45, 57, 69, 81, 93, 103, 121, 137, 153, 169)):
    t = (fr - 1) / 24; A, X = batches(a, t); B, _ = batches(b, t); lo, hi = X.min(0), X.max(0); C = V(((lo + hi) / 2).tolist()); r = float(np.linalg.norm(X - np.array(C), axis=1).max()) * 1.01; o = M(((1 / r, 0, 0, 0), (0, 1 / r, 0, 0), (0, 0, -1 / (2 * r), 0), (0, 0, 0, 1)))
    for az in range(15, 360, 30):
        for el in (-12, 20, 50):
            d = V((math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el)), math.cos(math.radians(el)) * math.cos(math.radians(az)))); m = o @ (M.Translation(C) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()).inverted(); p, q = look(A, m), look(B, m)
            n = int((abs(p - q).max(2) > 8).sum()); tot += n; views += 1
            if n > worst[0]: worst = [n, fr, az, el]
            shown = max(shown, int((p[..., 3] > 0).sum()))
assert shown > 20000 and len(a.X) > len(b.X)
print("TRAY", f0.replace("\\", "/").split("/")[-1][:14], "tri", len(a.X) // 3, "->", len(b.X) // 3, "worst", worst, "total", tot, "views", views, "drawn px", shown, "sec", round(time.time() - t0))
