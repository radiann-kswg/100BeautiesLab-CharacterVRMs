"""ディテールアップ。組み上がった機体へ後から掛ける (機構・骨・動きは変えない)。
・球面の装甲：縁の内側に分割線の溝、角に沈めたねじ
・表面へ貼った表示：装甲を彫り、底に黒い面を敷き、灯や歯を立体で並べる
すべて元の面より内側に作るので、コアの半径と部品の当たりは変わらない。"""
import kit
from kit import *

def loops(bm):                                         # 平らな面の外周 (反時計回り)
    nx = {}; bm.normal_update(); up_ = {f for f in bm.faces if f.normal.z > .5} or {f for f in bm.faces if f.normal.z < -.5}
    for f in up_:
        s = 1 if f.normal.z >= 0 else -1; vs = list(f.verts)[::s]
        for a, b in zip(vs, vs[1:] + vs[:1]):
            e = bm.edges.get((a, b))
            if sum(g in up_ for g in e.link_faces) == 1: nx[a] = b
    out = []
    while nx:
        a, b = nx.popitem(); L = [a]
        while b in nx: L.append(b); b = nx.pop(b)
        out.append([V((v.co.x, v.co.y)) for v in L])
    return out
def thin(P, d=.4):                                     # 詰まりすぎた点を間引く
    out = [P[0]]
    for p in P[1:]:
        if (p - out[-1]).length > d: out.append(p)
    return out[:-1] if (out[-1] - out[0]).length <= d else out
def area(P): return sum(a.x * b.y - a.y * b.x for a, b in zip(P, P[1:] + P[:1])) / 2
def slab(rings, place, h0, h1, b=0, step=6.):          # rings=[外周, 穴…]。面に沿った板。place(x, y)->(点, 法線)、h は面からの高さ
    rings = [dense(r, step) for r in rings]; A = [q for r in rings for q in r]; fs_, k = [], 0
    for r in rings: fs_.append(list(range(k, k + len(r)))); k += len(r)
    lo = [min(q[i] for q in A) for i in (0, 1)]; hi = [max(q[i] for q in A) for i in (0, 1)]; E = [(p, q) for r in rings for p, q in zip(r, r[1:] + r[:1])]
    def ok(p):
        c = False; m = 1e9
        for a, e in E:
            if (a.y > p.y) != (e.y > p.y) and p.x < (e.x - a.x) * (p.y - a.y) / (e.y - a.y) + a.x: c = not c
            g = e - a; s = max(0, min(1, (p - a).dot(g) / max(g.length_squared, 1e-12))); m = min(m, (a + g * s - p).length)
        return c and m > step * .5
    G = [p for i in range(int((hi[0] - lo[0]) / step) + 1) for j in range(int((hi[1] - lo[1]) / step) + 1) if ok(p := V((lo[0] + (i + .5) * step, lo[1] + (j + .5) * step)))]
    vs, _, fs, *_ = delaunay_2d_cdt([V(q) for q in A] + G, [(r[i], r[(i + 1) % len(r)]) for r in fs_ for i in range(len(r))], [], 0, 1e-5)
    def inside(f):
        c = sum((vs[i] for i in f), V((0, 0))) / len(f); o = False
        for a, e in E:
            if (a.y > c.y) != (e.y > c.y) and c.x < (e.x - a.x) * (c.y - a.y) / (e.y - a.y) + a.x: o = not o
        return o
    bm = bmesh.new(); at = lambda q, h: (lambda r: r[0] + r[1] * h)(place(q.x, q.y)); T = [bm.verts.new(at(q, h1)) for q in vs]; B = [bm.verts.new(at(q, h0)) for q in vs]; rim = []
    for f in fs:
        if inside(f): t = bm.faces.new([T[i] for i in f]); bm.faces.new([B[i] for i in reversed(f)])
    n = {}
    for f in fs:
        if inside(f):
            for a, c in zip(f, f[1:] + f[:1]): n[(a, c)] = 1
    for a, c in n:
        if (c, a) not in n: bm.faces.new((T[c], T[a], B[a], B[c])); rim.append((T[a], T[c]))
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if b: bmesh.ops.bevel(bm, geom=[bm.edges.get(e) for e in rim], offset=b, segments=1, affect="EDGES")
    return bm
def disc(r, x=0, y=0, n=16): return [V((x + r * cos(2 * math.pi * i / n), y + r * sin(2 * math.pi * i / n))) for i in range(n)]

def sphere_place(c, x, y):                             # kit.patch の平面座標 -> 球面
    def f(u, v):
        a = math.hypot(u, v) / R; q = c if a < 1e-9 else c * cos(a) + (x * u + y * v) / (a * R) * sin(a); return q * R, q
    return f
def safe(P, d):                                        # 内側へ寄せた輪郭。潰れるときは None
    Q = thin(inset(P, d), .8)
    if len(Q) < 6 or area(Q) < 1500: return None
    n = len(Q)
    for i in range(n):                                 # 自分と交わっていないか
        a, b = Q[i], Q[(i + 1) % n]
        for j in range(i + 2, n):
            if (j + 1) % n == i: continue
            c, e = Q[j], Q[(j + 1) % n]; k = lambda p, q, r: (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x)
            if k(a, b, c) * k(a, b, e) < 0 and k(c, e, a) * k(c, e, b) < 0: return None
    return Q
def corners(P, n=4):                                   # 曲がりの大きい角
    m = len(P); w = 4; A = sorted(((math.pi - abs(((P[i - w] - P[i]).angle(P[(i + w) % m] - P[i]))), i) for i in range(m)), reverse=True); out = []
    for a, i in A:
        if a < .75 or len(out) == n: break
        if all(min((i - j) % m, (j - i) % m) > w for j in out): out.append(i)
    return out

