"""バスドライバ系 (540・541・240・241・244・760)。上半分の8枚の帯が巻きをほどいて平らな床になり、下半分の4輪が腕で外へ出る。
帯は Y 軸まわりの角度 th (上=0、左右 90) と前後の角度 ph (前が正) で表す。"""
from limb import *
SPEC = {"540": dict(end="curl"), "541": dict(end="lip"), "240": dict(end="curl", split=1), "241": dict(end="lip", split=1, claw=(1, -1)), "244": dict(end="lip", split=1), "760": dict(end="hook", split=1),
    "245": dict(end="lip", port=1, claw=(1, 0), tall=30, P=(106, 88))}                       # 両端に2段の口。片側だけの許可と、向きの矢印
PHI, MID, TIP = 40, 61, 83                           # 帯の端、折れ目、先の終わり
END = dict(curl=(14, 90), lip=(-45, 155), hook=(-20, 50))  # 帯の端の2節の折れ角。lip=平らに伸ばし、先を裏へ畳む
def bd(th, ph): th, ph = rad(th), rad(ph); return V((sin(th) * cos(ph), -sin(ph), cos(th) * cos(ph)))
def strip(t0, t1, p0, p1, j, g=GAP / 2, m=14):          # 帯の輪郭 (th0..th1, ph0..ph1)
    w = lambda ph: math.degrees(g / (R * cos(rad(ph)))); e = math.degrees(g / R); P = np.linspace(p0 + e, p1 - e, m); f = lambda t, p: bd(j * t, p)
    return [f(t0 + w(p), p) for p in P] + [f(t1 - w(p), p) for p in P[::-1]]
def lathe(P, n=56):                                    # (半径, 高さ) の閉じた輪郭を Z まわりに回す
    bm = bmesh.new(); K = [[bm.verts.new((r * cos(2 * math.pi * i / n), r * sin(2 * math.pi * i / n), z)) for i in range(n)] if r > 1e-6 else [bm.verts.new((0, 0, z))] * n for r, z in P]
    for a, b in zip(K, K[1:] + K[:1]):
        for i in range(n):
            k = (i + 1) % n; q = list(dict.fromkeys((a[i], a[k], b[k], b[i])))
            if len(q) > 2: bm.faces.new(q)
    return bm
def rot(F0_, F1_): f = lambda F: M((F[0], F[1], F[0].cross(F[1]))).transposed(); return f(F1_) @ f(F0_).transposed()
def frm(a, b): a = V(a).normalized(); b = V(b); return a, (b - a * b.dot(a)).normalized()
def fold(c, ax, k, end, hold, g):                      # 車輪が下を通る間は上げておき、最後に決まった角度へ下ろす
    K = [(0, (0,)), (.40 + .08 * g, (0,)), (.62 + .06 * g, (hold,)), (.90 - .04 * g, (hold,)), (1 - .05 * g, (end,))]; return lambda u: about(c, ax, rad(k * path(K, u)[0]))
