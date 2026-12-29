"""骨組みの箱。全88コマでほかの部品が一度も通らない空間を GPU で求め、装甲の裏へ大きな箱から順に詰める。
機構は変えない。箱は必ず同じ骨の部品に触れている (宙に浮かない)。"""
import gpu, numpy as np
from kit import *
C, N = 6., 58; LO = -N * C / 2; F_ = 2                 # 箱の升 6mm、一辺 348mm。空間を調べる升はその半分 (3mm)
c_, n_ = C / F_, N * F_
SRC = """
void main() {
  uint i = gl_GlobalInvocationID.x, f = gl_GlobalInvocationID.y; if (i >= uint(cnt)) return;
  vec4 p = pt[i]; uint b = uint(p.w); if (b == uint(me)) return;
  uint k = (f * uint(nb) + b) * 3u; vec4 q = vec4(p.xyz, 1); vec3 r = vec3(dot(mt[k], q), dot(mt[k+1u], q), dot(mt[k+2u], q));
  ivec3 g = ivec3(floor((r - vec3(org)) / cell)); if (any(lessThan(g, ivec3(0))) || any(greaterThanEqual(g, ivec3(num)))) return;
  grid[(g.x * num + g.y) * num + g.z] = 1u; }
"""
def samples(o, s=2.4):                                  # 面の上の点。間隔は升より細かい
    o.data.calc_loop_triangles(); v = np.array([q.co[:] for q in o.data.vertices]); t = v[np.array([q.vertices[:] for q in o.data.loop_triangles])]
    k = np.ceil(np.maximum.reduce([np.linalg.norm(t[:, i] - t[:, i - 1], axis=1) for i in range(3)]) / s).astype(int).clip(1); out = []
    for n in np.unique(k):
        w = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n; out.append(np.einsum("wk,tkc->twc", w, t[k == n]).reshape(-1, 3))
    return np.unique(np.round(np.concatenate(out) / .75), axis=0) * .75
