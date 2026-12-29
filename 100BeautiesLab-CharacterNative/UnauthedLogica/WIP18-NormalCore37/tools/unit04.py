"""7274IS04 の六脚。derive.py から、その変数のまま実行される。05 の頭と胴を使い、腕と二本の脚を外して、胴の両脇に三本ずつ脚を寝かせる。
胴が前へ 90 度倒れると、寝ていた脚が真下を向く。頭は首の筒で前へ出たまま水平を保つ。座標は断りが無ければコアの姿 (mm)。"""
R_ = M.Rotation; Yh, Zh, O_ = V((0, 1, 0)), V((0, 0, 1)), V((0, 0, 174.7)); YC, ZC, BY, BO = 60, 405, -14, V((0, 7, 93.8))      # 胴の中心の行き先、首の軸の高さ、首の玉から頭の中心まで
def about(p, ax, deg): return M.Translation(p) @ R_(rad(deg), 4, ax) @ M.Translation(-V(p))
kids = lambda *ks: {b.name for k in ks for b in (arm.data.bones[k], *arm.data.bones[k].children_recursive)}
CAPS = {"Guide021": -1, "Guide036": 1}; caps = [o for o in obs() if bone(o) in CAPS and ("cap" in o.name.lower()) and not o.name.startswith("Pin")]
gone = kids("leftShoulder", "rightShoulder", "leftUpperLeg", "rightUpperLeg") | {"Guide005", "Guide006", "Guide009", "Guide010", "Guide011", "Guide012", *(b.name for b in arm.data.bones if b.name.startswith(("Lid ", "Cap in", "Link shoulder")))}
for o in [o for o in obs() if o not in caps and (bone(o) in gone or o.name.startswith(("Pin shoulder", "Rail shoulder", "Pin vent", "Lid bay wall", "Shoe antenna", "V2_frame foot")) or bone(o).startswith(("Door sleeve", "Door carriage", "Door hinge")))]: bpy.data.objects.remove(o)
# ---- 動き：胴・頭・背中の扉
E1 = {b: P[1][b].inverted() for b in P[1]}; zG = {f: (P[f]["Guide007"] @ E1["Guide007"] @ O_).z for f in P}; old_ = P; uu = lambda f: (f - 1) / 87
stay = {b.name for b in arm.data.bones if b.name.startswith(("Door ", "Gate "))}; HD = kids("head"); hc0 = lambda f: P[f]["Guide001"] @ E1["Guide001"] @ V((0, -7, 270)); BZ1 = hc0(1).z - BO.z - zG[1]
def ball(f): u = uu(f); a0 = hc0(f).z - BO.z - zG[f]; return V((0, BY, a0 + (253 - a0) * ease(u, .2, .44)))      # 首の玉。胴の中心から
def tilt(f): return R_(rad(90 * ease(uu(f), .2, .52)), 4, "X")
low = {}; vs = [(bone(o), np.array([(rest(o) @ v.co)[:] for v in o.data.vertices])) for o in obs() if bone(o) not in HD and o not in caps]
Q = {f: {} for f in P}
for f in P:
    T0 = M.Translation((0, 0, -zG[f])); Rt = tilt(f); u = uu(f); W = {}
    for b in P[f]:
        w = T0 @ P[f][b]
        if b in stay:                                  # 扉は振らずに、閉じた位置から開いた位置へまっすぐ滑る
            a, z = M.Translation((0, 0, -zG[1])) @ P[1][b], M.Translation((0, 0, -zG[88])) @ P[88][b]; assert (a.to_3x3() @ z.to_3x3().inverted()).to_quaternion().angle < .03 or abs((a.to_3x3() @ z.to_3x3().inverted()).to_quaternion().angle - 2 * math.pi) < .03, b
            w = M.Translation((z.translation - a.translation) * ease(u, 0, .22)) @ a
        W[b] = Rt @ w
    low[f] = min(float((v @ np.array(W[b])[2, :3]).min() + W[b][2][3]) for b, v in vs); z = -low[f] if u > .05 else zG[f] + (-low[f] - zG[f]) * ease(u, 0, .05); z += (ZC - 131) * ease(u, .6, 1.); z = z if f < 88 else ZC
    TC = M.Translation((0, YC * ease(u, .2, .6), z)); hw = TC @ Rt @ ball(f) + BO - V((0, 0, 0))
    for b in W: Q[f][b] = TC @ W[b] if b not in HD else M.Translation(hw - hc0(f)) @ P[f][b]
    Q[f]["_T"] = TC @ Rt @ T0