def build(n):
    S = SPEC[n]; un = Unit(n); wheels = []; un.trunk((0, 0, 0), (0, 0, 40)); add = un.add; H = headline(GAP); LK = lambda *q: un.links.add(frozenset(q)); s_ = 20 if S.get("split") else 9; up_ = S.get("tall", 0); PX = S.get("P", (94, 66) if S.get("split") else (88, 66)); WX = 144 if S.get("split") else 133
    headset(un, (112 + up_, .0, .26), -60 - up_, 3.4); add("Neck sleeve", tube((0, 0, 27), (0, 0, 66), 17.6, 23), "joint", "chest")
    for a in (45, 135, 225, 315): add(f"Frame arm {a}", box((61 + up_ / 2, 0, 47), (82 + up_, 26, 24), 2), "dark", "chest", tf=Z(a))
    for k in (-1, 1):                                  # 床の付け根を支える前後の柱と灯
        add(f"Spine post {k}", join(box((0, k * 98, 90), (14 if S.get("port") else 24, 12, 52), 2), box((0, k * 66, 65), (20, 92, 8), 2)), "joint", "chest")
        lb = un.bone(f"Lamp{'F' if k < 0 else 'B'}", "chest", slide((0, 0, 60), .72, .84), (0, k * 116, 40)); LK("chest", lb); add(f"Lamp sleeve {k}", tube((0, k * 116, 60), (0, k * 116, 70), 4.4, 9), "joint", "chest")
        add(f"Lamp stalk {k}", join(rod((0, k * 116, 4), (0, k * 116, 68), 4), rod((0, k * 114, 6), (0, k * 160, 6), 4)), "steel", lb)
        c = V((0, k, 0)); x, z = V((1, 0, 0)), V((0, 0, 1)); add(f"Lamp {k}", patch([c * cos(rad(6.4)) + (x * cos(t) + z * sin(t)) * sin(rad(6.4)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)], 16), "cyan" if k < 0 else "gold", lb)
    # ---- 床：片側4枚。内側から順に蝶番でつながり、22.5°ずつ起きて平らになる
    Hx = lambda j: [V((j * abs(p[0]), p[1])) for p in H if p[0] >= 0]
    if S.get("port"):
        for y in (-98, 98): add(f"Wing guide {y}", box((0, math.copysign(97.75, y), 74), (2 * s_ + 12, 9.5, 12), 1), "joint", "chest"); [add(f"Wing rest {k}{y}", box((k * 13, y, 101.75), (8, 8, 51.5), 1), "steel", "Wing" + ("R" if k < 0 else "L")) for k in (-1, 1)]
    else:                                              # 左右へ開いても、床の棒が柱の受けに入ったまま残る
        for y in (-98, 98): add(f"Wing guide {y}", box((0, y, 112), (2 * s_ + 12, 12, 12), 1), "joint", "chest"); [add(f"Wing rest {k}{y}", box((k * 11, y, 120.5), (12, 8, 14), 1), "steel", "Wing" + ("R" if k < 0 else "L")) for k in (-1, 1)]
    for j in (-1, 1):
        s = "R" if j < 0 else "L"; W = un.bone("Wing" + s, "chest", slide((j * s_, 0, 0), .10, .30), (0, 0, 120)); LK("chest", W); pa = W
        for y in (-98, 98): add(f"Wing rail {s}{y}", box((j * 24, y, 74 if S.get("port") else 112), (44, 8, 8), 1), "steel", W)
        for i in range(4):
            t0, t1 = 22.5 * i, 22.5 * (i + 1); rp = (118, 151, 171, 171)[i]; pv = V((j * rp * sin(rad(t0)), 0, rp * cos(rad(t0)))); nm = f"{s}{i}"
            b = un.bone("Lane" + nm, pa, spin(pv, (0, 1, 0), -j * (11.25 if i == 0 else 22.5), .16 + .05 * i, .46 + .05 * i), pv); LK(pa, b); pa = b
            if i == 0: outs = [strip(t0, t1, math.degrees(math.asin((81 + GAP * .9) / R)), PHI, j), strip(t0, t1, -PHI, -math.degrees(math.asin((81 + GAP * .9) / R)), j)]
            elif i == 1:                               # 頭の穴を避けたコの字
                w = lambda ph: math.degrees(GAP / 2 / (R * cos(rad(ph)))); e = math.degrees(GAP / 2 / R); y0 = 81 + GAP; pc = math.degrees(math.asin(y0 / R)); cor = sorted((up(p.x, p.y).normalized() for p in Hx(j) if abs(math.degrees(math.asin(p.x / math.sqrt(R * R - p.y ** 2)))) > t0 + .8), key=lambda d: d.y)
                outs = [[bd(j * (t0 + w(p)), p) for p in np.linspace(PHI - e, pc, 4)] + cor + [bd(j * (t0 + w(p)), p) for p in np.linspace(-pc, -PHI + e, 4)] + [bd(j * (t1 - w(p)), p) for p in np.linspace(-PHI + e, PHI - e, 20)]]
            else: outs = [strip(t0, t1, -PHI, PHI, j, m=20)]
            for k, o in enumerate(outs): add(f"Lane {nm}{k}", patch(o, 7, floor=roof_thin if i < 2 else None), "ivory", b)
            tm = j * (t0 + 11.25); ex = V((cos(rad(tm)), 0, -sin(rad(tm))))
            for k, ang in ((1, END[S["end"]]), (-1, END["lip"])):          # k=1 前、-1 後ろ
                q = b
                for g_, (p0, p1) in enumerate(((PHI, MID), (MID, TIP))[:1 if S.get("port") else 2]):
                    c = bd(tm, k * p0) * (R - 5); q2 = un.bone(f"{'Front' if k > 0 else 'Rear'}{g_}{nm}", q, fold(c, ex, k, ang[g_], (-42, 45)[g_], g_) if k > 0 and S["end"] != "lip" else spin(c, ex, k * ang[g_], .40 + .08 * g_, .64 + .08 * g_), c); LK(q, q2); q = q2
                    add(f"{'Front' if k > 0 else 'Rear'} {g_}{nm}", patch(strip(t0, t1, *sorted((k * p0, k * p1)), j, m=8), 5), "violet" if g_ and k > 0 and S["end"] == "curl" else "ivory", q); wd = 17 * cos(rad(p0)); add(f"{'Front' if k > 0 else 'Rear'} pin {g_}{nm}", rod(c - ex * wd, c + ex * wd, 2.2), "brass", q)
                if S.get("port"):                      # 下の段の口：帯の裏の腕が縦に下り、先の板が水平に開く
                    e = f"{'F' if k > 0 else 'B'}{nm}"; c0, c1 = bd(tm, k * PHI) * (R - 10), bd(tm, k * (MID + 1.7)) * (R - 7); A_ = un.bone("DeckArm" + e, b, fold(c0, ex, k, 34, -26, 0), c0); D_ = un.bone("Deck" + e, A_, fold(c1, ex, k, -96, -12, 1), c1); LK(b, A_); LK(A_, D_); LK(q, A_)
                    add("Deck arm " + e, patch(strip(t0, t1, *sorted((k * (PHI - 1), k * (MID + 3))), j, g=4, m=8), 4, r=R - 8), "joint", A_); add("Deck " + e, patch(strip(t0, t1, *sorted((k * MID, k * TIP)), j, m=8), 5), "ivory", D_)
                    for nm_, c_, ph, bn in (("Deck pin 0", c0, PHI, A_), ("Deck pin 1", c1, MID, D_)): wd = 15 * cos(rad(ph)); add(nm_ + e, rod(c_ - ex * wd, c_ + ex * wd, 2.6), "brass", bn)
            T = M.Rotation(rad(j * (t0 + 11.25)), 4, "Y"); w0 = 2 * 134 * math.tan(rad(11.25)) - 3
            for y0, y1 in (((-104, -89), (89, 104)) if i < 3 else ((-66, 66),) if S.get("port") else ((-104, 104),)): add(f"Lane rib {nm}{y0}", box((0, (y0 + y1) / 2, 130), (w0, y1 - y0, 10), 2), "dark", b, tf=T)
            if i > 1: add(f"Lane hinge {nm}", rod((j * rp * sin(rad(t0)), -14, rp * cos(rad(t0))), (j * rp * sin(rad(t0)), 14, rp * cos(rad(t0))), 2), "brass", b)
            on = lambda x0, y0, T=T: (lambda x, y: (lambda d: (d * R, d))((T @ V((x + x0, y + y0, math.sqrt(R * R - (x + x0) ** 2 - (y + y0) ** 2)))).normalized()))
            if S.get("port"):
                add(f"Output {nm}", decal(ribbon([(0, y) for y in np.linspace(88, 108, 5)], 6), on(0, 0), .5), "cyan", b)
                for k, m_ in ((1, "cyan"), (-1, "gold")): add(f"Deck line {nm}{k}", decal(ribbon([(0, -k * R * sin(rad(p))) for p in np.linspace(65, 77, 6)], 6), on(0, 0), .5), m_, f"Deck{'F' if k > 0 else 'B'}{nm}")
            add(f"Input {nm}", decal(ribbon([(0, y) for y in (np.linspace(-108, -88, 5) if i < 2 or i == 2 and S.get("port") else np.linspace(-108, -34, 12))], 6), on(0, 0), .5), "gold", b)
            if i == 3 and j > 0: add("Type A", decal(text("AM-LG", 8), on(0, 8)), "ink", b); add("Type B", decal(text("7274IS" + n, 8, 52), on(0, -6)), "ink", b)
        # 許可の爪：車輪の間の板が床の端で起き上がる
        if S.get("port"): T = M.Rotation(rad(j * 56.25), 4, "Y"); add("Arrow " + s, decal(poly([(-5, -84), (5, -84), (5, -58), (13, -58), (0, -36), (-13, -58), (-5, -58)][::-1], 0, .01, 0), (lambda T: lambda x, y: (lambda d: (d * R, d))((T @ V((x, y, math.sqrt(R * R - x * x - y * y)))).normalized()))(T)), "violet", f"Lane{s}2")
        dn = S.get("claw", (1, 1))[0 if j < 0 else 1]; cl = un.bone("Claw" + s, pa, spin((j * 166, 0, 0), (0, 1, 0), -j * {1: 96, -1: 20, 0: -62}[dn], *((.66, .92) if dn else (.78, .95))), (j * 166, 0, 0)); LK(pa, cl)
        cyl = lambda sx, sy: rod((0, 0, 0), V((sx, sy, -1)).normalized() * 200, 88.3, 0, 64); az = 0 if j > 0 else 180
        add("Claw " + s, cut(patch(gore(az - 17, az + 17, 90, 135, n=14), 7), cyl(j, 1), cyl(j, -1)), "violet", cl); add("Claw hinge " + s, rod((j * 166, -14, 0), (j * 166, 14, 0), 3), "brass", pa)
        sk = un.bone("Skirt" + s, pa, spin((j * 166, 0, 0), (0, 1, 0), j * 62, .78, .95), (j * 166, 0, 0)); LK(pa, sk)
        for k in (-1, 1): a0, a1 = sorted((az - j * k * 17, az - j * k * 38.2)); add(f"Skirt {s}{k}", cut(patch(gore(a0, a1, 90, 135, n=14), 7), cyl(j, 1), cyl(j, -1)), "ivory", sk)
        # ---- 車輪：腕が外へ振れ、軸が横を向く。泥よけは前後の板の半分
        for k in (-1, 1):
            nm = s + ("F" if k < 0 else "B"); ax = V((j, k, -1)).normalized(); I0, I1 = ax * 84, V((j * WX, k * 103, -40 - up_)); Pv = V((j * PX[0], k * PX[1], 0)); d0, d1 = I0 - Pv, I1 - Pv; Pv.z = ((d1.x ** 2 + d1.y ** 2 + I1.z ** 2) - (d0.x ** 2 + d0.y ** 2 + I0.z ** 2)) / (2 * (I1.z - I0.z))
            qa = (I0 - Pv).rotation_difference(I1 - Pv); xa, an = qa.to_axis_angle(); rt = rot(frm(ax, (j * .25, k, -.35)), frm((j, 0, 0), (0, -k * (.34 if S["end"] == "curl" else .12), 1))); qk = (qa.to_matrix().transposed() @ rt).to_quaternion(); xk, ak = qk.to_axis_angle()
            if ak > math.pi: xk, ak = -xk, 2 * math.pi - ak
            A = un.bone("Arm" + nm, "chest", spin(Pv, xa, math.degrees(an), .60, .88), Pv); N = un.bone("Hub" + nm, A, spin(I0, xk, math.degrees(ak), .67 if up_ else .64 if S.get("split") else .60, .92), I0); LK("chest", A); LK(A, N)
            add("Arm " + nm, join(rod(Pv, I0, 10, 1), rod(Pv - xa * 14, Pv + xa * 14, 13, 1)), "steel", A); add("Knuckle " + nm, rod(I0 - ax * 12, I0 + ax * 14, 17, 1.5), "joint", N); print(nm, "arm", [round(q) for q in Pv], round(math.degrees(an)), "hub", round(math.degrees(ak)))
            F = V((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4(); zs = lambda r: math.sqrt(R * R - r * r)
            add("Tyre " + nm, lathe([(16, 96), (64, 96), (84.6, 122), (87, 125), (87, zs(87) - .3)] + [(r, zs(r)) for r in np.linspace(86, 47, 7)] + [(47, zs(47) - 5), (16, zs(47) - 5)]), "dark", N, tf=F)
            wheels.append((nm, ax, Pv.copy(), I0, F)); add("Hub cap " + nm, lathe([(0, zs(47) - 4), (45.5, zs(47) - 4)] + [(r, zs(r)) for r in np.linspace(45.5, 0, 7)]), "ivory", N, tf=F)
            a0, a1 = sorted((k * 90, k * 90 - j * k * 51.5)); lamp = rod((0, 0, 0), (0, k * 200, 0), 20.5, 0, 48); add("Fender " + nm, cut(patch(gore(a0, a1, 90, 135, n=18), 7), cyl(j, k), lamp), "ivory", N)
    # ---- 腹の板：二段の筒で床下まで上がる
    m = un.bone("LiftMid", "chest", slide((0, 0, 88), .82, 1.), (0, 0, -40)); b = un.bone("Belly", m, slide((0, 0, 88), .82, 1.), (0, 0, -168)); LK("chest", m); LK(m, b)
    add("Belly", cut(patch([sph(a, 135.3) for a in np.arange(0, 360, 6)], 7), *[cyl(x, y) for x in (-1, 1) for y in (-1, 1)]), "ivory", b)
    for x in (-36, 36): add(f"Lift rod {x}", rod((x, 0, -166), (x, 0, -62), 4), "steel", b); add(f"Lift tube {x}", tube((x, 0, -76), (x, 0, 44), 4.4, 7), "joint", m); add(f"Lift sleeve {x}", tube((x, 0, 34), (x, 0, 62), 7.4, 11), "joint", "chest")
    import dress; return dress.dress(un, wheels)
