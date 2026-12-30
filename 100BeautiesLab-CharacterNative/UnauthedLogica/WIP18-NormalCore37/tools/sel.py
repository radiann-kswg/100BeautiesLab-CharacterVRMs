"""セレクタ系 (151・153・157・257)。上半分の広い板が片側2枚ずつ開いて荷台になり、前の先細りの舌が出力へ集まる。紫の帯が選択の横棒。
後ろは大きな駆動輪、前は中にしまった小さな輪。前の下の殻は輪の覆いになる。角度は bus.py と同じ (th=Y軸まわり、ph=前が正)。"""
from mathutils import Quaternion
from bus import *
SPEC = {"151": dict(B=(0, 60, 90), gate=(24, 0), out=(1, 0), one=1, yaw=17), "153": dict(B=(0, 60, 90), gate=(60, 0), out=(1, 0)),
        "157": dict(B=(0, 45, 90), gate=(45, 90), out=(1, 1)), "257": dict(B=(0, 45, 90), gate=(45, 90), out=(1, 1), split=1)}   # B=板の境、gate=紫の帯の終わり、out=舌を持つ板
IN = {60: (14, 32, 50), 30: (75,), 45: (14, 33)}      # 入力の線の位置 (板の幅ごと)
def strip(t0, t1, p0, p1, j, g=GAP / 2, m=14):          # 幅の広い板なので、前後の縁も弧に沿わせる
    e = math.degrees(g / R); w = lambda ph: math.degrees(g / (R * cos(rad(ph)))); P = np.linspace(p0 + e, p1 - e, m); k = max(2, round((t1 - t0) / 5)); f = lambda t, p: bd(j * t, p)
    return [f(t0 + w(p), p) for p in P] + [f(t, P[-1]) for t in np.linspace(t0 + w(P[-1]), t1 - w(P[-1]), k + 1)[1:-1]] + [f(t1 - w(p), p) for p in P[::-1]] + [f(t, P[0]) for t in np.linspace(t1 - w(P[0]), t0 + w(P[0]), k + 1)[1:-1]]