for f in P: Q[f][0] = Q[f].pop("_T")
TT = {f: Q[f].pop(0) for f in P}
def key(names):                                        # 決めた姿 P から、骨の鍵を 205 コマに打つ
    A = MM @ arm.matrix_world; Ai = A.inverted()
    for k in names:
        b, pb = arm.data.bones[k], arm.pose.bones[k]; pb.rotation_mode = "QUATERNION"; ml = b.matrix_local; prev = None; seq = {}
        for f in P:
            m = Ai @ P[f][k] @ A @ ml; m = m if not b.parent else (b.parent.matrix_local.inverted() @ ml).inverted() @ (Ai @ P[f][b.parent.name] @ A @ b.parent.matrix_local).inverted() @ m
            m = m if b.parent else ml.inverted() @ m; q = m.to_quaternion().normalized()
            if prev and prev.dot(q) < 0: q.negate()
            prev = q; seq[f] = (m.to_translation(), q)
        for f in range(1, 206): pb.location, pb.rotation_quaternion = seq[f if f <= 88 else 206 - f if f >= 118 else 88]; pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
P = Q; S88 = P[88]; key(["hips", *sorted(stay, key=lambda k: len(arm.data.bones[k].parent_recursive)), "head"])
for f in (1, 30, 60, 88):
    D_ = deform(f)
    for b in ("Guide001", "Guide002", "Guide015", "Door A L", "Guide050"): e_ = max((D_[b] @ p - P[f][b] @ p).length for p in (V((0, 0, 0)), V((100, 100, 500)))); assert e_ < .05, (f, b, e_)
# ---- 新しい骨と部品
def newbone(name, parent, p, W):                       # W(f)=コアの姿からコマ f の姿への行列
    h = P[1][parent].inverted() @ V(p); Ai = (MM @ arm.matrix_world).inverted(); sc.frame_set(1); bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT"); e = arm.data.edit_bones.new(name); e.head = Ai @ h; e.tail = Ai @ (h + V((0, 0, 12))); e.parent = arm.data.edit_bones[parent]; e.use_connect = False; bpy.ops.object.mode_set(mode="OBJECT")
    B1 = P[1][parent].copy()
    for f in P: P[f][name] = W[f] @ B1
    key([name])
