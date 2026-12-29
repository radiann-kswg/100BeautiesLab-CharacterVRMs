# 既存の武装姿（82・05・93 など）と同じ密度まで描き込む。rig1.py が dress のあとに呼ぶ。部品の局所座標に固定し、輪郭は変えない
def rich(objs, num):
    global offset, n
    keep, k0 = offset, n; offset = V((0, 0, 0)); n = "trim"; AX = {"x": (1, 2, 0), "y": (0, 2, 1), "z": (0, 1, 2)}; NV = {"x": X, "y": Y, "z": Z}; MK = MARKS.get(num)
    def on(o, fn):
        old = set(col.objects); fn()
        for q in set(col.objects) - old: q.matrix_basis = o.matrix_basis @ q.matrix_basis; ROOT[q] = o
    def pt(c, h, ax, s, u, v, d): a, b, k = AX[ax]; p = [0, 0, 0]; p[a], p[b], p[k] = c[a] + u, c[b] + v, c[k] + s * (h[k] + d); return tuple(p)
    TREE = [None]
    def flat(c, h, ax, s, uv, tol=5):                  # 外から当てて、どの点でも面が輪郭の箱から tol mm 以内にあるか。斜めの面へは貼らない
        a = V((0, 0, 0)); a[AX[ax][2]] = -s
        return all((lambda q: q[0] is not None and q[3] <= 60 + tol)(TREE[0].ray_cast(V(pt(c, h, ax, s, u, v, 60)), a)) for u, v in uv)
    def rect(w, l, u, v): return [(u + x * w * .46, v + y * l * .46) for x, y in ((-1, -.7), (1, -.7), (-1, .7), (1, .7), (0, 0))]
    def bolts(c, h, ax, s, uv, r=6, d=1, m=G): uv = [p for p in uv if flat(c, h, ax, s, [p], 5)]; [cyl("Bolt", pt(c, h, ax, s, u, v, d), r, 6, m, NV[ax], 1) for u, v in uv]
    def octo(c, h, ax, s, w, l, u=0, v=0, t=8, m=A, q=None, b=True, nb=6):          # 角を落とした重ね板。縁に暗い溝、隅にボルト
        if not flat(c, h, ax, s, rect(w, l, u, v)): return
        q = q or min(w, l) * .22
        def ring_(w, l, q, d): return [pt(c, h, ax, s, u + x, v + y, d) for x, y in ((-w / 2 + q, -l / 2), (w / 2 - q, -l / 2), (w / 2, -l / 2 + q), (w / 2, l / 2 - q), (w / 2 - q, l / 2), (-w / 2 + q, l / 2), (-w / 2, l / 2 - q), (-w / 2, -l / 2 + q))]
        def slab(name, w, l, d0, d1, m):
            bm = bmesh.new(); R = [[bm.verts.new(p) for p in ring_(*a)] for a in ((w, l, q, d0), (w, l, q, max(d0 + .5, d1 - 3)), (w - 6, l - 6, q - 1, d1))]
            bm.faces.new(R[0]); bm.faces.new(R[2]); [bm.faces.new((R[i][k], R[i][(k + 1) % 8], R[i + 1][(k + 1) % 8], R[i + 1][k])) for i in (0, 1) for k in range(8)]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); solid(bm, name, (0, 0, 0), m)
        slab("Seam", w + 7, l + 7, -2, 2, D); slab("Shell", w, l, -1, t, m)
        if b: bolts(c, h, ax, s, [(u + x * (w / 2 - q * .55 - 7), v + y * (l / 2 - q * .55 - 7)) for x in sides for y in sides], nb, t - 1.5)
    def vent(c, h, ax, s, w, l, u=0, v=0, k=3):
        if not flat(c, h, ax, s, rect(w, l, u, v)): return
        def sz(a_, b_, d): a, b, e = AX[ax]; r = [0, 0, 0]; r[a], r[b], r[e] = a_, b_, d; return tuple(r)
        octo(c, h, ax, s, w, l, u, v, 4, D, min(w, l) * .2, False); [box("Slat", pt(c, h, ax, s, u, v + l * ((i + .5) / k - .5) * .8, 6), sz(w - 22, l / k * .34, 6), G, 1) for i in range(k)]
    def handle(c, h, ax, s, u, v, L, along=0):         # 吊り手
        if not flat(c, h, ax, s, [(u - L / 2, v), (u + L / 2, v)] if not along else [(u, v - L / 2), (u, v + L / 2)]): return
        a, b, e = AX[ax]; L2 = [(-L / 2, 0), (L / 2, 0)] if not along else [(0, -L / 2), (0, L / 2)]
        for x, y in L2: r = [12, 12, 12]; r[e] = 22; box("Grip foot", pt(c, h, ax, s, u + x, v + y, 10), tuple(r), D, 2)
        r = [9, 9, 9]; r[b if along else a] = L + 12; box("Grip", pt(c, h, ax, s, u, v, 22), tuple(r), G, 3)
    def piston(c, h, ax, s, u, v0, v1, r=12, d=17):    # 押し引きの筒。白い外筒、金の襟、鋼の棒
        if not flat(c, h, ax, s, [(u, v0), (u, v1)]): return
        a, b, e = AX[ax]; vm = v0 + (v1 - v0) * .55; AXV = NV["xyz"[b]]
        cyl("Rod", pt(c, h, ax, s, u, (vm + v1) / 2, d), r * .5, abs(v1 - vm), G, AXV, 1); cyl("Cylinder", pt(c, h, ax, s, u, (v0 + vm) / 2, d), r, abs(vm - v0), A, AXV, 2); cyl("Gland", pt(c, h, ax, s, u, vm, d), r * 1.18, 12, B, AXV, 2)
        for v in (v0, v1): q = [26, 26, 26]; q[b] = 18; q[e] = d + r * .6; box("Clevis", pt(c, h, ax, s, u, v, (d + r * .6) / 2 - 3), tuple(q), D, 3)
    def blocks(name, B_, m):                           # 多数の小さな塊を一つの面の集まりで作る。(中心, 三つの半径ベクトル)
        bm = bmesh.new()
        for p, a, b, e in B_:
            w = [bm.verts.new(V(p) + V(a) * i + V(b) * j + V(e) * k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; [bm.faces.new([w[i] for i in f]) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); solid(bm, name, (0, 0, 0), m)
    def collar(z, r, L, m=G): cyl("Collar ring", (0, 0, z), r, L, m, Z, 2)
    RING = ("138", "139", "154", "156", "238")            # 後ろ脚の間をコアが通るので、脛の裏と下の床には足さない
    crawl = num in ("04", "109", "132", "10", "138", "139", "154", "156", "238", "393")
    from mathutils.bvhtree import BVHTree
    booted = any(nm(o) == "Boot" for o in objs)
    for o in objs:
        if o.type != "MESH" or booted and nm(o) == "Sole": continue
        k = nm(o); P_ = [v.co for v in o.data.vertices]; lo_ = V([min(p[a] for p in P_) for a in range(3)]); hi_ = V([max(p[a] for p in P_) for a in range(3)]); c, h = (lo_ + hi_) / 2, (hi_ - lo_) / 2
        w_ = o.matrix_basis @ c; j = 1 if w_.x > 0 else -1; R3 = o.matrix_basis.to_3x3(); mark = MK and k == MK[0]; f = None
        if k in ("Thigh", "Shin") and h[2] > 50 and not mark:
            def f():
                for s in sides: octo(c, h, "x", s, h[1] * 1.5, h[2] * .95, 0, h[2] * .2, 8); h[2] > 75 and vent(c, h, "x", s, h[1] * 1.1, min(44, h[2] * .36), 0, -h[2] * .62)
                for s in (() if num in RING else sides): octo(c, h, "y", s, h[0] * 1.35, h[2] * .95, 0, h[2] * .2, 7, A, None, False); flat(c, h, "y", s, rect(h[0] * 1.35, h[2] * .95, 0, h[2] * .2)) and [cyl("Side bar", pt(c, h, "y", s, x * h[0] * .5, h[2] * .2, 10), 4, h[2] * .7, G, Z, 1) for x in sides]
                h[2] > 90 and num not in RING and piston(c, h, "y", 1, 0, h[2] * .8, -h[2] * .8, 11, 22)
        elif k in ("Sole", "Toe", "Boot") and h[2] < 80:
            def f():
                for ax, i, S in (("y", 0, (-1,) if not crawl else sides), ("x", 1, sides)):
                    for s in S:
                        if h[i] > 60 and not crawl: [octo(c, h, ax, s, h[i] * .86, h[2] * 1.2, x * h[i] * .48, h[2] * .1, 6, A, None, False) for x in sides]; bolts(c, h, ax, s, [(x * h[i] * a, h[2] * .1) for x in sides for a in (.28, .68)], 6, 6, D)
                        else: octo(c, h, ax, s, h[i] * 1.5, h[2] * 1.1, 0, h[2] * .1, 6, A, None, False); bolts(c, h, ax, s, [(x * h[i] * .45, h[2] * .1) for x in sides], 6, 6, D)
        elif k == "Foot" and not mark:
            def f(): [(octo(c, h, "y", s, h[0] * 1.3, h[2] * 1.0, 0, 0, 5, A, None, False), bolts(c, h, "y", s, [(x * h[0] * .4, 0) for x in sides], 6, 5, D)) for s in sides]
        elif k in ("Knee", "Hip", "Elbow", "Shoulder") and not (k == "Knee" and num in RING) and h[2] > 24 and h[0] > 18 and abs(h[0] - h[1]) < 3:
            def f(): [collar(c[2] + s * h[2] * .74, h[0] + (1 if k == "Elbow" else 3), h[2] * .26) for s in sides]; collar(c[2], h[0] + 1.5, 6, D)
        elif k == "Barrel" and h[0] > 18 and h[2] > 60:
            up = R3.transposed() @ V((0, 0, 1)); side_ = up.cross(V((0, 0, 1)))
            def f():
                r = h[0]; L = h[2]; collar(-L * .05, r + 5, 16, A); collar(-L * .05 + 15, r + 3, 6, B); collar(-L * .62, r + 4, 12, G)
                if up.length > .9 and abs(up.z) < .1:
                    e = V((0, 0, 1)); blocks("Sight rail", [(up * (r + 6), side_ * 6, up * 5, e * L * .62)] + [(up * (r + 13) + e * L * z, side_ * 8, up * 3, e * 5) for z in (-.5, -.3, -.1, .1, .3, .5)], D)
                    if r > 34: [blocks("Recoil tube", [(side_ * s * (r + 7) - up * r * .35 + e * L * .1, side_ * 6, up * 6, e * L * .5)], G) for s in sides]
        elif k == "Muzzle" and h[0] > 22:
            def f(): ring("Lip", (0, 0, c[2] - h[2]), h[0] * .86, 3, D, Z); [cyl("Bolt", (h[0] * cos(radians(a)), h[0] * sin(radians(a)), c[2] + h[2] * .55), h[0] * .12, 6, D, V((cos(radians(a)), sin(radians(a)), 0)), 1) for a in range(45, 405, 90)]; collar(c[2] + h[2] * .92, h[0] + 3, 7, G)
        elif k == "Gun case":
            def f(): [collar(c[2] + z * h[2], h[0] + 4, 12, m) for z, m in ((-.82, G), (.0, D), (.82, G))]
        elif k == "Breech" and h[1] > 60 and not mark:
            def f(): handle(c, h, "z", 1, 0, h[1] * .45, min(70, h[0] * 1.1)); octo(c, h, "z", 1, h[0] * 1.1, h[1] * .7, 0, -h[1] * .35, 6, A, None, h[0] > 40)
        elif k == "Wheel" and h[0] > 40:               # 接地面を5mm細くし、二列の溝山で元の太さへ戻す
            r = h[0]
            for v in o.data.vertices: v.co.x = c[0] + (v.co.x - c[0]) * (r - 5) / r; v.co.y = c[1] + (v.co.y - c[1]) * (r - 5) / r
            N_ = int(6.283 * r / 36); T_ = [(V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0)), s) for i in range(N_) for s in sides for a in ((i + (.25 * s)) * 2 * math.pi / N_,)]
            def f():
                blocks("Tread", [(c + e * (r - 3.6) + V((0, 0, s * h[2] * .5)), e * 3.4, t * 11, V((0, 0, h[2] * .42)) + t * 5 * s) for e, t, s in T_], RB)
                if r > 60: [(cyl("Rim", (c[0], c[1], c[2] + s * h[2]), r * .5, 7, G, Z, 2), cyl("Rim in", (c[0], c[1], c[2] + s * (h[2] + 1)), r * .40, 8, D, Z, 2)) for s in sides]
        elif k == "Cap" and h[0] > 8 and h[0] == max(h[0], h[1]) and abs(h[0] - h[1]) < 2:
            s_ = 1 if (R3 @ V((0, 0, 1))).x * j > 0 else -1
            def f(): [cyl("Bolt", (c[0] + h[0] * .55 * cos(radians(a)), c[1] + h[0] * .55 * sin(radians(a)), c[2] + s_ * h[2]), h[0] * .16, 5, D, Z, 1) for a in (90, 210, 330)]
        elif k == "Road wheel":
            def f(): cyl("Rim in", (c[0], c[1], c[2] + j * (h[2] + 2)), h[0] * .42, 8, G, Z, 2); ring("Tyre seam", (c[0], c[1], c[2] + j * h[2]), h[0] * .9, 2, G, Z)
        elif k == "Fender":
            def f():
                for v in (-.5, .5): q = pt(c, h, "x", j, v * h[1], 0, 3); box("Hinge", q, (10, 46, h[2] * 1.2), D, 2)
                [octo(c, h, "z", 1, h[0] * 1.1, h[1] * .30, 0, v * h[1] * .80, 5, A, None, True, 5) for v in sides]
        elif k == "Side armor" and h[1] > 60 and num != "393":
            s = j if (R3 @ V(X)).x > 0 else -j
            def f():
                if not mark: octo(c, h, "x", s, h[1] * .9, h[2] * .62, -h[1] * .42, -h[2] * .1, 8); handle(c, h, "x", s, h[1] * .4, h[2] * .36, 70)
                [box("Hinge", pt(c, h, "x", s, h[1] * .9, v * h[2] * .55, 3), (12, 16, 48), G, 3) for v in sides]
        elif k == "Bay wall" and num not in BLADES:
            s = j if (R3 @ V(X)).x > 0 else -j
            def f(): octo(c, h, "x", s, h[1] * 1.0, h[2] * .7, 0, h[2] * .2, 7)
        elif k in ("Front plate", "Chest") and h[0] > 80:
            def f(): [(octo(c, h, "y", -1, h[0] * .22, h[2] * 1.2, x * h[0] * .84, 0, 9, A, h[0] * .06, False), bolts(c, h, "y", -1, [(x * h[0] * .84, v * h[2] * .45) for v in (-1, 0, 1)], 6, 8, G)) for x in sides]; vent(c, h, "y", -1, h[0] * .7, 34, 0, -h[2] * .78, 2)
        elif k in ("Deck", "Bay roof") and h[0] > 120:
            def f(): [handle(c, h, "z", 1, x * h[0] * .78, h[1] * .25, 84, 1) for x in sides]; [(cyl("Filler", pt(c, h, "z", 1, x * h[0] * .55, h[1] * .52, 3), 17, 10, D, Z, 2), cyl("Filler cap", pt(c, h, "z", 1, x * h[0] * .55, h[1] * .52, 9), 12, 8, G, Z, 2)) for x in (-1,)]
        elif k == "Pod":
            def f(): [(octo(c, h, "y", s, h[0] * 1.2, h[2] * 1.1, 0, -h[2] * .2, 6, A, None, h[0] > 50), num != "154" and flat(c, h, "y", s, [(h[0] * .5, h[2] * .62)]) and box("Latch", pt(c, h, "y", s, h[0] * .5, h[2] * .62, 5), (34, 12, 16), G, 3)) for s in sides] if h[0] > 40 else None
        elif k in ("Upper arm", "Fore arm") and h[2] > 60 and not mark:
            def f():
                for s in sides: octo(c, h, "x", s, h[1] * 1.35, h[2] * .9, 0, h[2] * .1, 7)
                k == "Fore arm" and h[2] > 90 and piston(c, h, "y", 1, 0, h[2] * .7, -h[2] * .6, 10, 16)
        elif k == "Pelvis":
            def f(): [octo(c, h, "y", s, h[0] * .5, h[2] * 1.3, x * h[0] * .62, 0, 6, G, None, True, 5) for x in sides for s in sides]
        elif k == "Column":
            def f(): [cyl("Side bar", pt(c, h, "y", s, x * h[0] * .82, 0, 5), 5, h[2] * 1.7, G, Z, 1) for x in sides for s in (1,)]; [vent(c, h, "y", 1, h[0] * 1.2, 90, 0, v * h[2], 4) for v in (-.55, 0, .55)]; [octo(c, h, "x", -j, h[1] * 1.3, h[2] * .36, 0, v * h[2], 7) for v in (-.5, .5)]
        elif k in ("Floor", "Hull"):
            def f(): [bolts(c, h, "x", s, [(v * h[1], 0) for v in (-.9, -.6, -.3, 0, .3, .6, .9)], min(8, h[2] * .5), 1) for s in sides]
        elif k == "Eye" and h[0] > 8:
            def f(): ring("Eye bezel", (c[0], c[1], c[2]), h[0] * 1.22, 3, G, Z)
        elif k == "Ear" and num not in ("04",):
            s = j if (R3 @ V(X)).x > 0 else -j
            def f(): bolts(c, h, "x", s, [(x * h[1] * .74, y * h[2] * .8) for x in sides for y in sides], 4.5, 1, D)
        elif k == "Glacis":
            def f(): [box("Tow hook", pt(c, h, "y", -1, x * h[0] * .82, -h[2] * .7, 10), (22, 30, 20), D, 5) for x in sides]
        elif k in ("Rack end", "Shoulder guard", "Hood"):
            def f(): octo(c, h, "x", -j, h[1] * 1.1, h[2] * .9, 0, 0, 6)
        elif k in ("Shin", "Upper arm") and mark:      # 銘板のある部品は、前後だけに点検板と排気口
            def f(): [(octo(c, h, "y", s, h[0] * 1.3, h[2] * .8, 0, h[2] * .35, 7), vent(c, h, "y", s, h[0] * 1.1, min(46, h[2] * .4), 0, -h[2] * .55)) for s in sides]
        elif k in ("Rack post", "Rack beam", "Mast", "Arm post", "Low shin", "Post", "Upper") and max(h) > 60:   # 暗い柱は、鋼の点検板で継ぎ目を見せる
            def f():
                for ax, i in (("x", 1), ("y", 0)):
                    for s in sides: h[i] > 24 and [octo(c, h, ax, s, h[i] * 1.3, h[2] * .7, 0, v * h[2] * .45, 6, G, None, h[i] > 34, 5) for v in sides]
        elif k in ("Shoulder box", "Forearm", "Fist", "Shoulder guard", "Stack") and not mark and min(h) > 20:
            def f(): [octo(c, h, "x", s, h[1] * 1.3, h[2] * 1.2, 0, 0, 7) for s in sides]; [octo(c, h, "y", s, h[0] * 1.3, h[2] * 1.2, 0, 0, 7) for s in ((1,) if k in ("Fist", "Forearm") else sides)]
        elif k == "Skirt" and h[2] > 60:
            def f(): bolts(c, h, "y", -1, [(x * h[0] * .8, v * h[2] * .85) for x in sides for v in sides], 6, 1)
        if f: TREE[0] = BVHTree.FromPolygons([tuple(p) for p in P_], [tuple(p.vertices) for p in o.data.polygons]); on(o, f)
    offset, n = keep, k0
