# 284・285 の描き込み。armed.py から exec する。すべて元の部品の局所座標に固定するので、変形しても一緒に動く
def cone(label, p, r0, r1, length, m):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r0, radius2=r1, depth=length); return solid(bm, label, p, m, 2)
import json as _j
EMB, EMBE = (_j.loads((HERE / f"emblem{q}.json").read_text()) for q in ("", "-edge")); FNT = bpy.data.fonts.load(str(SRC.parents[2] / "DesignSystem/fonts/PenchantManufacture-zero-numeral.otf"))
def glyph(text, off=0):                                     # 文字を中心合わせ・高さ1の三角形へ
    d = bpy.data.curves.new("t", "FONT"); d.font, d.body, d.resolution_u, d.size, d.offset = FNT, text, 4, 100, off; o = bpy.data.objects.new("t", d); sc.collection.objects.link(o); bpy.context.view_layer.update(); m = o.to_mesh(); m.calc_loop_triangles(); T_ = [[list(m.vertices[i].co[:2]) for i in t.vertices] for t in m.loop_triangles]; o.to_mesh_clear(); bpy.data.objects.remove(o); xs = [p[0] for t in T_ for p in t]; ys = [p[1] for t in T_ for p in t]; h = max(ys) - min(ys) - 2 * off; cx, cy_ = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2; return [[[(x - cx) / h, (y - cy_) / h] for x, y in t] for t in T_]
def stamp(tris, x, y, z, w, h, m=D):                 # x 面へ貼る。外から見て正しく読める向き
    s = 1 if x > 0 else -1; wd = max(abs(p[0]) for t in tris for p in t) * 2; k = min(h, w / wd); bm = bmesh.new(); [bm.faces.new([bm.verts.new((x, y + s * p[0] * k, z + p[1] * k)) for p in t]) for t in tris]; bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.001); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); [f.normal_flip() for f in bm.faces if f.normal.x * s < 0]; return solid(bm, "Mark", (0, 0, 0), m)
def cut(txt, x, y, z, w, h):                        # 彫り込み。斜面の削り跡を縁に細く出す
    s = 1 if x > 0 else -1; a = EMB if txt is None else glyph(txt); k = min(h, w / (max(abs(p[0]) for q in a for p in q) * 2)); b = EMBE if txt is None else glyph(txt, 45 / k); stamp(b, x, y, z, 9e9, k, ML); stamp(a, x + s * .35, y, z, 9e9, k, OX)
def marks(j, x, y, z, w, num, model="АМ-ЛГ 7274ИС", side=0):  # 機体の左肩は産業ロゴと型番、右肩は 72・74 と番号
    k = w / 244
    if (side or j) > 0: cut(None, x, y, z + 20 * k, 118 * k, 100 * k); cut(model + num, x, y, z - 52 * k, 228 * k, 25 * k)
    else: [cut(t, x, y - a * k, z + b * k, c_ * k, d_ * k) for t, a, b, c_, d_ in (("72", -74, 26, 65, 42), ("74", -74, -26, 65, 42), (num, 41, 0, 132, 83))]
ROOT = {}; NUM = None                                # NUM は単体の武装姿の機番。fleet.py の描き込みを使う印
def bore(o, p, rad, length, axis):                  # 部品の局所座標で丸穴をあける
    c = cyl("cutter", p, rad, length, D, axis, 0); me = c.data; me.transform(c.matrix_basis); c.matrix_basis = o.matrix_basis.copy(); m = o.modifiers.new("Bore", "BOOLEAN"); m.object = c; m.operation = "DIFFERENCE"; m.solver = "EXACT"
    k = len(o.data.polygons); bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.remove(m); assert len(d.polygons) > k, ("bore", nm(o)); o.data = d; bpy.data.objects.remove(c)