def occupied(un, bones, pts):                          # pts=測り終えた部品の控え。増えた分だけ測る
    gpu.init(); bs = list(un.bones); ix = {b: i for i, b in enumerate(bs)}
    for o in un.parts:
        if o not in pts: pts[o] = samples(o)
    A = np.concatenate([np.c_[p, np.full(len(p), ix[o["bone"]])] for o, p in pts.items()]).astype(np.float32); D = [un.D((f - 1) / 87) for f in range(1, 89)]
    M_ = np.array([[np.array(d[b]) for b in bs] for d in D]); B = lambda k, a: gpu.types.GPUStorageBuf(gpu.types.Buffer(k, a.size, a.ravel()))
    s = gpu.types.GPUShaderCreateInfo(); s.local_group_size(64)
    for t, n in (("INT", "cnt"), ("INT", "nb"), ("INT", "me"), ("INT", "num"), ("FLOAT", "org"), ("FLOAT", "cell")): s.push_constant(t, n)
    for i, (t, n) in enumerate((("vec4", "pt"), ("vec4", "mt"), ("uint", "grid"))): s.storage_buf(i, t, n + "[]", qualifiers={"READ", "WRITE"} if n == "grid" else {"READ"})
    s.compute_source(SRC); sh = gpu.shader.create_from_info(s); pb = B("FLOAT", A); out = {}
    for b in bones:
        R_ = (np.linalg.inv(M_[:, ix[b]])[:, None] @ M_)[:, :, :3].astype(np.float32); g = B("UINT", np.zeros(n_ ** 3, np.uint32)); mb = B("FLOAT", R_); sh.bind()
        for n, q in (("pt", pb), ("mt", mb), ("grid", g)): sh.storage_block(n, q)
        for n, q in (("cnt", len(A)), ("nb", len(bs)), ("me", ix[b]), ("num", n_)): sh.uniform_int(n, q)
        sh.uniform_float("org", LO); sh.uniform_float("cell", c_); gpu.compute.dispatch(sh, (len(A) + 63) // 64, 88, 1)
        out[b] = np.array(g.read(), np.uint8).ravel().view(np.uint32).reshape(n_, n_, n_) > 0
    return out
def deepen(un, pts, cap=46., skip=("Head", "Ear", "Lamp")):
    """装甲の板を箱にする。縁の内側から球の中心へ向けて側面を立てる。深さは、誰も通らない所まで"""
    import detail; log = {}
    for o in [o for o in un.parts if "patch" in o and "tf" not in o and "thin" not in o and o["patch_t"] >= 6.5 and not o.name.startswith(skip)]:
        P, c, x, y = META[o["patch"]]; P = [V(p) for p in P]; pl = detail.sphere_place(c, x, y); t = o["patch_t"]; oc = occupied(un, [o["bone"]], pts)[o["bone"]]
        def ray(q, d=3., cap=cap):                     # 点 q から奥へ、誰も通らない深さ
            while d < cap:
                g = (pl(q.x, q.y)[0] - pl(q.x, q.y)[1] * (d + c_) - V((LO,) * 3)) / c_
                if oc[tuple(max(0, min(n_ - 1, int(v))) for v in g)]: break
                d += 1.5
            return d - 1.5
        raw = {}                                       # 裏ぶた：縁より 5mm 控えた、段のある濃い面
        def lid(q, h=5.):
            i, j = round(q.x / h), round(q.y / h); k = [(i + a, j + b) for a in range(-2, 3) for b in range(-2, 3) if a * a + b * b < 6]
            for e in k:
                if e not in raw: raw[e] = ray(V((e[0] * h, e[1] * h)), cap=39.)
            d = min(raw[e] for e in k); return max([l for l in (t + 1, 14., 22., 32.) if l <= d] or [t - 1.])
        K = detail.safe(P, 9.5)
        if K:
            place = lambda x_, y_: (lambda p, d: (p[0] - p[1] * (t - 2), p[1] * -(d - t + 2)))(pl(x_, y_), lid(V((x_, y_))))
            un.add(o.name + " lid", detail.slab([K], place, 0, 1, step=5), "joint" if o.data.materials[0].name == "ivory" else "dark", o["bone"], 25)
        A, B, m = inset(P, 3.2), inset(P, 8.), len(P); dep = []
        for a, b in zip(A, B):
            d = 3.
            while d < cap:
                g = [((q[0] + q[1] * -(d + c_) - V((LO,) * 3)) / c_) for q in (pl(*(a.lerp(b, k))) for k in (-.15, .3, .7, 1.15))]
                if any(oc[tuple(max(0, min(n_ - 1, int(v))) for v in q)] for q in g): break
                d += 1.5
            dep.append(d - 1.5)
        s = np.cumsum([0] + [(P[i] - P[i - 1]).length for i in range(1, m)]); L = s[-1] + (P[0] - P[-1]).length; w = 9.
        near_ = [[j for j in range(m) if min(abs(s[i] - s[j]), L - abs(s[i] - s[j])) <= w] for i in range(m)]
        dep = [min(dep[j] for j in q) for q in near_]; dep = [max(3., float(np.mean([dep[j] for j in q]))) for q in near_]      # 狭めてから、ならす (元の深さを超えない)
        bm = bmesh.new(); at = lambda q, h: (lambda r: r[0] - r[1] * h)(pl(q.x, q.y)); R4 = [[bm.verts.new(at(q, h)) for q, h in ((a, 2.), (a, d), (b, d), (b, 2.))] for a, b, d in zip(A, B, dep)]
        ok = [d > t + 1.5 for d in dep]                # 深さの取れない区間には立てない
        if sum(ok) < 3: bm.free(); continue
        for i in range(m):
            if ok[i] and not ok[i - 1] and ok[(i + 1) % m]: bm.faces.new(R4[i])
            if ok[i] and not ok[(i + 1) % m] and ok[i - 1]: bm.faces.new(R4[i][::-1])
            if not (ok[i] and ok[(i + 1) % m]): continue
            for k in range(4): bm.faces.new((R4[i][k], R4[i][(k + 1) % 4], R4[(i + 1) % m][(k + 1) % 4], R4[(i + 1) % m][k]))
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); un.add(o.name + " side", bm, o.data.materials[0].name, o["bone"], 30); log[o.name] = (round(min(dep)), round(max(dep)))
    print("deepen", log)
