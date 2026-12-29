# 10・221 の武装らしい描き込み。機体座標で作り、元の部品の骨へ付ける。rig1.py が rich のあとに呼ぶ。全高は変えない
def plus(objs, num):
    global offset, n
    keep, k0 = offset, n; offset = V((0, 0, 0)); n = "trim"; O = defaultdict(list); [O[nm(o)].append(o) for o in objs]; Q = lambda *p: V(p)
    mid = lambda o: sum((o.matrix_basis @ V(q) for q in o.bound_box), V((0, 0, 0))) / 8
    near = lambda k, p: min(O[k], key=lambda o: (mid(o) - V(p)).length)
    def on(o, fn):
        old = set(col.objects); fn(); [ROOT.__setitem__(q, o) for q in set(col.objects) - old]
    def slab(name, P, w, d0, d1, m, k=1):               # 多角形 P を法線 w の向きへ d0〜d1 だけ起こした板。上の縁は 3mm 落とす
        c = sum(P, V((0, 0, 0))) / len(P); R = max((p - c).length for p in P); bm = bmesh.new()
        L = [[bm.verts.new(c + (p - c) * f + w * d) for p in P] for f, d in ((k, d0), (k, d1 - 3), (k * (1 - 3 / R), d1))]; N_ = len(P)
        bm.faces.new(L[0]); bm.faces.new(L[2]); [bm.faces.new((L[i][q], L[i][(q + 1) % N_], L[i + 1][(q + 1) % N_], L[i + 1][q])) for i in (0, 1) for q in range(N_)]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); solid(bm, name, (0, 0, 0), m)
    def armor(p, a, b, w, l, t=12, m=A, q=None, bolt=True, w_=None):   # p を中心に、a・b の向きへ w×l の角落とし増加装甲。暗い継ぎ目とボルト付き
        p, a, b = V(p), V(a).normalized(), V(b).normalized(); nv = V(w_).normalized() if w_ else a.cross(b); q = q or min(w, l) * .2
        P = [p + a * x + b * y for x, y in ((-w / 2 + q, -l / 2), (w / 2 - q, -l / 2), (w / 2, -l / 2 + q), (w / 2, l / 2 - q), (w / 2 - q, l / 2), (-w / 2 + q, l / 2), (-w / 2, l / 2 - q), (-w / 2, -l / 2 + q))]
        slab("Seam", P, nv, -3, 3, D, 1 + 8 / max(w, l)); slab("Applique", P, nv, -2, t, m)
        bolt and [cyl("Bolt", p + a * x * (w / 2 - q * .5 - 9) + b * y * (l / 2 - q * .5 - 9) + nv * (t - 1), 7, 7, G, nv, 1) for x in sides for y in sides]
    def strut(p0, p1, r=20, f=.55):                     # 油圧筒。白い外筒、金の襟、鋼の棒、暗い受け
        p0, p1 = V(p0), V(p1); e = (p1 - p0).normalized(); L = (p1 - p0).length; m_ = p0 + e * L * f
        cyl("Cylinder", (p0 + m_) / 2, r, L * f, A, e, 3); cyl("Rod", (m_ + p1) / 2, r * .55, L * (1 - f), G, e, 1); cyl("Gland", m_, r * 1.2, 16, B, e, 2); cyl("Cylinder head", p0 + e * 12, r * 1.15, 20, D, e, 2)
        [cyl("Clevis", p, r * .95, r * 2.3, D, e.orthogonal() if abs(e.x) > .9 else e.cross(V((0, 0, 1)) if abs(e.z) < .9 else V((1, 0, 0))), 3) for p in (p0, p1)]
    if num == "10":
        pt = lambda a, f: (385 + (175 + 125 * f) * cos(radians(a)), 300 + (150 + 115 * f) * sin(radians(a)))
        def leg(d):
            def fn():
                for s in sides:                          # 曲がった脚の両面を、間を空けた四枚の装甲で覆う
                    for a0, a1 in ((104, 68), (62, 26), (20, -16), (-22, -58)):
                        P = [V((x, s * 85, z)) for a, f in [(a0 + (a1 - a0) * i / 4, .86) for i in range(5)] + [(a1 + (a0 - a1) * i / 4, .16) for i in range(5)] for x, z in (pt(a, f),)]
                        slab("Seam", P, V((0, s, 0)), -3, 3, D, 1.05); slab("Applique", P, V((0, s, 0)), -2, 12, A)
                        [cyl("Bolt", (x, s * 96, z), 7, 8, G, Y, 1) for a in (a0 - 6, a1 + 6) for f in (.3, .72) for x, z in (pt(a, f),)]
                a, b = pt(96, -.04), pt(-60, -.04); strut((a[0], 0, a[1]), (b[0], 0, b[1]), 27, .56)   # 弧の中で突っ張り、荷重を受ける筒
                for a in (72, 23, -19):                 # 三本の入力線を留める帯
                    x, z = pt(a, 1.03); th = math.atan2(z - 300, (x - 385) * 265 / 300); moved(lambda: box("Line clamp", (0, 0, 0), (24, 150, 30), D, 3), M.Translation(V((x, 0, z))) @ M.Rotation(-th, 4, "Y"))
                box("Ankle shoe", (448, 0, 88), (170, 196, 40), D, 5); [armor((448, s * 98, 86), (-s, 0, 0), Z, 130, 34, 8, G, 8, False) for s in sides]
                [box("Spade", (576, y, 32), (26, 44, 62), G, 4) for y in (-74, 0, 74)]
            on(near("Curl leg", M.Rotation(radians(d), 4, "Z") @ V((520, 0, 300))), lambda: turn(d, fn))
        [leg(d) for d in (-150, -30, 90)]; H = 1072; brow = O["Brow"][0]; e = V((0, 172, 82)); f_ = V((0, -82, 172))
        def head():
            c = V((0, -206, H + 311)); [armor(c + V((x, 0, 0)), X, e, w, 150, 12, A, 26, True, f_) for x, w in ((-172, 176), (0, 140), (172, 176))]   # 兜の前の斜面に三枚
            for j in sides:
                box("Range arm", (j * 324, -92, H + 190), (34, 60, 54), D, 5); cyl("Range finder", (j * 334, -130, H + 190), 31, 130, A, Y, 4); cyl("Range hood", (j * 334, -196, H + 190), 35, 20, D, Y, 3); cyl("Range lens", (j * 334, -207, H + 190), 22, 6, G, Y, 1); cyl("Range band", (j * 334, -112, H + 190), 34, 12, B, Y, 2)
            [box("Hatch seam", (x, 15, H + 352), (4, 200, 2), D, 0) for x in (-120, 120)]; [box("Hatch seam", (0, y, H + 352), (240, 4, 2), D, 0) for y in (-84, 114)]
        on(brow, head)
        def cheek():
            for j in sides: armor((j * 206, -20, H + 95), Y, (j * 112, 0, 150), 300, 128, 12, A, 26, True, (j * 150, 0, -112))
            [box("Chin vent", (0, -243, H + 48 + 17 * q), (120, 10, 8), D, 1) for q in range(3)]
        on(O["Helmet"][0], cheek)
        for a, d0 in ((165, 440), (-90, 400), (15, 440)):
            def pod():
                z = 790; [cyl("Pod band", (d0 + t * 66, 0, z), 144, 14, G, X, 2) for t in sides]
                for th in (60, 180, 300):               # 爪の間を守る厚い当て板
                    r = V((0, sin(radians(th)), cos(radians(th)))); armor(V((d0, 0, z)) + r * 128, X, X.cross(r) if hasattr(X, "cross") else V(X).cross(r), 104, 108, 26, A, 20, True, r)
                for s in sides: line("Hose", [(d0 - 190, s * 62, z + 74), (d0 - 160, s * 104, z + 96), (d0 - 112, s * 112, z + 72), (d0 - 78, s * 100, z + 62)], 10, D); strut((d0 - 205, s * 46, z - 104), (d0 - 76, s * 52, z - 108), 14, .5)
            on(near("Pod", M.Rotation(radians(a), 4, "Z") @ V((d0, 0, 790))), lambda: turn(a, pod))
            for q in range(3):                          # 爪の背を押す油圧筒（爪と一緒に動く）と、軸を守る左右の板（砲の側に付く）
                x0, z = d0 + 112, 790; T_ = M.Rotation(radians(a), 4, "Z") @ M.Translation(V((0, 0, z))) @ M.Rotation(radians(120 * q), 4, "X") @ M.Translation(V((0, 0, -z)))
                on(near("Claw", T_ @ V((x0 + 156, 0, z + 97))), lambda: moved(lambda: strut((x0 + 4, 0, z + 143), (x0 + 128, 0, z + 179), 13, .6), T_))
                on(near("Pod", M.Rotation(radians(a), 4, "Z") @ V((d0, 0, z))), lambda: moved(lambda: [box("Knuckle guard", (d0 + 112, t * 48, z + 98), (56, 9, 62), A, 4) for t in sides], T_))
        def skirt():
            for a in (-107, -73, 13, 47, 133, 167): r = V((cos(radians(a)), sin(radians(a)), 0)); armor(V((0, 30, 566)) + r * 255, V((-r.y, r.x, 0)), Z, 132, 84, 20, A, 18, True, r)
        on(O["Turntable"][0], skirt)
    else:
        for x, y0, y1, j, P in ((150, 480, -560, 1, ((165, 176), (-24, 176), (-213, 176))), (-120, 420, -120, -1, ((168, 160),))):
            def gun_():
                X1 = x + j * 100; z = 1699
                [armor((X1, y, z), (0, 1, 0), Z, w, 150, 14, A, 28, True, (j, 0, 0)) for y, w in P]        # 砲の外側に並ぶ増加装甲
                yv = y1 + (150 if j > 0 else 130); [box("Louver", (X1, yv - 60 + 24 * q + 12, z), (10, 11, 118), D, 2) for q in range(5)]   # 砲口寄りの放熱
                [box("Cradle", (x, y, z - 2), (212, 24, 212), G, 4) for y in (258, 402)]                    # 旋回座へ留める抱き環
                r = x + j * 58; strut((r, 190 if j > 0 else 200, 1583), (r, y1 + 34, 1583), 17, .62)            # 駐退復座の筒
                cyl("Breech block", (x, y0 + 36, z), 66, 22, G, Y, 4); [cyl("Bolt", (x + 52 * cos(TAU * i / 8), y0 + 48, z + 52 * sin(TAU * i / 8)), 7, 7, D, Y, 1) for i in range(8)]; box("Breech hinge", (x + j * 74, y0 + 34, z), (24, 26, 96), D, 4); line("Breech lever", [(x, y0 + 50, z), (x - j * 30, y0 + 58, z - 34), (x - j * 30, y0 + 58, z - 74)], 7, B)
            on(near("Tube", (x, (y0 + y1) / 2, 1699)), gun_)
        for j in sides:
            on(near("Turret base", (j * 345, 90, 1060)), lambda: strut((j * 345, 232, 1130), (j * 266, 398, 1540), 21, .5))                  # 反動を受ける支え
            def guard():
                armor((j * 485, 122, 1070), Y, Z, 118, 214, 14, A, 24, True, (j, 0, 0)); armor((j * 440, 30, 1200), X, Y, 66, 280, 14, A, 16, True, (0, 0, 1)); armor((j * 440, -135, 1088), X, Z, 66, 170, 12, A, 14, True, (0, -1, 0))
                [box("Shell vent", (j * 440, -137, 960 + 16 * q), (62, 10, 7), D, 1) for q in range(3)]; [box("Hinge", (j * 487, y, 950), (12, 46, 18), G, 3) for y in (-90, 60)]
            on(near("Shoulder guard", (j * 440, 30, 1070)), guard)
            def chute():                                # 肩の弾倉から砲尾へ、左右別々に弾を送る節つきの道
                e_ = (262, 432) if j > 0 else (232, 386); C_ = [V((j * 440, 118, 1204)), V((j * 452, 215, 1330)), V((j * 392, e_[1] + 6, 1470)), V((j * (e_[0] + 26), e_[1], 1642))]; N_ = 13
                bez = lambda t: C_[0] * (1 - t) ** 3 + C_[1] * 3 * t * (1 - t) ** 2 + C_[2] * 3 * t * t * (1 - t) + C_[3] * t ** 3
                for i in range(N_):
                    p, d = bez((i + .5) / N_), (bez((i + 1) / N_) - bez(i / N_)); moved(lambda: box("Chute", (0, 0, 0), (54 if i % 2 else 46, 34 if i % 2 else 28, d.length * .96), D if i % 2 else G, 3), M.Translation(p) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
                box("Chute mouth", (j * 440, 118, 1212), (74, 60, 22), D, 4); box("Chute port", (j * (e_[0] + 4), e_[1], 1662), (60, 66, 70), D, 5)
            on(near("Shoulder guard", (j * 440, 30, 1070)), chute)
            on(near("Turret base", (j * 345, 90, 1060)), lambda: [side("Gusset", [(-34, 1168), (62, 1168), (100, 1268)], j * 345 + t * 34 - 6, j * 345 + t * 34 + 6, G, 2) for t in sides])
            def shin():
                armor((j * 222, -101, 262), X, Z, 206, 196, 20, A, 44, True, (0, -1, 0)); [box("Shin vent", (j * 222, -122, 206 + 17 * q), (92, 8, 8), D, 1) for q in range(3)]
                box("Fire lock", (j * 346, 34, 166), (30, 78, 44), D, 5); cyl("Lock pin", (j * 362, 34, 168), 13, 12, B, X, 2)
                armor((j * 218, -66, 420), X, (0, .22, 1), 176, 118, 16, A, 34, True, (0, -1, .22)); box("Knee bracket", (j * 218, -62, 372), (120, 40, 30), D, 4)
            on(near("Shin", (j * 222, 30, 260)), shin)
            on(near("Boot", (j * 232, -20, 95)), lambda: armor((j * 232, -176, 140), X, Y, 232, 118, 12, A, 26, True, (0, 0, 1)))
            def heel():
                side("Spade", [(204, 6), (252, 0), (262, 26), (240, 128), (204, 140)], j * 232 - 92, j * 232 + 92, G, 4); [side("Spade rib", [(214, 60), (276, 14), (276, 40), (238, 132), (214, 132)], j * 232 + t * 60 - 8, j * 232 + t * 60 + 8, D, 2) for t in sides]
            on(near("Boot", (j * 232, -20, 95)), heel)
        def collar_():
            for j in sides: armor((j * 78, -158, 1176), X, (0, .5, 1), 146, 66, 14, A, 18, True, (0, -1, .5))
        on(O["Deck"][0], collar_)
    offset, n = keep, k0