def dress(objs):
    global offset, n
    keep, k0 = offset, n; offset = V((0, 0, 0)); n = "trim"; done = []
    def on(o, fn):
        old = set(col.objects); fn()
        for q in set(col.objects) - old: q.matrix_basis = o.matrix_basis @ q.matrix_basis; (done.append(q), ROOT.__setitem__(q, o))
    AX = {"x": (1, 2, 0), "y": (0, 2, 1), "z": (0, 1, 2)}
    def pt(c, h, ax, s, u, v, d):                    # 面 ax の外へ d だけ離れた点。u, v は面の中の位置
        a, b, k = AX[ax]; p = [0, 0, 0]; p[a], p[b], p[k] = c[a] + u, c[b] + v, c[k] + s * (h[k] + d); return tuple(p)
    def sz(ax, w, l, d): a, b, k = AX[ax]; q = [0, 0, 0]; q[a], q[b], q[k] = w, l, d; return tuple(q)
    NV = {"x": X, "y": Y, "z": Z}
    def plate(o, c, h, ax, s, w, l, u=0, v=0, m=A, screws=True, t=9):   # 溝で縁取った一段高い板と、隅のねじ
        def f():
            box("Seam", pt(c, h, ax, s, u, v, 0), sz(ax, w + 6, l + 6, 5), D, 2); box("Panel", pt(c, h, ax, s, u, v, t / 2), sz(ax, w, l, t), m, 5)
            if screws: [cyl("Screw", pt(c, h, ax, s, u + a * (w / 2 - 14), v + b * (l / 2 - 14), t - 2.0), 5.5, 5, D, NV[ax], 1) for a in sides for b in sides]
        on(o, f)
    def vent(o, c, h, ax, s, w, l, u=0, v=0, k=3):   # 奥まった口と羽板
        on(o, lambda: (box("Vent bed", pt(c, h, ax, s, u, v, 1), sz(ax, w, l, 8), D, 4), [box("Slat", pt(c, h, ax, s, u, v + l * ((i + .5) / k - .5), 7), sz(ax, w - 18, l / k * .42, 6), G, 2) for i in range(k)]))
    def groove(o, c, h, ax, s, w, l, u=0, v=0): w, l = (3 if q <= 5 else q for q in (w, l)); on(o, lambda: box("Seam", pt(c, h, ax, s, u, v, 0), sz(ax, w, l, 3), D, 1))
    def trim(o, c, h, ax, s, w, l, u=0, v=0, m=G, t=10): on(o, lambda: box("Edge", pt(c, h, ax, s, u, v, t / 2 - 2), sz(ax, w, l, t), m, 3))
    def joint(o, h, s, r_):                          # 軸受の蓋。同心の輪、六つのボルト、金の芯
        e = s * h[2]
        on(o, lambda: (cyl("Race", (0, 0, e), r_ * .80, 10, G, Z, 3), cyl("Race in", (0, 0, e + s * 3), r_ * .60, 10, D, Z, 2), cyl("Boss", (0, 0, e + s * 7), r_ * .40, 10, G, Z, 3), cyl("Pin", (0, 0, e + s * 11), r_ * .20, 10, B, Z, 3), [cyl("Bolt", (r_ * .70 * cos(radians(a)), r_ * .70 * sin(radians(a)), e + s * 6), r_ * .06, 5, D, Z, 1) for a in range(30, 390, 60)]))
    leaf = [o for o in objs if nm(o) == "Arm leaf"]; OUTER = {max((o for o in leaf if (o.matrix_basis.translation.x > keep.x) == (s > 0)), key=lambda o: s * o.matrix_basis.translation.x) for s in sides} if leaf else set()
    for o in list(objs):
        if o.type == "MESH" and nm(o) in ("Sole", "Brace foot", "Track", "Shoe", "Wheel"): o.data.materials[0] = RB
        if o.type != "MESH": continue
        k = nm(o); lo_ = V([min(v.co[a] for v in o.data.vertices) for a in range(3)]); hi_ = V([max(v.co[a] for v in o.data.vertices) for a in range(3)]); c, h = (lo_ + hi_) / 2, (hi_ - lo_) / 2; j = 1 if o.matrix_basis.translation.x > keep.x else -1; U_ = o in UP; A_ = (o, c, h)
        if NUM and detail(o, k, c, h, 1 if (o.matrix_basis @ c).x > keep.x else -1, NUM, plate, vent, groove, trim, on, pt): continue
        if k in ("Hip", "Knee", "Elbow"): [joint(o, h, s, h[0]) for s in sides]
        elif k == "Shoulder out": [joint(o, h, s, h[0]) for s in sides]
        elif k == "Knee cap": o.data.materials[0] = G; on(o, lambda: [(cyl("Boss", (0, 0, s * h[2]), h[0] * .62, 8, D, Z, 2), cyl("Pin", (0, 0, s * (h[2] + 4)), h[0] * .34, 8, B, Z, 3), [cyl("Bolt", (h[0] * .8 * cos(radians(a)), h[0] * .8 * sin(radians(a)), s * h[2]), 4, 5, D, Z, 1) for a in range(45, 405, 90)]) for s in sides])
        elif k == "Chest strip": x = 1 if c[0] > 0 else -1; groove(*A_, "y", -1, 4, 250, -x * 14, 30); on(o, lambda: [cyl("Screw", pt(c, h, "y", -1, x * 12, z_, -3.5), 7, 8, G, Y, 1) for z_ in (150, 20, -70)])
        elif k == "Shutter case": [groove(*A_, "y", -1, 230, 4, 0, z_) for z_ in (18, -18)]; on(o, lambda: [cyl("Screw", pt(c, h, "y", -1, x * 116, z_, -1.5), 5, 4, G, Y, 1) for x in sides for z_ in (34, -34)])
        elif k == "Lock bearing": on(o, lambda: [cyl("Race", (s * h[0], 0, 0), 27, 8, G, X, 2) for s in sides])
        elif k == "Side armor": groove(*A_, "x", j, 340, 4, 0, -48); groove(*A_, "x", j, 4, 150, -90, -125); on(o, lambda: [cyl("Screw", pt(c, h, "x", j, y_, z_, -2.5), 7, 6, G, X, 1) for y_ in (-160, 160) for z_ in (175, -175)])
        elif k == "Door": plate(*A_, "y", 1, 150, 130, 0, 78); vent(*A_, "y", 1, 130, 84, 0, -78, 4); on(o, lambda: [cyl("Door hinge", (c[0] + j * (h[0] + 2), c[1] + h[1] - 4, c[2] + z_), 11, 54, G, Z, 3) for z_ in (-120, 0, 120)] + [box("Door grip", (c[0] - j * (h[0] - 14), c[1] + h[1] + 9, c[2]), (12, 18, 74), B, 4)])
        elif k == "Deck":
            for x in sides:                              # 上下の胴を導く先細りの案内。上の機体の腰に受けの輪
                if not U_: on(o, lambda x=x: cone("Guide pin", (x * 215, -120, h[2] + 11), 16, 9, 22, B))
            trim(*A_, "y", -1, 360, 10, 0, 0, G, 8); [on(o, lambda x=x: cyl("Lift eye", pt(c, h, "z", 1, x * 235, 150, 0), 14, 14, G, Z, 3)) for x in sides]
        elif k == "Cell": o.data.materials[0] = D; on(o, lambda: box("Cell face", pt(c, h, "y", -1, 0, 0, 0), (47, 9, 47), T, 3))   # 縁を暗く残し、光っても十六マスに見せる
        elif k == "Pelvis": [bore(o, (x * 215, -130, -h[2]), 18, 50, Z) if U_ else bore(o, (x * h[0], 118, 0), 20, 24, X) for x in sides]; [(plate(*A_, "y", -1, 90, 44, x * 195, 0, G, False), on(o, lambda x=x: cyl("Pin", pt(c, h, "y", -1, x * 195, 0, 10), 11, 8, B, Y, 2))) for x in sides]; vent(*A_, "y", 1, 200, 44, 0, 4, 2)
        elif k == "Upper arm":
            plate(*A_, "y", -1, 84, h[2] * .9, 0, h[2] * .3); vent(*A_, "y", -1, 70, 44, 0, -h[2] * .62, 2); plate(*A_, "y", 1, 84, h[2] * 1.1); groove(*A_, "x", -j, 150, 4, 0, -30)
        elif k in ("Breech", "Forearm"): plate(*A_, "x", -j, 150, 100, -30, 0); vent(*A_, "z", 1, 90, 70, 0, -30, 3); [(plate(*A_, "x", j, 158, 124, -40, 0), None)] if k == "Forearm" else None; trim(*A_, "y", -1, h[0] * 1.6, 12, 0, h[2] - 16, B, 8)
        elif k == "Arm leaf" and abs(o.matrix_basis.translation.x) > 0 and h[0] < 7 and not U_: on(o, lambda: marks(j, c[0] + j * (h[0] + .6), c[1] + 14, c[2], 160, "285")) if o in OUTER else None
        elif k == "Fold guard in": plate(*A_, "x", j, 158, 150, 0, 0, A, False); trim(*A_, "x", j, 14, 190, -83, 0, B, 8)
        elif k == "Sole" and U_: on(o, lambda: [cyl("Dock bar", (x * 70, h[1] - 3, 2), 9, 60, G, X, 2) for x in sides])   # 膝の棚の爪が掴む横棒
        elif k == "Stack": trim(*A_, "y", 1, h[0] * 1.8, 14, 0, 0, D, 4); trim(*A_, "x", j, h[1] * 1.7, 20, 0, 0, G, 8); [on(o, lambda s=s: cyl("Pin", pt(c, h, "y", 1, s * h[0] * .7, 0, 0), 9, 10, B, Y, 2)) for s in sides]; [(groove(*A_, "z", s, h[0] * 1.5, 4, 0, -h[1] * .45), groove(*A_, "z", s, 4, h[1] * .9, j * h[0] * .5, h[1] * .1)) for s in sides]
        elif k == "Thigh" and U_: plate(*A_, "x", j, 110, 150, 0, 10); vent(*A_, "y", 1, 110, 90, 0, 0, 4); trim(*A_, "y", -1, 150, 10, 0, -112, G, 10)
        elif k == "Shin" and U_: on(o, lambda: side("Shin plate", [(-h[1] - 26, -40), (-h[1] - 26, 62), (-h[1] + 4, 96), (-h[1] + 4, -92)], c[0] - 78, c[0] + 78, A, 10)); on(o, lambda: (box("Vent bed", (c[0], -h[1] - 27, 14), (96, 6, 54), D, 4), [box("Slat", (c[0], -h[1] - 31, 14 + t * 13), (74, 6, 11), G, 2) for t in sides])); plate(*A_, "x", j, 110, 120, 10, 0); plate(*A_, "y", 1, 130, 130)
        elif k == "Boot" and U_: groove(*A_, "y", -1, 5, 60); [plate(*A_, "y", -1, 74, 30, x * 56, -14, A, False) for x in sides]; [on(o, lambda x=x: cyl("Screw", pt(c, h, "y", -1, x * 56 + t * 22, -14, -2.0), 5, 5, G, Y, 1)) for x in sides for t in sides]; groove(*A_, "z", 1, 5, 120, 0, -100)
        elif k == "Shin" and not U_: [plate(*A_, "y", s, 120, 120, 0, 30) for s in (1,)]; [groove(*A_, "x", s, 170, 4, 0, -60) for s in sides]
        elif k == "Shin guard": plate(*A_, "y", -1 if o.matrix_basis.to_3x3().col[1].y > 0 else 1, 130, 120, 0, 34); vent(*A_, "y", -1 if o.matrix_basis.to_3x3().col[1].y > 0 else 1, 110, 46, 0, -74, 2)
        elif k == "Skirt": s = -1 if o.matrix_basis.to_3x3().col[1].y > 0 else 1; trim(*A_, "y", s, 84, 12, 0, h[2] - 26, G, 8); trim(*A_, "y", s, 84, 12, 0, -h[2] + 26, G, 8)
        elif k == "Brace": [trim(*A_, "x", s, 8, h[2] * 1.7, t * h[1] * .7, 0, G, 6) for s in sides for t in sides]
        elif k == "Pack cover": [groove(*A_, "y", 1, 4, 220, x * 135) for x in sides]
        elif k == "Head": on(o, lambda: (box("Brow", (0, -h[1] - 4, h[2] - 26), (h[0] * 1.94, 46, 44), A, 10), box("Roof", (0, -8, h[2] + 4), (h[0] * 1.5, h[1] * 1.7, 18), A, 7), box("Chin", (0, -h[1] - 4, -h[2] + 26), (h[0] * 1.1, 30, 44), A, 9), box("Seam", (0, -h[1] - 20, -h[2] + 26), (4, 4, 44), D, 1), [box("Seam", (x * h[0] * .5, -8, h[2] + 13), (4, h[1] * 1.5, 3), D, 1) for x in sides], [cyl("Screw", (x * h[0] * .84, -h[1] - 28, h[2] - 26), 6, 5, G, Y, 1) for x in sides]))
        elif k == "Face plate": on(o, lambda: moved(lambda: [cut(t, -h[1] - .6, y_, z_, w_, q) for t, y_, z_, w_, q in (("72", 84, 38, 74, 50), ("74", 84, -38, 74, 50), ("284", -44, 38, 160, 62), ("285", -44, -38, 160, 62))], M.Rotation(pi_, 4, "Y") @ M.Rotation(-pi_ / 2, 4, "Z"))); on(o, lambda: (box("Brow", (0, -h[1] - 6, 74), (300, 22, 52), A, 8), box("Chin", (0, -h[1] - 6, -84), (190, 22, 44), A, 8), box("Seam", (0, -h[1] - 18, -84), (4, 4, 44), D, 1), [cyl("Screw", (x * 134, -h[1] - 18, 74), 6, 5, G, Y, 1) for x in sides]))
        elif k == "True helm": groove(*A_, "z", 1, 3, 118, 62, 0); groove(*A_, "z", 1, 3, 118, -62, 0); trim(*A_, "y", -1, 206, 7, 0, -h[2] + 8, B, 5)
        elif k == "True cheek": s = 1 if c[0] > 0 else -1; groove(*A_, "x", s, 3, 96, -6, 4); on(o, lambda: [cyl("Screw", pt(c, h, "x", s, 34, z_, -2.0), 5.5, 5, D, X, 1) for z_ in (48, -48)])
        elif k == "Pauldron": j = 1 if c[0] > 0 else -1; on(o, lambda j=j: moved(lambda: marks(j, j * .6, 0, 0, 142, "284"), M.Translation(V((c[0], c[1] - h[1], c[2] + 2))) @ M.Rotation(-j * pi_ / 2, 4, "Z"))); trim(*A_, "z", 1, 80, 8, 0, 0, B, 5)
        elif k == "Crown" and U_: groove(*A_, "y", -1, 3, 62, 0, 8); trim(*A_, "y", -1, 30, 7, 0, -36, B, 5); groove(*A_, "z", 1, 3, 96)
        elif k == "Ear bracket": on(o, lambda: [cyl("Screw", pt(c, h, "x", j, y_, 0, -2.0), 5.5, 5, D, X, 1) for y_ in (-40, 40)])
        elif k == "Gorget": groove(*A_, "y", -1, 3, 60, -62, -6); groove(*A_, "y", -1, 3, 60, 62, -6)
        elif k == "Collar wing": groove(*A_, "z", 1, 3, 250)
        elif k == "Ear": on(o, lambda: [cyl("Screw", (j * (h[0] + 1), t * h[1] * .8, -h[2] * .78), 5, 5, D, X, 1) for t in sides])
        elif k == "Shell back": plate(*A_, "y", 1, 220, 100, 0, 40); vent(*A_, "y", 1, 200, 56, 0, -66, 3)
        elif k == "Blade root": on(o, lambda: [cyl("Pin", (s * h[0], 0, z_), 12, 10, B, X, 3) for s in sides for z_ in (-44, 44)])
        elif k in ("Arm link", "Hip slide", "Thigh rod", "Shin rod", "Arm sleeve"):
            e = h[2] - 9; on(o, lambda: box("Wiper", (0, 0, -e if k == "Arm sleeve" else e), (h[0] * 2 + 8, h[1] * 2 + 8, 12), B if k == "Thigh rod" else D, 3))
            if k in ("Arm link", "Hip slide"): on(o, lambda: [(cyl("Lock boss", (0, s * h[1], h[2] - 34), 15, 8, D, Y, 2), cyl("Lock pin", (0, s * (h[1] + 5), h[2] - 34), 8, 8, B, Y, 2)) for s in sides])   # 段ごとの止めピン
        elif k == "Girdle latch": on(o, lambda: [cyl("Screw", (x * 66, h[1], 0), 9, 8, D, Y, 2) for x in sides])
        elif k == "Knee shelf": [on(o, lambda s=s: box("Stop", (j * (h[0] - 8), s * (h[1] - 14), -10), (14, 20, 10), B, 2)) for s in sides]
    offset, n = keep, k0; return done