def part(name, bm, mt, b): bm.transform(S88[b] @ P[1][b].inverted()); return add(f"04 {name}", bm, mt, b)
def loft(secs):
    bm = bmesh.new(); L_ = [[bm.verts.new(p) for p in s] for s in secs]
    for A, B in zip(L_, L_[1:]):
        for i in range(len(A)): bm.faces.new((A[i - 1], A[i], B[i], B[i - 1]))
    bm.faces.new(L_[0]); bm.faces.new(L_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def lathe(prof, c, ax, seg=48, cut=None):      # prof=[(半径, 軸方向)…] を軸のまわりに回す (閉じた断面)
    bm = bmesh.new(); u = ax.orthogonal().normalized(); w = ax.cross(u); R_ = []
    for i in range(seg):
        d = u * cos(2 * math.pi * i / seg) + w * sin(2 * math.pi * i / seg); R_.append([bm.verts.new(c + d * (q - (cut if cut and i % 4 == 0 and q > WR - .5 else 0)) + ax * h) for q, h in prof])
    for A, B in zip(R_, R_[1:] + R_[:1]):
        for j in range(len(prof)): bm.faces.new((A[j], A[j - 1], B[j - 1], B[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def cyl(c, ax, r, h, c_=1.2, hole_=0): ax = V(ax).normalized(); return lathe([(r - c_, -h), (r, -h + c_), (r, h - c_), (r - c_, h), (max(hole_, .5), h), (max(hole_, .5), -h)], V(c), ax, 40)
# 首。胴の中にしまってある三段の筒が前へ伸び、先の玉が頭を下から支える
FT = {f: TT[f] @ M.Translation((0, 0, zG[1])).inverted() @ M.Translation((0, 0, zG[1])) for f in P}; along = {f: ball(f).z for f in P}
T1 = lambda f, d: TT[f] @ M.Translation((0, 0, zG[f] - zG[1] + d)); c0 = V((0, BY, zG[1] + BZ1))
newbone("Neck base", "Guide000", c0, {f: T1(f, (along[f] - along[1]) / 3) for f in P}); newbone("Neck outer", "Neck base", c0, {f: T1(f, (along[f] - along[1]) * 2 / 3) for f in P}); newbone("Neck inner", "Neck outer", c0, {f: T1(f, along[f] - along[1]) for f in P})
tb = lambda r, r1, z0, z1: lathe([(r - 1, z0), (r, z0 + 1), (r, z1 - 1), (r - 1, z1), (r1, z1), (r1, z0)], V((0, BY, 0)), Zh, 40)
part("Neck base", tb(15.4, 13, c0.z - 118, c0.z - 20), "v2_ivory", "Neck base"); part("Neck outer", tb(12.6, 10.4, c0.z - 108, c0.z - 12), "v2_joint", "Neck outer"); part("Neck inner", tb(10, 8, c0.z - 112, c0.z - 3), "v2_steel", "Neck inner"); part("Neck ball", lathe([(11 * math.sin(rad(a)) or .3, -11 * math.cos(rad(a))) for a in range(4, 180, 8)], c0, Zh, 32), "v2_violet", "Neck inner")
part("Neck post", cyl(c0 + V((0, 0, 24)), Zh, 7, 16), "v2_joint", "Guide001")
for sd, s in (("L", 1), ("R", -1)):                    # 背中の扉は、裏の棒でまっすぐ出し入れする
    part(f"Door slide {sd}", cyl(V((s * 46, 108, 125)), Yh, 3, 40), "v2_steel", f"Door A {sd}")
    slab_ = lambda x0, x1, y0, y1, z0, z1: loft([[V((s * ((x0 + x1) / 2 + x), (y0 + y1) / 2 + y, z)) for x, y in rrect(x1 - x0, y1 - y0, 1)] for z in (z0, z1)])
    part(f"Bulkhead {sd}", slab_(41, 72, -58, 78, 186, 189), "v2_ivory", "Guide015"); part(f"Bulkhead top {sd}", slab_(.5, 40.5, 47, 78, 186, 189), "v2_ivory", "Guide015")
    b_ = "Guide008" if s > 0 else "Guide007"; newbone(f"Bay {sd}", b_, (s * 85, 0, 145), {f: P[f][b_] @ P[1][b_].inverted() @ M.Translation(Zh * 44 * ease(uu(f), .26, .46)) for f in P})      # 頭が抜けた跡を、内側から上がる板がふさぐ
    part(f"Bay wall {sd}", slab_(74, 77, -43, 74, 104, 184), "v2_ivory", f"Bay {sd}")
def sph_(x0, x1, y0, y1, zi, SR=173.6, k=14):          # 球の下の面に沿った板。zi=内側の平らな面
    bm = bmesh.new(); xs, ys = np.linspace(x0, x1, k), np.linspace(y0, y1, k); G_ = [[bm.verts.new((x, y, 174.7 - math.sqrt(SR * SR - x * x - y * y))) for x in xs] for y in ys]; J_ = [[bm.verts.new((x, y, zi)) for x in xs] for y in ys]
    for i in range(k - 1):
        for j in range(k - 1): bm.faces.new((G_[i][j], G_[i + 1][j], G_[i + 1][j + 1], G_[i][j + 1])); bm.faces.new((J_[i][j], J_[i][j + 1], J_[i + 1][j + 1], J_[i + 1][j]))
        for a, b in (((i, 0), (i + 1, 0)), ((i, k - 1), (i + 1, k - 1)), ((0, i), (0, i + 1)), ((k - 1, i), (k - 1, i + 1))): bm.faces.new((G_[a[0]][a[1]], G_[b[0]][b[1]], J_[b[0]][b[1]], J_[a[0]][a[1]]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
part("Tail armour", sph_(-46, 46, -40, 38, 16.6), "v2_ivory", "Guide050")
for x in (-16, 0, 16): part(f"Tail line {x}", sph_(x - 2, x + 2, -26, 24, 10, 174.3, 8), "v2_brass", "Guide050")
def carve(o, co, no):                                  # コアの座標の平面から no の側を落とし、切り口に別の面でふたをする (元の面の法線と縁は触らない)
    T = P[1][bone(o)] @ rest(o); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(T); mi = max((f.material_index for f in bm.faces), key=[f.material_index for f in bm.faces].count)
    q = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=co, plane_no=no, clear_outer=True, dist=1e-4); e = [[v.co.copy() for v in x.verts] for x in q["geom_cut"] if isinstance(x, bmesh.types.BMEdge)]
    lid = bmesh.new(); [lid.edges.new([lid.verts.new(p) for p in x]) for x in e]; bmesh.ops.remove_doubles(lid, verts=lid.verts, dist=.02); bmesh.ops.triangle_fill(lid, edges=lid.edges, use_beauty=True, normal=no)
    dl = bm.verts.layers.deform.verify(); w0 = dict(next(v for v in bm.verts if v[dl].items())[dl].items())
    for f in lid.faces:
        vs_ = [bm.verts.new(v.co) for v in f.verts]; g = bm.faces.new(vs_)
        for v in vs_:
            for k, x in w0.items(): v[dl][k] = x
        g.material_index = mi; g.normal_update()
        if g.normal.dot(no) < 0: g.normal_flip()
    print("DERIVE carve", o.name, len(e), len(lid.faces)); lid.free(); bm.transform(T.inverted()); bm.to_mesh(o.data); bm.free()
# 上の枠。05 では頭の下に隠れる粗い面が、04 では胴の正面に見える。同じ場所・同じ太さで、なめらかな枠に作り直す
bpy.data.objects.remove(bpy.data.objects["V2_rail top"]); sec = lambda a0, a1, z0, z1, r=2.2: [((a0 + a1) / 2 + p, (z0 + z1) / 2 + q) for p, q in rrect(a1 - a0, z1 - z0, r)]; XS = np.linspace(-111, 111, 45); ip = lambda x, *v: float(np.interp(abs(x), (0, 45, 70, 98, 111), v))
part("Rail front", loft([[V((x, y, z)) for y, z in sec(ip(x, -101.5, -105, -110.5, -111, -104), ip(x, -78, -78, -74, -72, -76), ip(x, 208.5, 208.5, 209.5, 212, 214), ip(x, 222.5, 225.5, 228.5, 229.5, 228))] for x in XS]), "v2_joint", "Guide015")
for s in (1, -1): part(f"Rail side {s}", loft([[V((s * x, y, z)) for x, z in sec(a0, a1, z0, 229, 1.6)] for y, a0, a1, z0 in ((-80, 100, 111, 222), (-62, 103, 111, 224.5), (54, 103, 111, 224.5), (62, 99, 111.5, 214), (97, 99, 111.5, 214), (99, 100, 110.5, 215))]), "v2_joint", "Guide015")
o = bpy.data.objects["V2_rail bottom"]; T = P[1][bone(o)] @ rest(o); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(c.x) > 97 and c.y > -82 for c in (T @ v.co for v in f.verts))], context="FACES"); bm.to_mesh(o.data); bm.free()      # 横に残る細い切れ端
# 脚。横は n (外向き)、w (隣の脚の方)、y (足先が前 -y、膝が後ろ +y)
A1, SPL, L0 = 46, 9, -83; LEG6 = ((8, 26), (-15, 6), (-38, 4))      # (寝ている緯度, 立つ時に足す向き)
for s, sd in ((1, "L"), (-1, "R")):
    base = "Guide008" if s > 0 else "Guide007"; F = {f: P[f][base] @ P[1][base].inverted() for f in P}
    for i, (la, yw) in enumerate(LEG6):
        g = f"{sd}{i}"; n_ = V((s * math.cos(rad(la)), 0, math.sin(rad(la)))); ax = Yh.cross(n_); w_ = ax if ax.z > 0 else -ax; at = lambda r, w, y: V((0, 0, 174.7)) + n_ * r + w_ * w + Yh * y
        H, K, A_ = at(113.5, 0, -56), at(113.5, 0, 60), at(138, 0, L0 + 8); c = n_.cross(Zh if i == 0 else -Zh).normalized(); hip, th_, shin, st, foot = {}, {}, {}, [{}, {}, {}], {}
        for f in P:
            u = uu(f); al = A1 * ease(u, .42, .76); hip[f] = F[f] @ about(H, c, yw * ease(u, .5, .82)); th_[f] = hip[f] @ about(H, ax, al); sp = SPL * ease(u, .42, .76); shin[f] = th_[f] @ about(K, ax, -al - sp); dn = (shin[f].to_3x3() @ -Yh).z
            e = max(0, ((shin[f] @ A_).z - 8) / -dn) if dn < -.9 else 0
            for j in range(3): st[j][f] = shin[f] @ M.Translation(-Yh * e * (j + 1) / 3)
            foot[f] = st[2][f] @ about(A_, ax, sp)
        print("DERIVE leg", g, "ext", round(e, 1), "knee", [round(x) for x in shin[88] @ K], "foot", [round(x) for x in foot[88] @ A_])
        newbone(f"Hip {g}", base, H, hip); newbone(f"Thigh {g}", f"Hip {g}", H, th_); newbone(f"Shin {g}", f"Thigh {g}", K, shin); pa = f"Shin {g}"
        for j in range(3): newbone(f"Shin {g} {j}", pa, K, st[j]); pa = f"Shin {g} {j}"
        newbone(f"Foot {g}", pa, A_, foot)
        if i == 0:                                     # 肩の覆いは股の軸が持ち、脚と一緒に前へ向く
            for o in [o for o in caps if CAPS.get(bone(o)) == s]:
                if o.name.startswith("Armour"): carve(o, at(0, 24.5, 0), -w_)
                b = bone(o); me = o.data; T = M.Translation((s * 1.6, 0, 0)) @ P[1][b] @ rest(o); me.transform(o.matrix_world.inverted() @ MM.inverted() @ P[1][f"Hip {g}"].inverted() @ T); o.vertex_groups[b].name = f"Hip {g}"; me.update(); q = P[1][f"Hip {g}"] @ MM @ o.matrix_world; print("DERIVE cap", o.name, round(max((q @ v.co - O_).length for v in me.vertices), 2))
        rr = lambda hr, hw, r, r0=138, w0=0: [(r0 + x, w0 + y) for x, y in rrect(2 * hr, 2 * hw, r)]; ext = lambda P0, y0, y1, k=1.: loft([[at(138 + (r - 138) * q, w * q, y) for r, w in P0] for y, q in ((y0, .95), (y0 + k, 1), (y1 - k, 1), (y1, .95))])
        def shell(hr, hw, t, y0, y1): o_ = rr(hr, hw, 4); q_ = rr(hr - t, hw - t, 3); return loft([[at(r, w, y) for r, w in p] for p, y in ((o_, y0), (o_, y1), (q_, y1), (q_, y0 + 1), (o_, y0))][:4])
        if i == 2: carve(bpy.data.objects["V2_rail bottom"], at(0, -25, 0), w_)
        part(f"Flank {g}", loft([[at(r, w * q, y) for r, w in rr(2, 20.5, 1.2, 101)] for y, q in ((-70, .8), (-64, 1), (66, 1), (72, .8))]), "v2_ivory", base)
        part(f"Hip mount {g}", loft([[at(r, w, y) for r, w in rr(9, 9, 2, 95, -4 if i == 0 else 0)] for y in (-66, -46)]), "v2_joint", base); part(f"Hip {g}", cyl(H, ax, 9, 17), "v2_violet", f"Hip {g}")
        for j in (-1, 1): part(f"Thigh side {g}{j}", loft([[at(r, j * 18.5 + w, y) for r, w in rr(q, 1.3, .8, 113.5, 0)] for y, q in ((-65, 5), (-60, 8.5), (64, 8.5), (69, 5))]), "v2_steel", f"Thigh {g}")
        part(f"Thigh {g}", loft([[at(113.5 + (r - 113.5) * q, w * q, y) for r, w in rr(8, 15, 3, 113.5)] for y, q in ((-44, .9), (-42, 1), (46, 1), (48, .9))]), "v2_ivory", f"Thigh {g}"); part(f"Thigh line {g}", loft([[at(r, w, y) for r, w in rr(.5, 2, .4, 105.2)] for y in (-38, 42)]), "v2_brass", f"Thigh {g}")
        part(f"Knee {g}", cyl(K, ax, 9, 16.6), "v2_violet", f"Shin {g}")
        part(f"Shin {g}", ext(rr(12.5, 22, 4), -61, 72), "v2_ivory", f"Shin {g}")
        SR = 173.7; Y_ = np.linspace(-60, 72, 23)      # 外の装甲。コアでは球の面、立つと脛の丸い覆い
        def arm_(hw, lift, inner, ys=Y_, w0=0): return loft([[at(inner, w0 - hw, y), *[at(math.sqrt((SR + lift) ** 2 - y * y - (w0 + x) ** 2), w0 + x, y) for x in np.linspace(-hw, hw, 9)], at(inner, w0 + hw, y)] for y in ys])
        part(f"Shin armour {g}", arm_(22, 0, 150.6), "v2_ivory", f"Shin {g}"); part(f"Shin line {g}", arm_(2.2, .7, 160, np.linspace(-34, 58, 17)), "v2_brass", f"Shin {g}"); part(f"Shin knot {g}", arm_(12, .8, 160, np.linspace(-46, -36, 4)), "v2_violet", f"Shin {g}")
        for j, (hr, hw, mt) in enumerate(((10, 18.5, "v2_ivory"), (7.6, 15, "v2_ivory"), (5, 11, "v2_ivory"))): part(f"Shin stage {g}{j}", ext(rr(hr, hw, 3.4), -61, 58), mt, f"Shin {g} {j}")
        ro, ri = rr(12.5, 22, 7), rr(7, 14.5, 4); part(f"Ankle ring {g}", loft([[at(r, w, y) for r, w in p] for p, y in ((ro, -62), (ro, -68), (ri, -68), (ri, -62))] + [[at(r, w, -62) for r, w in ro]]), "v2_cyan", f"Shin {g} 2"); part(f"Ankle stem {g}", ext(rr(5, 11, 3.4), -76, -60), "v2_joint", f"Shin {g} 2")
        part(f"Foot {g}", loft([[at(138 + (r - 138) * q, w * q, y) for r, w in rr(13, 23, 4)] for y, q in ((L0, .94), (L0 + 1.5, 1), (L0 + 7, 1), (L0 + 13, .7))]), "v2_dark", f"Foot {g}")
# ---- 番号。05 の番号と、開いた出力の印 (◇) を外す。元の部品は、立っていた時の姿で面に合わせる
S88 = old_[88]; put = lambda nm, ring, d, mt, b, pl, lo=-1.: add(f"04 {nm}", detail.slab([flat(ring)], pl, lo, d, min(.8, abs(d) * .25), 5), mt, b); box = lambda x0, z0, w, h, r=2: [(x + x0, z + z0) for x, z in rrect(w, h, r)]
brd = front(["V2_breast display"], "y"); put("Breast blank", box(23, 533, 32, 25), -.04, "v2_black", "Guide019", brd, -.8)
plt = front(["V2_number plate"], "y")
for i in range(3): put(f"Brow vane {i}", box(0, 688 + (i - 1) * 6, 44, 3.4, 1.2), 1.6, "v2_light", "Guide001", plt, -.5)
plate("V2_helmet B", 5, 47, -34, -1, text(n, 21, 38), "Guide001")
for o in [o for o in obs() if o.name.startswith(("V2_ear1", "V2_ear-1", "V2_ear slots"))]:      # 耳を少し沈めて、閉じた肩の型番に触れないようにする
    T = P[1][bone(o)] @ rest(o); o.data.transform(T.inverted() @ M.Translation((4.5 if "-1" in o.name else -4.5, 0, 0)) @ T)
S88 = P[1]; relabel("LTI_V2_L cap", "Armour L cap G036", f"AM-LG 7274IS{n}", 0, deep=1.2)
drop("V2_no 05", "V2_no 05 2", "Seat no 05", "LTI_V2_helmet B", *[o.name for o in obs() if o.name.startswith("V2_motif od")])
S88 = P[88]