def apply(un, line=7., bolts=True, skip=()):
    """un.parts を書き換える。skip=分割線を入れない部品名の頭"""
    H = bpy.data.objects; cutters, new, gone = {}, [], []
    shells = [o for o in un.parts if "patch" in o]; flats = [o for o in un.parts if "flat" in o and o.data.materials[0].name != "ink"]
    for o in shells: cutters[o] = []
    tree = {o: BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in shells}
    # ---- 貼った表示を、彫りと立体へ
    bed = [o for o in flats if o.data.materials[0].name == "dark"]
    for o in bed + [o for o in flats if o not in bed]:
        L_, place, lift = META[o["flat"]]; mk = o.data.materials[0].name; host = [s for s in shells if s["bone"] == o["bone"]]
        for P in L_:
            P = thin(P, .3)
            if len(P) < 3: continue
            if area(P) < 0: P.reverse()
            c = sum(P, V((0, 0))) / len(P); on = None
            for s in host:                             # どの装甲の上か：輪郭の点の下にある物を選ぶ
                hit = [tree[s].find_nearest(place(p.x, p.y)[0], 1.5)[0] is not None for p in P[::max(1, len(P) // 12)]]
                if sum(hit) > len(hit) * .6: on = s; break
            if on is None: new.append(None); continue
            deep = 4.2 if on["patch_t"] >= 6.5 else 2.2; under = next((b for b in bed if b is not o and b["bone"] == o["bone"] and lift > META[b["flat"]][2] and any(inside2(c, q) for q in META[b["flat"]][0]) and META[b["flat"]][1](c.x, c.y)[0].length and (META[b["flat"]][1](c.x, c.y)[0] - place(c.x, c.y)[0]).length < 2), None)
            if mk == "dark": cutters[on].append(slab([inset(P, -.2)], place, -deep, 4)); new.append((o, slab([inset(P, .25)], place, -deep + .1, -deep + .9), "black"))
            else:
                if under is None:                      # 窓が無い灯は、一段彫った溝へ収める
                    W = inset(P, -1.3); cutters[on].append(slab([W], place, -deep, 4)); new.append((o, slab([inset(W, .2)], place, -deep + .1, -deep + .7), "black"))
                hx = min(max(p[i] for p in P) - min(p[i] for p in P) for i in (0, 1)); new.append((o, slab([P], place, -deep + .8, -.5, min(.8, hx * .12)), mk))
        gone.append(o)
    # ---- 分割線の溝とねじ
    for o in shells:
        P, c, x, y = META[o["patch"]]; mk = o.data.materials[0].name
        if any(o.name.startswith(s) for s in skip) or o["patch_t"] < 3.5: continue
        w = min(max(p[i] for p in P) - min(p[i] for p in P) for i in (0, 1)); place = sphere_place(c, x, y); T = o.get("tf")
        if T is not None: T = M([T[i * 4:i * 4 + 4] for i in range(4)]); pl = place; place = lambda u, v, pl=pl, T=T: (lambda q: (T @ q[0], T.to_3x3() @ q[1]))(pl(u, v))
        clear = lambda q, r: all(not near(place(q.x, q.y)[0], f, r) for f in flats)
        if w > 34:
            a, b = safe(P, line), safe(P, line + 1.5)
            if a and b and all(clear(q, 2.5) for q in a[::3]): cutters[o].append(slab([a, b], place, -1.4, 4, step=5))
        if bolts and w > 52 and "plainface" not in o:
            for i in corners(P):
                q = safe_in(P, i, 15.5)
                if q is None or not clear(q, 8): continue
                D = lambda r: [q + d for d in disc(r)]; cutters[o].append(slab([D(4.6)], place, -2.6, 4)); hexa = [q + d for d in disc(1.7, n=6)]
                new.append((o, slab([D(4.1), hexa], place, -2.5, -.6, .4), "steel"))
    for o, tools in cutters.items():
        if not tools: continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm = cut(bm, *tools); old = o.data; me = bpy.data.meshes.new(old.name); bm.to_mesh(me); bm.free(); me.materials.append(old.materials[0]); me.shade_smooth(); me.set_sharp_from_angle(angle=rad(30)); o.data = me
    k = {}
    for e in new:
        if e is None: continue
        o, bm, m_ = e; k[(o.name, m_)] = k.get((o.name, m_), []) + [bm]; k.setdefault("bone", {})[o.name] = o["bone"]
    names = k.pop("bone", {}); keep = [o for o in gone]
    for o in keep: un.parts.remove(o); o.name = "x " + o.name; bpy.data.objects.remove(o)
    for (nm, m_), bms in k.items(): un.add(nm + {"steel": " bolts", "black": " bed"}.get(m_, " cell"), join(*bms), m_, names[nm], 30)
    print("detail shells", sum(bool(t) for t in cutters.values()), "cells", len(new)); return un
def inside2(p, P):
    c = False
    for a, e in zip(P, P[1:] + P[:1]):
        if (a.y > p.y) != (e.y > p.y) and p.x < (e.x - a.x) * (p.y - a.y) / (e.y - a.y) + a.x: c = not c
    return c
def near(p, o, r):
    L_, place, _ = META[o["flat"]]; return any((place(q.x, q.y)[0] - p).length < r for P in L_ for q in P)
def safe_in(P, i, d):                                  # 角から二等分線に沿って内側へ
    w = 4; m = len(P); a = (P[i - w] - P[i]).normalized() + (P[(i + w) % m] - P[i]).normalized()
    if a.length < .3: return None
    q = P[i] + a.normalized() * d; E = min((q - p).length for p in P); return q if inside2(q, P) and E > 9.5 else None