def cyl(sx, sy): return rod((0, 0, 0), V((sx, sy, -1)).normalized() * 200, 88.3, 0, 64)
def pole(k): return rod((0, 0, 0), (0, k * 200, 0), 20.5, 0, 48)
def cap(k): return patch([V((0, k, 0)) * cos(rad(6.4)) + (V((1, 0, 0)) * cos(t) + V((0, 0, 1)) * sin(t)) * sin(rad(6.4)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)], 16)
def drive(un, j, k, to=(144, 103, -40), P=(94, 66), lean=.12, t=(.60, .88, .64, .92), out=0, level=0):    # 球の四隅の輪。腕が外へ振れ、軸が横を向く。泥よけは前後の殻の半分
    add = un.add; s = "R" if j < 0 else "L"; az = 0 if j > 0 else 180; nm = s + ("F" if k < 0 else "B"); ax = V((j, k, -1)).normalized(); I0, I1 = ax * 84, V((j * to[0], k * to[1], to[2])); Pv = V((j * P[0], k * P[1], 0)); d0, d1 = I0 - Pv, I1 - Pv; Pv.z = ((d1.x ** 2 + d1.y ** 2 + I1.z ** 2) - (d0.x ** 2 + d0.y ** 2 + I0.z ** 2)) / (2 * (I1.z - I0.z))
    qa = (I0 - Pv).rotation_difference(I1 - Pv); xa, an = qa.to_axis_angle(); qk = (qa.to_matrix().transposed() @ rot(frm(ax, (j * .25, k, -.35)), frm((j, 0, 0), (0, -k * lean, 1)))).to_quaternion(); xk, ak = qk.to_axis_angle()
    if ak > math.pi: xk, ak = -xk, 2 * math.pi - ak
    base = "chest"
    if out:                                            # 車軸ごと外へ送る伸縮の梁
        base = un.bone("Axle" + nm, "chest", slide((j * out, 0, 0), .54, .76), Pv); un.links.add(frozenset(("chest", base)))
        add("Axle bar " + nm, rod((j * 14, Pv.y, Pv.z), Pv, 6), "steel", base); add("Axle sleeve " + nm, tube((j * 8, Pv.y, Pv.z), (j * 66, Pv.y, Pv.z), 6.4, 10), "joint", "chest")
    A = un.bone("Arm" + nm, base, spin(Pv, xa, math.degrees(an), *t[:2]), Pv); W_ = (qa @ qk).normalized()                         # level=1：腕が回る間も車輪は外を向いたまま
    keep = lambda u: M.Translation(I0) @ (Quaternion(xa, -an * ease(u, *t[:2])) @ Quaternion().slerp(W_, ease(u, *t[2:]))).to_matrix().to_4x4() @ M.Translation(-I0)
    N = un.bone("Hub" + nm, A, keep if level else spin(I0, xk, math.degrees(ak), *t[2:]), I0); un.links.add(frozenset((base, A))); un.links.add(frozenset((A, N)))
    add("Arm " + nm, join(rod(Pv, I0, 10, 1), rod(Pv - xa * 14, Pv + xa * 14, 13, 1)), "steel", A); add("Knuckle " + nm, rod(I0 - ax * 12, I0 + ax * 14, 17, 1.5), "joint", N); print(nm, "arm", [round(q) for q in Pv], round(math.degrees(an)), "hub", round(math.degrees(ak)))
    F = V((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4(); zs = lambda r: math.sqrt(R * R - r * r)
    add("Tyre " + nm, lathe([(16, 96), (64, 96), (84.6, 122), (87, 125), (87, zs(87) - .3)] + [(r, zs(r)) for r in np.linspace(86, 47, 7)] + [(47, zs(47) - 5), (16, zs(47) - 5)]), "dark", N, tf=F)
    add("Hub cap " + nm, lathe([(0, zs(47) - 4), (45.5, zs(47) - 4)] + [(r, zs(r)) for r in np.linspace(45.5, 0, 7)]), "ivory", N, tf=F)
    a0, a1 = sorted((k * 90, k * 90 - j * k * 51.5)); add("Fender " + nm, cut(patch(gore(a0, a1, 90, 135, n=18), 7), cyl(j, k), pole(k)), "ivory", N); return nm, ax, Pv.copy(), I0, F
def rails(add, s_, tc):                                # 左右へ開いても、床の棒が柱の受けに入ったまま残り、桟を支える。tc=内側の床板の起きる角度
    for y in (-98, 98):
        add(f"Wing guide {y}", box((0, math.copysign(100, y), 112), (2 * s_ + 12, 10, 12), 1), "joint", "chest")
        for k in (-1, 1):
            s = "R" if k < 0 else "L"
            if tc < 25: add(f"Wing cheek {k}{y}", box((k * 19, math.copysign(96, y), 123.2), (10, 7, 18.6), 1), "steel", "Wing" + s)
            else:                                      # 高く上がる床板は、桟から下りる足が棒の耳に乗る
                add(f"Wing ear {k}{y}", box((k * 41, math.copysign(92, y), 112), (10, 10, 8), 1), "steel", "Wing" + s)
                add(f"Rib leg {k}{y}", box((-k * 39, math.copysign(88, y), 107), (10, 7, 27), 1), "dark", f"Deck{s}0", tf=M.Rotation(rad(k * tc), 4, "Y"))
def lugs(add, nm, y0, w, b, T):                        # 桟を床板の裏へ留める足
    for x0 in (12 - w / 2, w / 2 - 12): h = math.sqrt(168 ** 2 - x0 ** 2 - (y0 + 5) ** 2) - 123.6; add(f"Rib lug {nm}{y0}{x0:.0f}", box((x0, y0 + 5, 126.5 + h / 2), (8, 8, h), 1), "dark", b, tf=T)
def build(n):
    S = SPEC[n]; un = Unit(n); wheels, casters = [], []; un.trunk((0, 0, 0), (0, 0, 40)); add = un.add; H = headline(GAP); LK = lambda *q: un.links.add(frozenset(q)); one = S.get("one"); s_ = 26 if S.get("split") else 9; B = S["B"]
    headset(un, (112, .0, .26), -60, 3.4); add("Neck sleeve", tube((0, 0, 27), (0, 0, 66), 17.6, 23), "joint", "chest")
    for a in (45, 135): add(f"Frame arm {a}", box((61, 0, 47), (82, 26, 24), 2), "dark", "chest", tf=Z(a))
    for k in (-1, 1):
        add(f"Spine post {k}", join(box((0, k * 98, 90), (24, 12, 52), 2), box((0, k * 66, 65), (20, 92, 8), 2)), "joint", "chest")
        if k < 0 and one: continue
        lb = un.bone(f"Lamp{'F' if k < 0 else 'B'}", "chest", slide((0, 0, 60), .72, .84), (0, k * 116, 40)); LK("chest", lb); add(f"Lamp sleeve {k}", tube((0, k * 116, 60), (0, k * 116, 70), 4.4, 9), "joint", "chest")
        add(f"Lamp stalk {k}", join(rod((0, k * 116, 4), (0, k * 116, 68), 4), rod((0, k * 114, 6), (0, k * 160, 6), 4)), "steel", lb); add(f"Lamp {k}", cap(k), "violet" if k < 0 else "gold", lb)
    Hx = lambda j: [V((j * abs(p[0]), p[1])) for p in H if p[0] >= 0]; lamp = pole
    for j in (-1, 1):
        s = "R" if j < 0 else "L"; W = un.bone("Wing" + s, "chest", slide((j * s_, 0, 0), .10, .30), (0, 0, 120)); LK("chest", W); pa = W
        for y in (-98, 98): add(f"Wing rail {s}{y}", box((j * 24, y, 112), (44, 8, 8), 1), "steel", W)
        # ---- 荷台：片側2枚
        for i in range(2):
            t0, t1 = B[i], B[i + 1]; tc = (t0 + t1) / 2; rp = (160, 163)[i]; pv = V((j * rp * sin(rad(t0)), 0, rp * cos(rad(t0)))); nm = f"{s}{i}"; tm = j * tc; ex = V((cos(rad(tm)), 0, -sin(rad(tm))))
            b = un.bone("Deck" + nm, pa, spin(pv, (0, 1, 0), -j * (tc if i == 0 else 45), .16 + .08 * i, .48 + .08 * i), pv); LK(pa, b); pa = b
            if i == 0:
                w = lambda ph: math.degrees(GAP / 2 / (R * cos(rad(ph)))); e = math.degrees(GAP / 2 / R); pc = math.degrees(math.asin((81 + GAP) / R)); cor = sorted((up(p.x, p.y).normalized() for p in Hx(j) if abs(p.x) > 2), key=lambda d: d.y)
                o = [bd(j * w(p), p) for p in np.linspace(PHI - e, pc, 4)] + cor + [bd(j * w(p), p) for p in np.linspace(-pc, -PHI + e, 4)] + [bd(j * (t1 - w(p)), p) for p in np.linspace(-PHI + e, PHI - e, 20)]
            else: o = strip(t0, t1, -PHI, PHI, j, m=20)
            add("Deck " + nm, patch(o, 6, floor=roof_thin if i == 0 else None), "ivory", b); T = M.Rotation(rad(tm), 4, "Y"); w0 = 2 * 134 * math.tan(rad((t1 - t0) / 2)) - 3
            for y0 in ((-74, 64) if t1 - t0 == 30 else (-94, 84)): add(f"Deck rib {nm}{y0}", box((0, y0 + 5, 123), (min(w0, 90), 10, 10), 2), "dark", b, tf=T)
            for y0 in ((-74, 64) if t1 - t0 == 30 else (-94, 84)): lugs(add, nm, y0, min(w0, 90), b, T)
            if i: add(f"Deck hinge {nm}", rod((pv.x, -40, pv.z), (pv.x, 40, pv.z), 2.4), "brass", b)
            on = lambda x, y, T=T: (lambda d: (d * R, d))((T @ V((x, y, math.sqrt(max(1, R * R - x * x - y * y))))).normalized())
            loc = lambda t, p, T=T: (T.inverted() @ (bd(j * t, p) * R)).to_2d()
            # 入力の線：後ろの縁から前の縁へ。頭の穴に掛かる線は前後に分ける
            for q, t in enumerate(IN[t1 - t0] if i == 0 or t1 - t0 == 30 else [t0 + 12, t0 + 31]):
                x0 = loc(t, 0).x
                for g, (y0, y1) in enumerate(((104, 88), (-88, -104)) if R * sin(rad(t)) < 102 else ((104, 17), (-15, -104)) if i == 1 and j > 0 else ((104, -104),)): add(f"Input {nm}{q}{g}", decal(ribbon([(x0, y) for y in np.linspace(y0, y1, 3 if g or y1 > 0 else 24)], 6), on, .5), "gold", b)
            # 後ろの端：平らに伸ばして先を裏へ畳む。舌の無い前の端も同じ
            for k in (-1, 1):
                q = b; tongue = k > 0 and S["out"][i]; gate = S["gate"][i]
                for g_, (p0, p1) in enumerate(((PHI, MID), (MID, TIP))):
                    pm = PHI if g_ == 0 else (51 if tongue else MID); c = bd(tm, k * pm) * (R - 5); an = (-46, -21)[g_] if tongue else (-45, 155)[g_]; yw = S.get("yaw", 0) if tongue and g_ else 0; sp = spin(c, ex, k * an, .40 + .08 * g_, .64 + .08 * g_); q2 = un.bone(f"{'Front' if k > 0 else 'Rear'}{g_}{nm}", q, (lambda u, sp=sp, co=bd(j * t0, 51) * R, nr=bd(tm, 45.5), a=-j * yw: about(co, nr, rad(a) * ease(u, .74, .92)) @ sp(u)) if yw else sp, c); LK(q, q2); q = q2
                    if tongue: p0, p1 = ((PHI, 51), (51, TIP))[g_]
                    N = f"{'Front' if k > 0 else 'Rear'} {g_}{nm}"; rng = sorted((k * p0, k * p1))
                    if k > 0 and g_ == 0 and gate:
                        gt = min(gate, t1); add(N + " select", patch(strip(t0, gt, *rng, j, m=6), 9), "violet", q)
                        if gt < t1: add(N, patch(strip(gt, t1, *rng, j, m=6), 5), "ivory", q)
                    elif tongue:
                        add(N, patch(strip(t0, t1, p0, 76, j, m=8), 5), "ivory", q); tg = (bd(tm, 80) - bd(tm, 76)).normalized(); ob = un.bone("Out" + nm, q, slide(tg * (34 if one and j < 0 else 7), .80, .96), bd(tm, 79) * R); LK(q, ob); add(N + " out", patch(strip(t0, t1, 76, TIP, j, m=4), 9), "cyan", ob); a_ = bd(tm, 77) * (R - 5) ; add(N + " out rod", rod(a_ - tg * 42 - bd(tm, 77) * 5, a_ + tg * 4 - bd(tm, 77) * 3, 2.6), "steel", ob)
                        if one and j > 0: rg = [(8 * cos(z), 8 * sin(z)) for z in np.linspace(0, 2 * math.pi, 25)]; cx, cy = loc(tc, 70); add("Inverted ring", decal(ribbon([(cx + a, cy + b_ * .6) for a, b_ in rg], 3), on, .8), "cyan", q)
                    else: add(N, patch(strip(t0, t1, *rng, j, m=8), 5), "ivory", q)
                    if yw: p_ = bd(j * (t0 + 5.5), 51) * R; n_ = bd(tm, 45.5); add(N + " swivel", rod(p_ - n_ * 9, p_ - n_ * 1.5, 5), "brass", q)      # 斜めに振れる舌を、根元の板へ留める軸
                    wd = 17 * cos(rad(p0)); add(N + " pin", rod(c - ex * wd, c + ex * wd, 2.2), "brass", q)
                if tongue:                             # 舌の上で線が1本に集まる
                    ts = IN[t1 - t0] if i == 0 else [t0 + 12, t0 + 31]
                    for z, t in enumerate(ts): add(f"Merge {nm}{z}", decal(ribbon([loc(t + (tc - t) * f, 53 + 21 * f) for f in np.linspace(0, 1, 8)], 5), on, .35), "gold", q)
            if i == 1 and j > 0: add("Type A", decal(text("AM-LG", 8), lambda x, y: on(x, y + 8)), "ink", b); add("Type B", decal(text("7274IS" + n, 8, 52), lambda x, y: on(x, y - 6)), "ink", b)
        # ---- 横の裾：荷台の端で起きて泥よけになる
        az = 0 if j > 0 else 180; lo = -17; a0, a1 = sorted((az + j * lo, az + j * 38.2)); sk = un.bone("Skirt" + s, pa, spin((j * 166, 0, 0), (0, 1, 0), j * 62, .74, .95), (j * 166, 0, 0)); LK(pa, sk)
        add("Skirt " + s, cut(patch(gore(a0, a1, 90, 135, n=14), 7), cyl(j, 1)), "ivory", sk); add("Skirt hinge " + s, rod((j * 166, -20, 0), (j * 166, 20, 0), 3), "brass", pa)
        if one: a0, a1 = sorted((az - j * 17, az - j * 55)); sm = sph(az - j * 17, 112) * 167; ch = un.bone("Cheek" + s, sk, (lambda u, sp=spin(sm, sph(az - j * 17, 135) - sph(az - j * 17, 90), 50 * -j, .70, .92), d=(sph(az - j * 17, 135) - sph(az - j * 17, 90)).normalized(): M.Translation(d * 9 * ease(u, .66, .80)) @ sp(u)), sm); LK(sk, ch); add("Cheek " + s, patch(gore(a0, a1, 90, 135, n=14), 7), "ivory", ch)
        wheels.append(drive(un, j, 1))
    # ---- 前の小さな輪：三段の筒で前へ出て、かじ軸で下りる。殻は少し上がって輪の覆いになる
    for j in ((0,) if one else (-1, 1)):
        s = {0: "", -1: "R", 1: "L"}[j]; C0 = V((j * 58, -78 if one else -68, 12)); C1 = V((j * 126, -172 if one else -120, 12)); d = C1 - C0; e = d.normalized(); x = V((-e.y, e.x, 0)); L = -63
        mi = un.bone("Slide" + s, "chest", slide(d / 2, .30, .62), C0); ca = un.bone("Carriage" + s, mi, slide(d / 2, .30, .62), C0); wh = un.bone("Caster" + s, ca, slide((0, 0, -22), .60, .82), C0); cm = un.bone("CowlMid" + s, ca, slide(e * 11.5 + V((0, 0, 27)), .46, .70), C0); co = un.bone("Cowl" + s, cm, slide(e * 11.5 + V((0, 0, 27)), .46, .70), C0)
        for q in (("chest", mi), (mi, ca), (ca, wh), (ca, cm), (cm, co)): LK(*q)
        for o in ((0,) if j else (-30, 30)): a = C0 + x * o; add(f"Slide sleeve {s}{o}", tube(a + e * L, a - e * 12, 7.8, 10.5), "joint", "chest"); add(f"Slide tube {s}{o}", tube(a + e * L, a - e * 12, 4.8, 7.5), "steel", mi); add(f"Slide rod {s}{o}", rod(a + e * L, a, 4.5), "steel", ca)
        Q = M(((-x.x, e.x, 0, C0.x), (-x.y, e.y, 0, C0.y), (0, 0, 1, 0), (0, 0, 0, 1)))      # y=輪が進む向き
        add("Carriage " + s, cut(box((0, 1, 11), (74 if one else 30, 22, 22), 2), rod((0, 0, -9), (0, 0, 40), 7.6)), "dark", ca, tf=Q)
        ox = 30 if one else 0
        for o, (nm, z0, z1, bo) in enumerate((("post", 25, 66, ca), ("rail", 26, 70, cm), ("slider", 27, 52, co))): add(f"Cowl {nm} {s}", box((ox - 11 + 11 * o, -16, (z0 + z1) / 2), (10, 12, z1 - z0), 1), ("joint", "steel", "joint")[o], bo, tf=Q)
        add("Cowl foot " + s, box((ox - 11, -12, 23), (10, 20, 5), 1), "joint", ca, tf=Q)
        rr = C0.to_2d().length; add("Cowl arm " + s, join(rod((ox + 11, -12, 32), (ox + 11, 148 - rr - ox / 5, 32), 4.5), rod((ox + 11, 145 - rr - ox / 5, 34), (ox + 11, 152 - rr - ox / 5, -14), 4.5)), "steel", co, tf=Q)
        if 1:                                          # 覆いの腕を、殻の裏まで届かせる
            p = Q @ V((ox + 11, 148 - rr, -10)); t = -p.dot(e) + math.sqrt(p.dot(e) ** 2 - p.length_squared + 169 ** 2); add("Cowl lug " + s, rod(p, p + e * t, 4.5), "steel", co)
        W0 = V((C0.x, C0.y, -55)); add("Steer " + s, rod((C0.x, C0.y, -4), (C0.x, C0.y, 21.5), 7), "violet", wh)
        add("Fork " + s, join(box((C0.x, C0.y, -3.5), (56, 26, 5), 1.5), *[box((C0.x + t * 25.5, C0.y, -34), (5, 26, 62), 1.5) for t in (-1, 1)]), "ivory", wh)
        add("Tyre " + s + "F", rod(W0 - V((21, 0, 0)), W0 + V((21, 0, 0)), 47, 6, 48), "dark", wh); casters.append((s, W0.copy(), wh)); add("Axle " + s, rod(W0 - V((30, 0, 0)), W0 + V((30, 0, 0)), 9), "steel", wh)
        a0, a1 = (-125, -55) if one else sorted((-90, -90 + j * 73)); add("Cowl " + s, cut(patch(gore(a0, a1, 90, 135, n=18), 7), lamp(-1)), "ivory", co)
        if one: add("Lamp -1", cap(-1), "violet", co)
    rails(add, s_, B[1] / 2); add("Slide yoke", join(box((0, -40, 26.3), (68 if one else 56, 12, 11.4), 1.5), box((0, -30, 32), (16, 24, 10), 1.5)), "joint", "chest")      # 前輪の筒を首の筒へ留める
    if S.get("split"): add("Select rod", rod((-44, -98, 124), (2, -98, 124), 4), "violet", "WingR")
    m = un.bone("LiftMid", "chest", slide((0, 0, 60), .82, 1.), (0, 0, -40)); b = un.bone("Belly", m, slide((0, 0, 60), .82, 1.), (0, 0, -168)); LK("chest", m); LK(m, b)
    add("Belly", cut(patch([sph(a, 135.6) for a in np.arange(0, 360, 6)], 7), cyl(1, 1), cyl(-1, 1)), "ivory", b)
    for x in (-36, 36): add(f"Lift rod {x}", rod((x, 0, -166), (x, 0, -62), 4), "steel", b); add(f"Lift tube {x}", tube((x, 0, -76), (x, 0, 44), 4.4, 7), "joint", m); add(f"Lift sleeve {x}", tube((x, 0, 34), (x, 0, 62), 7.4, 11), "joint", "chest")
    import dress; return dress.dress(un, wheels, casters)
def x_(e): return V((-e.y, e.x, 0))