def biggest(free, touch, least):                       # 空きの中で、いちばん体積の大きい直方体を伸ばして探す
    S = np.zeros((N + 1,) * 3, int); S[1:, 1:, 1:] = (~free).cumsum(0).cumsum(1).cumsum(2)
    T = np.zeros((N + 1,) * 3, int); T[1:, 1:, 1:] = touch.cumsum(0).cumsum(1).cumsum(2)
    def cnt(Q, a, b): x, y, z = a; u, v, w = b; return Q[u, v, w] - Q[x, v, w] - Q[u, y, w] - Q[u, v, z] + Q[x, y, w] + Q[x, v, z] + Q[u, y, z] - Q[x, y, z]
    G = np.arange(1, N, 3); seeds = [s for s in np.array(np.meshgrid(G, G, G)).reshape(3, -1).T if free[tuple(s)]]; best = (0, None)
    for s in seeds:
        for od in ((0, 1, 2), (2, 1, 0), (1, 0, 2)):
            a, b = list(s), [q + 1 for q in s]; go = True
            while go:
                go = False
                for i in od:
                    for e, d in ((a, -1), (b, 1)):
                        e[i] += d
                        if 0 <= e[i] <= N and cnt(S, a, b) == 0: go = True
                        else: e[i] -= d
            d = [q - p for p, q in zip(a, b)]; v = d[0] * d[1] * d[2] * (min(d) / max(d)) ** .3
            if min(d) >= least and v > best[0] and cnt(T, a, b) >= 4: best = (v, (tuple(a), tuple(b)))
    return best[1]
def fill(un, most=5, least=3):
    bones = sorted({o["bone"] for o in un.parts if "patch" in o and o["bone"] != "head"} | {"chest", "hips"}); pts = {}; deepen(un, pts); occ = {b: g.reshape(N, F_, N, F_, N, F_).any((1, 3, 5)) for b, g in occupied(un, bones, pts).items()}; done = set()
    x, y, z = np.meshgrid(*[LO + C * (np.arange(N) + .5)] * 3, indexing="ij"); ball = np.sqrt((abs(x) + C / 2) ** 2 + (abs(y) + C / 2) ** 2 + (abs(z) + C / 2) ** 2) < 168
    bones = [b for b in bones if b in ("chest", "hips")]        # 手足は裏ぶたで足りる
    take = {}                                          # 先に置いた箱も、後の骨から見れば障害物になる
    for b in sorted(bones, key=lambda b: (b not in ("chest", "hips"), b)):
        if b in done: continue
        m = b.replace("left", "right") if "left" in b else b.replace("right", "left") if "right" in b else b; done |= {b, m}
        if m not in occ: m = b
        free = ball & ~occ[b] & ~occ[m][::-1]; own = np.zeros((N,) * 3, bool)
        for o, p in pts.items():
            if o["bone"] == b: g = np.floor((p - LO) / C).astype(int); g = g[((g >= 0) & (g < N)).all(1)]; own[tuple(g.T)] = True
        for i in range(most):
            r = biggest(free, own, least)
            if r is None: break
            a, e = r; free[tuple(slice(p, q) for p, q in zip(a, e))] = False; own[tuple(slice(max(p - 1, 0), q + 1) for p, q in zip(a, e))] = True
            c = [LO + C * (p + q) / 2 for p, q in zip(a, e)]; d = [C * (q - p) - 2.4 for p, q in zip(a, e)]; bv = min(5, min(d) * .16)
            for w, j in ((b, 1),) if m == b and abs(c[0]) < 1 else ((b, 1), (m, -1)): take.setdefault(w, []).append((i, (c[0] * j, c[1], c[2]), d, bv))
    P = {f: un.D((f - 1) / 87) for f in range(1, 89)}; import gclash; new = {}
    for w, L in take.items():
        for k, (i, c, d, bv) in enumerate(L): un.add(f"Frame {w} {k}", box(c, d, bv), "dark" if i % 2 == 0 else "joint", w); new[un.parts[-1]] = d
    while True:                                        # 残った当たりは小さい箱から外す
        hit = gclash.clash(un, P, range(1, 89), set(new)) | gclash.clash(type("U", (), dict(parts=list(new), links=set())), P, range(1, 89)); by = {o.name: o for o in new}
        if not hit: break
        for a, b in hit:
            L = [by[n] for n in (a, b) if n in by and by[n] in new]
            if L: o = min(L, key=lambda o: np.prod(new[o])); un.parts.remove(o); del new[o]
    for o in [o for o in bpy.data.objects if o.name.startswith("Frame ") and o not in un.parts]: bpy.data.objects.remove(o)
    print("frame", {o.name[6:]: [round(q) for q in d] for o, d in new.items()}); return un
