# 72TS（4030・4052・4060）の戦車らしい描き込みと、正面・側面の大きな標記。静止姿勢の機体座標で作り、元の部品の骨へ付ける
def tank(objs, num):
    global offset, n
    keep, k0 = offset, n; offset = V((0, 0, 0)); n = "trim"; O = defaultdict(list); [O[nm(o)].append(o) for o in objs]
    Z0 = {"4030": 850, "4052": 760, "4060": 395}[num]; front, deck, base = O["TS front"][0], O["TS deck"][0], O["TS base"][0]
    side_ = lambda j: next(o for o in O["Side armor"] if o.matrix_basis.translation.x * j > 0 or sum((o.matrix_basis @ V(q)).x for q in o.bound_box) * j > 0)
    def on(o, fn):
        old = set(col.objects); r = fn(); [ROOT.__setitem__(q, o) for q in set(col.objects) - old]; return r
    def rivets(P, ax, r=8, m=S):                       # 丸い頭の鋲。一つの面の集まりで作る
        bm = bmesh.new(); ax = V(ax); u = ax.orthogonal().normalized(); w = ax.cross(u)
        for p in P:
            p = V(p); R = [[bm.verts.new(p + (u * cos(TAU * i / 8) + w * sin(TAU * i / 8)) * r * a + ax * r * b) for i in range(8)] for a, b in ((1, -.4), (.92, .25), (.5, .55))]
            bm.faces.new(R[2]); [bm.faces.new((R[q][i], R[q][(i + 1) % 8], R[q + 1][(i + 1) % 8], R[q + 1][i])) for q in (0, 1) for i in range(8)]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, "Rivet", (0, 0, 0), m)
    FACE = M.Rotation(-pi_ / 2, 4, "Z")                 # +X 向きの標記を正面（-Y）へ向ける
    model = lambda x, y, z, h: cut("AM-LG 72TS" + num, x, y, z, 9e9, h)
    def logo(x, y, z, h): stamp(_j.loads((HERE / "symphony.json").read_text()), x + (.35 if x > 0 else -.35), y, z, 9e9, h, OX)   # シンフォニー.XVI（作者の原画をCodexが型にしたもの）
    zf, zl, hl = {"4030": (768, 862, 122), "4052": (0, 703, 0), "4060": (0, 334, 0)}[num]   # 型番の高さ、ロゴの中心と高さ
    def plate():                                        # 4030 は上下二段。4052・4060 は操作輪と頭を避け、ロゴを大きく保てる横並び
        if num == "4030": model(246.6, 0, zf, 42); logo(246.6, 0, zl, hl); return
        x, h, c, w = (-120, 110, 72, 226) if num == "4052" else (-98, 94, 62, 190)
        logo(246.6, x, zl, h); cut("AM-LG", 246.6, c, zl + h * .26, w, h * .33); cut("72TS" + num, 246.6, c, zl - h * .2, w, h * .5)
    on(front, lambda: moved(plate, FACE))
    on(front, lambda: rivets([(x, -245.5, Z0 + z) for x in (-240, 240) for z in ((-95, -35, 25, 85) if num != "4060" else (-95, -45))], (0, -1, 0)))
    VM = {v: v.matrix_basis.copy() for v in O["TS front vent"]}
    if num == "4030":                                   # 斜め前から手前の砲に隠れないよう、標記を下へ、通気口を上へ
        for v in VM: v.matrix_basis = M.Translation(V((0, 0, 180))) @ v.matrix_basis
    for j in sides:
        s = side_(j); X_ = j * 293.5; zs = {"4030": 850, "4052": 832, "4060": 484}[num]
        rows = {"4030": (-175, 195), "4052": (-175, 195), "4060": (195,)}[num]; on(s, lambda: rivets([(X_, y, Z0 + z) for z in rows for y in range(-118, 204, 64)], (j, 0, 0), 7))
        if num != "4030":
            def big():
                if j > 0: model(X_ + .8, 40, zs - 34, 36); h_ = 108 if num == "4052" else 76; logo(X_ + .8, 40, zs - 8 + h_ / 2, h_); return
                x_ = X_ - .8; cut("72", x_, 180, zs + 28, 9e9, 44); cut("TS", x_, 180, zs - 28, 9e9, 44); cut(num, x_, 6, zs, 246, 9e9)   # 72/TS の組み文字と番号
            on(s, big)
        for q, v in enumerate(O["TS front vent"]):      # 正面を標記に譲り、通気口は側面（4060 は履帯の覆いの後ろ）へ移す
            if num == "4030": break
            m0 = VM[v]; p0 = V((0, -250, Z0 - 30 - 30 * q))
            T_ = (M.Translation(V((j * 294, 40, Z0 - 78 - 30 * q))) @ M.Rotation(j * pi_ / 2, 4, "Z")) if num == "4052" else (M.Translation(V((j * 420, 330 + 34 * q, 375))) @ M.Rotation(-pi_ / 2, 4, "X") @ M.Scale(.66, 4, V((1, 0, 0))))
            t = v if j < 0 else v.copy()
            if j > 0: t.data = v.data.copy(); col.objects.link(t); ROOT[t] = v
            t.matrix_basis = T_ @ M.Translation(-p0) @ m0
        hook = {"4030": (190, -212, 612), "4052": (120, -204, 388), "4060": (190, -212, 150)}[num]
        on(base if num != "4052" else O["TS hull"][0], lambda: (box("Tow seat", (j * hook[0], hook[1], hook[2]), (54, 18, 48), S, 5), ring("Tow eye", (j * hook[0], hook[1] - 24, hook[2]), 19, 6, S, X), rivets([(j * hook[0] + a, hook[1] - 9, hook[2] + b) for a in (-19, 19) for b in (-16, 16)], (0, -1, 0), 4)))
    def gunkit(o, r):                                   # 砲身: 排煙筒、締め輪、照準。砲口: 制退の溝
        P_ = [v.co.z for v in o.data.vertices]; c = (min(P_) + max(P_)) / 2; L = max(P_) - min(P_); old = set(col.objects)
        cyl("Fume sleeve", (0, 0, c - L * .02), r + 13, 96, W, Z, 9); [cyl("Gun ring", (0, 0, c - L * .02 + t * 56), r + 8, 12, S, Z, 3) for t in sides]; cyl("Mantlet", (0, 0, max(P_) - 47), r + (13 if num == "4060" else 20), 34, S, Z, 8)
        rivets([((r + (7 if num == "4060" else 14)) * cos(TAU * i / 8), (r + (7 if num == "4060" else 14)) * sin(TAU * i / 8), max(P_) - 64) for i in range(8)], (0, 0, -1), 6, W)
        for q in set(col.objects) - old: q.matrix_basis = o.matrix_basis @ q.matrix_basis; ROOT[q] = o
    if num != "4052":
        for o in O["Barrel"]: gunkit(o, 54 if num == "4030" else 47)
        for o in O["Muzzle"]:
            P_ = [v.co for v in o.data.vertices]; r = max(p.x for p in P_); c = (min(p.z for p in P_) + max(p.z for p in P_)) / 2; old = set(col.objects)
            for a in range(0, 360, 60): a = radians(a + 30); moved(lambda: box("Brake slot", (r, 0, c), (5, 15, 34), N, 1), M.Rotation(a, 4, "Z"))
            for q in set(col.objects) - old: q.matrix_basis = o.matrix_basis @ q.matrix_basis; ROOT[q] = o
    def hatch(o, x, y, z, r=62):
        on(o, lambda: (cyl("Hatch ring", (x, y, z + 3), r + 13, 14, S, Z, 4), cyl("Hatch", (x, y, z + 12), r, 18, W, Z, 7), box("Hatch hinge", (x, y + r + 4, z + 14), (54, 26, 20), S, 5), line("Hatch grip", [(x - 24, y - 14, z + 18), (x - 24, y - 14, z + 36), (x + 24, y - 14, z + 36), (x + 24, y - 14, z + 18)], 5, S), rivets([(x + (r + 6) * cos(TAU * i / 10 + .3), y + (r + 6) * sin(TAU * i / 10 + .3), z + 10) for i in range(10)], (0, 0, 1), 4)))
    def aerial(o, x, y, z, h): on(o, lambda: (cyl("Aerial seat", (x, y, z + 8), 17, 24, S, Z, 4), cyl("Aerial spring", (x, y, z + 34), 10, 34, N, Z, 2), cyl("Aerial", (x, y, z + 40 + h / 2), 4.5, h, S, Z, 1)))
    if num == "4030":
        for j in sides: hatch(deck, j * 165, 175, 1137)
        aerial(deck, -245, 255, 1130, 262)
        for o in O["TS breech"]:                        # 砲台の外側に、ボルト止めの厚い増加装甲。番号と型番はここへ大きく
            B_ = [o.matrix_basis @ V(q) for q in o.bound_box]; c = sum(B_, V((0, 0, 0))) / 8; j = 1 if c.x > 0 else -1; x = c.x + j * 95; z = c.z + 17
            def armor():
                box("Applique", (x + j * 6, c.y, z), (22, 330, 114), W, 7); rivets([(x + j * 17, c.y + a, z + b) for a in (-152, 152) for b in (-43, 43)], (j, 0, 0), 7)
                X1 = x + j * 17.6
                if j > 0: logo(X1, c.y - 88, z, 88); cut("AM-LG", X1, c.y + 52, z + 25, 180, 32); cut("72TS" + num, X1, c.y + 52, z - 20, 180, 42)
                else: cut("72", X1, c.y + 112, z + 22, 9e9, 36); cut("TS", X1, c.y + 112, z - 22, 9e9, 36); cut(num, X1, c.y - 29, z, 204, 84)
                box("Sight", (c.x - j * 48, c.y - 70, c.z + 92), (44, 92, 34), S, 8); cyl("Sight glass", (c.x - j * 48, c.y - 117, c.z + 93), 11, 8, GO, Y, 2)
            on(o, armor)
        for a, o in zip((-128, -52, 52, 128), O["TS sole"]):   # 接地の爪と、足の甲の鋲
            def f(): [box("Cleat", (300 + 66 * i, t * 122, 19), (34, 20, 34), N, 4) for i in range(6) for t in sides]; [box("Cleat", (697, y, 19), (20, 40, 34), N, 4) for y in (-56, 0, 56)]
            on(o, lambda: turn(a, f))
        for a, o in zip((-128, -52, 52, 128), O["TS foot"]): on(o, lambda: turn(a, lambda: (box("Toe armor", (690, 0, 80), (16, 130, 46), W, 6), rivets([(698.5, y, 80) for y in (-48, 0, 48)], (1, 0, 0), 6))))
    if num == "4052":
        rich([o for o in objs if nm(o) == "Wheel"], "TS"); offset = V((0, 0, 0)); n = "trim"
        for a, o in zip((-45, 45, 135, -135), O["TS fender"]):
            def f(): [rivets([(590 + 233 * cos(radians(t)), y, 180 + 233 * sin(radians(t))) for y in (-68, 68)], (cos(radians(t)), 0, sin(radians(t))), 6) for t in range(36, 145, 18)]
            on(o, lambda: moved(lambda: turn(a, f), M.Translation(V((0, 40, 0)))))
        on(O["TS hull band"][0], lambda: [rivets([(x, -203.5, 344) for x in (-90, -45, 0, 45, 90)], (0, -1, 0), 6)])
    if num == "4060":
        for j in sides:
            o = next(q for q in O["TS cover"] if (q.matrix_basis @ V(q.bound_box[0])).x * j > 0); x = j * 420
            def cover():
                box("Grille bed", (x, 364, 374), (150, 128, 8), S, 6)
                for q in range(4): box("Spare shoe", (x, -440 + 48 * q, 382), (150, 40, 18), N, 4); box("Shoe horn", (x, -440 + 48 * q, 395), (26, 22, 14), N, 4)
                [box("Shoe strap", (x + t * 52, -368, 393), (14, 204, 6), S, 2) for t in sides]; [box("Panel line", (x, y, 374.5), (178, 3, 3), S, 0) for y in (-220, 40, 270)]
                rivets([(x + t * 78, y, 374.5) for t in sides for y in (-195, -90, 15, 65, 155, 245)], (0, 0, 1), 6)
                line("Tow cable", [(x + j * 58, -170, 384), (x + j * 58, 230, 384)], 9, S); [ring("Cable eye", (x + j * 58, y, 384), 15, 6, S, Z) for y in (-186, 246)]; [box("Cable clamp", (x + j * 58, y, 382), (34, 16, 22), N, 4) for y in (-110, 30, 170)]
                [box("Mud flap", (x, y, 268), (196, 9, 96), N, 3) for y in (-584, 604)]; [box("Flap seat", (x, y, 316), (204, 26, 16), S, 4) for y in (-575, 595)]
            on(o, cover)
        aerial(next(q for q in O["TS cover"] if (q.matrix_basis @ V(q.bound_box[0])).x < 0), -420, 510, 372, 315)
        for o in O["TS breech"]:
            B_ = [o.matrix_basis @ V(q) for q in o.bound_box]; c = sum(B_, V((0, 0, 0))) / 8; t_ = c.z + 56
            on(o, lambda: (box("Sight", (-134, c.y - 78, c.z + 12), (36, 88, 46), S, 8), cyl("Sight glass", (-136, c.y - 123, c.z + 13), 11, 8, GO, Y, 2), rivets([(a, c.y + b, t_ - 1) for a in (-20, 90) for b in (-70, 0, 70)], (0, 0, 1), 6)))
    offset, n = keep, k0
