"""カウンタ系 (161・191・193)。161=四つの窓と、一本の軸で同時に送る四つの踵。191・193=両脇の舟形の側枠。191 は背に16等分の計数盤を立てる。"""
from sel import *; import sel
SPEC = {"161": dict(), "191": dict(dial=1), "193": dict()}
def build(n): return b161(n) if n == "161" else boat(n)
def lift(un, d, x0=(-36, 36), top=-62, low=34):                         # 腹の板：二段の筒で上がる
    add = un.add; go = lambda u: M.Translation((0, 0, d * ease(u, .80, 1.) + 25 * (ease(u, .70, .81) - ease(u, .32, .44)))); m = un.bone("LiftMid", "chest", go, (0, 0, -40)); b = un.bone("Belly", m, go, (0, 0, -168)); un.links.add(frozenset(("chest", m))); un.links.add(frozenset((m, b)))
    add("Belly", cut(patch([sph(a, 135.3) for a in np.arange(0, 360, 6)], 7), *[cyl(x, y) for x in (-1, 1) for y in (-1, 1)]), "ivory", b)
    for x in x0: add(f"Lift rod {x}", rod((x, 0, -166), (x, 0, top), 4), "steel", b); add(f"Lift tube {x}", tube((x, 0, -76), (x, 0, 44), 4.4, 7), "joint", m); add(f"Lift sleeve {x}", tube((x, 0, low), (x, 0, 62), 7.4, 11), "joint", "chest")
def b161(n):
    un = Unit(n); wheels = []; un.trunk((0, 0, 0), (0, 0, 40)); add = un.add; H = headline(GAP); LK = lambda *q: un.links.add(frozenset(q)); s_ = 9; B = (0, 45, 90)
    headset(un, (100, .0, .26), -48, 3.4); add("Neck sleeve", tube((0, 0, 27), (0, 0, 66), 17.6, 23), "joint", "chest")
    for a in (45, 135, 225, 315): add(f"Frame arm {a}", box((61, 0, 47), (82, 26, 24), 2), "dark", "chest", tf=Z(a))
    for k in (-1, 1):
        add(f"Spine post {k}", join(box((0, k * 98, 90), (24, 12, 52), 2), box((0, k * 66, 65), (20, 92, 8), 2)), "joint", "chest")
        lb = un.bone(f"Lamp{'F' if k < 0 else 'B'}", "chest", slide((0, 0, 60), .72, .84), (0, k * 116, 40)); LK("chest", lb); add(f"Lamp sleeve {k}", tube((0, k * 116, 60), (0, k * 116, 70), 4.4, 9), "joint", "chest")
        add(f"Lamp stalk {k}", join(rod((0, k * 116, 4), (0, k * 116, 68), 4), rod((0, k * 114, 6), (0, k * 160, 6), 4)), "steel", lb); add(f"Lamp {k}", cap(k), "cyan" if k < 0 else "gold", lb)
    for j in (-1, 1):
        s = "R" if j < 0 else "L"; W = un.bone("Wing" + s, "chest", slide((j * s_, 0, 0), .10, .30), (0, 0, 120)); LK("chest", W); pa = W
        for y in (-98, 98): add(f"Wing rail {s}{y}", box((j * 24, y, 112), (44, 8, 8), 1), "steel", W)
        for i in range(2):
            t0, t1 = B[i], B[i + 1]; tc = (t0 + t1) / 2; rp = (160, 163)[i]; pv = V((j * rp * sin(rad(t0)), 0, rp * cos(rad(t0)))); nm = f"{s}{i}"; tm = j * tc; ex = V((cos(rad(tm)), 0, -sin(rad(tm))))
            b = un.bone("Deck" + nm, pa, spin(pv, (0, 1, 0), -j * (tc if i == 0 else 45), .16 + .08 * i, .48 + .08 * i), pv); LK(pa, b); pa = b
            if i == 0:
                w = lambda ph: math.degrees(GAP / 2 / (R * cos(rad(ph)))); e = math.degrees(GAP / 2 / R); pc = math.degrees(math.asin((81 + GAP) / R)); cor = sorted((up(j * abs(p[0]), p[1]).normalized() for p in H if p[0] > 2), key=lambda d: d.y)
                o = [bd(j * w(p), p) for p in np.linspace(PHI - e, pc, 4)] + cor + [bd(j * w(p), p) for p in np.linspace(-pc, -PHI + e, 4)] + [bd(j * (t1 - w(p)), p) for p in np.linspace(-PHI + e, PHI - e, 20)]
            else: o = sel.strip(t0, t1, -PHI, PHI, j, m=20)
            add("Deck " + nm, patch(o, 6, floor=roof_thin if i == 0 else None), "ivory", b); T = M.Rotation(rad(tm), 4, "Y")
            for y0 in ((-74, 64) if i else (-94, 84)): add(f"Deck rib {nm}{y0}", box((0, y0 + 5, 123), (90 - 26 * i, 10, 10), 2), "dark", b, tf=T); sel.lugs(add, nm, y0, 90 - 26 * i, b, T)
            if i: add(f"Deck hinge {nm}", rod((pv.x, -40, pv.z), (pv.x, 40, pv.z), 2.4), "brass", b)
            on = lambda x, y, T=T: (lambda d: (d * R, d))((T @ V((x, y, math.sqrt(max(1, R * R - x * x - y * y))))).normalized())
            add(f"Load {nm}", decal(ribbon([(0, y) for y in np.linspace(104, 88 if i == 0 else 40, 8)], 8), on, .5), "gold", b)
            q = b
            for g_, (p0, p1) in enumerate(((PHI, MID), (MID, TIP))):                             # 後ろ：平らに伸ばして先を裏へ畳む
                c = bd(tm, -p0) * (R - 5); q2 = un.bone(f"Rear{g_}{nm}", q, spin(c, ex, -(-45, 155)[g_], .40 + .08 * g_, .64 + .08 * g_), c); LK(q, q2); q = q2
                add(f"Rear {g_}{nm}", patch(sel.strip(t0, t1, -p1, -p0, j, m=8), 5), "ivory", q); wd = 17 * cos(rad(p0)); add(f"Rear pin {g_}{nm}", rod(c - ex * wd, c + ex * wd, 2.2), "brass", q)
            # 前：窓の面と、紫の軸に下がる踵
            c = bd(tm, PHI) * (R - 5); f0 = un.bone("Window" + nm, b, lambda u, c=c, ex=ex: about(c, ex, rad(-40 * ease(u, .36, .52) + 78 * ease(u, .82, .97))), c); LK(b, f0); hw = 56 * cos(rad(PHI)); add("Window pin " + nm, rod(c - ex * 17, c + ex * 17, 2.2), "brass", f0)
            add("Window " + nm, patch(sel.strip(t0, t1, PHI, 62, j, m=8), 6), "ivory", f0); loc = lambda t, p, T=T: (T.inverted() @ (bd(j * t, p) * R)).to_2d(); x0, y0 = loc(tc, 51)
            add("Window bed " + nm, decal(poly([(x + x0, y + y0) for x, y in rrect(50, 22, 4)], 0, .01, 0), on, .4), "dark", f0); add("Value " + nm, decal(poly([(x + x0, y + y0) for x, y in rrect(32, 12, 2)], 0, .01, 0), on, .8), ("cyan", "violet", "cyan", "violet")[(0 if j < 0 else 2) + (1 - i if j < 0 else i)], f0)
            c = bd(tm, 62) * (R - 13); f1 = un.bone("Heel" + nm, f0, spin(c, ex, -16, .84, .98), c); LK(f0, f1); add("Heel " + nm, patch(sel.strip(t0, t1, 62, TIP, j, m=8), 7), "ivory", f1)
            hl = 26; add("Shaft " + nm, rod(c - ex * hl, c + ex * hl, 5), "violet", f0); add("Cam " + nm, tube(c - ex * 9, c + ex * 9, 5.4, 8.6), "gold", f1)
            if i == 1 and j > 0: add("Type A", decal(text("AM-LG", 8), lambda x, y: on(x, y + 8)), "ink", b); add("Type B", decal(text("7274IS" + n, 8, 52), lambda x, y: on(x, y - 6)), "ink", b)
        az = 0 if j > 0 else 180; pp = (j * 166, 0, 0); sk = un.bone("Skirt" + s, pa, spin(pp, (0, 1, 0), j * 62, .38, .52), pp); LK(pa, sk); add("Skirt hinge " + s, rod((j * 166, -30, 0), (j * 166, 30, 0), 3), "brass", pa)
        for a0, a1 in (((az - 38.2, az - 17), (az + 17, az + 38.2)) if j > 0 else ((az - 38.2, az + 38.2),)): add(f"Skirt {s}{round(a0)}", cut(patch(gore(a0, a1, 90, 135, n=14), 7), cyl(j, 1), cyl(j, -1)), "ivory", sk)
        if j > 0: cl = un.bone("Pawl", pa, spin(pp, (0, 1, 0), -84, .66, .92), pp); LK(pa, cl); add("Carry pawl", cut(patch(gore(-17, 17, 90, 135, n=14), 7), cyl(j, 1), cyl(j, -1)), "violet", cl)      # 桁上げの爪
        for k in (-1, 1): wheels.append(drive(un, j, k, (144, 103, 1), P=(84, 60), t=(.52, .76, .54, .80), out=72, level=1))
    sel.rails(add, s_, B[1] / 2); [add(f"Axle post {x}{y}", box((x, y, 31), (12, 12, 14), 1), "joint", "chest") for x in (-55, 55) for y in (-60, 60)]      # 車軸の筒を枠へ留める
    lift(un, 62); import dress; return dress.dress(un, wheels)
def boat(n):
    S = SPEC[n]; un = Unit(n); wheels = []; un.trunk((0, 0, 0), (0, 0, 40)); add = un.add; H = headline(GAP); LK = lambda *q: un.links.add(frozenset(q)); G = -23; T0, PT0 = 39.5, 28.5
    headset(un, (360 + G - 87 - 174, .0, .30), -30, 3.4); add("Neck sleeve", tube((0, 0, 20), (0, 0, 58), 17.6, 23), "joint", "chest")
    for y in (-70, 70): add(f"Cross beam {y}", box((0, y, 24), (150, 16, 14), 2), "dark", "chest")
    [add(f"Arm seat {k}{y}", box((k * 79, y, 18), (10, 8, 11), 1), "dark", "chest") for k in (-1, 1) for y in (-66, 66)]      # 車輪の腕の付け根を受ける
    add("Keel beam", join(box((0, -50, 24), (24, 52, 14), 2), box((0, 50, 24), (24, 52, 14), 2), box((55, 0, 24), (16, 156, 12), 2), box((-55, 0, 24), (16, 156, 12), 2)), "dark", "chest")
    lift(un, 52, top=-36, low=10)      # 途中でいちど下がる間も、棒が筒から抜けない長さ
    for j in (-1, 1):
        s = "R" if j < 0 else "L"; az = 0 if j > 0 else 180; tc = (T0 + 90) / 2; tm = j * tc; ex = V((cos(rad(tm)), 0, -sin(rad(tm)))); nr = bd(tm, 0); T = M.Rotation(rad(tm), 4, "Y"); pp = V((j * 163, 0, 0))
        tr = un.bone("Slide" + s, "chest", slide((0, 0, 62), .42, .56), (j * 70, 0, 24)); LK("chest", tr)
        hu = un.bone("Hull" + s, tr, spin(pp, (0, 1, 0), j * (90 - tc), .22, .38), pp); LK(tr, hu)
        for y in (-75, 75):
            add(f"Hull bracket {s}{y}", join(box((j * 112, y * .45, 18), (92, 10, 8), 1), box((j * 70, y * .72, 20), (12, 52, 8), 1), box((j * 158, y * .45, 15), (8, 10, 16), 1), rod((j * 70, y, -10), (j * 70, y, 24), 5)), "steel", tr)
            add(f"Hull guide {s}{y}", tube((j * 70, y, 26), (j * 70, y, 60), 5.4, 9), "joint", "chest")
        add("Hull " + s, patch(sel.strip(T0, 90, -PHI, PHI, j, m=20), 7, floor=roof_thin), "ivory", hu); add("Hull hinge " + s, rod(pp + V((0, -48, 0)), pp + V((0, 48, 0)), 3), "brass", hu)
        for y0 in (-70, 60): add(f"Hull rib {s}{y0}", box((0, y0 + 5, 146), (66, 10, 10), 2), "dark", hu, tf=T)
        on = lambda x, y, T=T: (lambda d: (d * R, d))((T @ V((x, y, math.sqrt(max(1, R * R - x * x - y * y))))).normalized())
        loc = lambda t, p, T=T: (T.inverted() @ (bd(j * t, p) * R)).to_2d()
        if j > 0: add("Type A", decal(text("AM-LG", 9), lambda x, y: on(x + (-12 if S.get('dial') else 16), y + 10)), "ink", hu); add("Type B", decal(text("7274IS" + n, 9, 60), lambda x, y: on(x + (-12 if S.get('dial') else 16), y - 7)), "ink", hu)
        if not S.get("dial"):                              # 193：上りと下り、別々の送り口。左右で向きが逆
            add("Direction " + s, decal(ribbon([(-j * 22, y) for y in np.linspace(-96, 96, 28)], 6), on, .4), "gold", hu); y1 = j * 66
            add("Pawl " + s, decal(poly([(x - j * 22, y * j + y1) for x, y in ((-11, -14), (11, -14), (0, 14))][::j], 0, .01, 0), on, .7), "violet" if j < 0 else "cyan", hu)
        for k in (-1, 1):                                  # 舳先：平らに起きてから、上の角を軸に跳ね上がる
            c = bd(tm, k * PHI) * (R - 5); co = bd(j * T0, k * PHI) * R; q = un.bone(f"Bow{s}{k}", hu, lambda u, c=c, ex=ex, k=k, co=co, nr=nr, j=j: M.Translation((0, k * 14 * ease(u, .32, .42), 0)) @ about(co, nr, rad(-j * k * 40) * ease(u, .48, .62)) @ about(c, ex, rad(-k * 56) * ease(u, .34, .48)), c); LK(hu, q)
            add(f"Bow {s}{k}", patch(sel.strip(T0, 90, *sorted((k * PHI, k * TIP)), j, m=14), 7), "ivory", q); add(f"Bow pin {s}{k}", rod(c - ex * 20, c + ex * 20, 2.6), "brass", q)
        ke = un.bone("Keel" + s, hu, lambda u, pp=pp, j=j: about(pp, (0, 1, 0), rad(j * (-(90 - tc) * ease(u, .22, .38) + 68 * ease(u, .62, .73)))), pp); LK(hu, ke); add("Keel " + s, cut(patch(gore(az - 38.2, az + 38.2, 90, 118, n=20), 7), cyl(j, 1), cyl(j, -1)), "ivory", ke); add("Bilge " + s, cut(patch(gore(az - 38.2, az + 38.2, 118.6, 135, n=20), 7), cyl(j, 1), cyl(j, -1)), "ivory", "Belly")
        for k in (-1, 1): wheels.append(drive(un, j, k, (152, 103, G), t=(.62, .85, .70, .92), level=1))
    # ---- 前後の中央の板：二本の送り軸で前へ出て、板裏の柱に沿って上がり、舟形が開いたら戻る
    for k in (-1, 1):
        N = "Front" if k > 0 else "Rear"; y = -k; a = rad(66); nr = V((0, y * sin(a), cos(a))); ur = V((0, -y * cos(a), sin(a))); end = 58 if k < 0 and S.get("dial") else 12
        ra = un.bone("Rail" + N, "chest", lambda u, y=y, end=end: M.Translation((0, y * (58 * ease(u, .05, .20) - (58 - end) * ease(u, .74, .90)), 0)), (0, y * 100, 0)); sh = un.bone("Rack" + N, ra, lambda u, ur=ur: M.Translation(ur * 60 * (ease(u, .14, .32) - ease(u, .60, .74))), nr * 160); LK("chest", ra); LK(ra, sh)
        plate(un, N, sel.strip(-T0, T0, *sorted((k * PT0, k * TIP)), 1, m=16), sh, k)
        at = lambda ip: nr * 149 + ur * ip
        for x in (-16.2, 16.2):                        # 二本の軸は、灯の穴を通って出る
            add(f"Rail {N}{x}", rod((x, y * 28, 0), (x, y * 152, 0), 3), "steel", ra); add(f"Rail guide {N}{x}", join(tube((x, y * 24, 0), (x, y * 56, 0), 3.4, 6.5), box((x, y * 50, 12), (9, 10, 14), 1)), "joint", "chest")
        add(f"Rack post {N}", join(rod((0, y * 152, 0), at(-54), 5), rod(at(-54), at(44), 5)), "steel", ra); add(f"Rack slider {N}", tube(at(-38), at(-10), 5.4, 8), "joint", sh); add(f"Rack bracket {N}", box((0, 0, 159), (12, 14, 10), 1), "joint", sh, tf=M(((1, 0, 0, 0), (0, ur.y, nr.y, ur.y * -20), (0, ur.z, nr.z, ur.z * -20), (0, 0, 0, 1))))
        add(f"Lamp {N}", cap(-k), "cyan" if k > 0 else "gold", ra); add(f"Lamp bar {N}", join(rod((-16, y * 152, 0), (16, y * 152, 0), 3), rod((0, y * 152, 0), (0, y * 160, 0), 5)), "steel", ra)
    if S.get("dial"): dial(un)
    import dress; return dress.dress(un, wheels)
def plate(un, N, rim, sh, k):
    un.add("Rack " + N, patch(rim, 6), "ivory", sh); on = lambda x, y: (lambda d: (d * R, d))(V((x, y, math.sqrt(max(1, R * R - x * x - y * y)))).normalized())
    for i, p in enumerate((38, 48, 58, 68)): y = -k * R * sin(rad(p)); w = (62, 50, 38, 26)[i]; un.add(f"Step {N}{i}", decal(ribbon([(x, y) for x in np.linspace(-w, w, 12)], 7 * cos(rad(p)) + 1), on, .5), "gold" if i else "cyan", sh)
def dial(un):                                           # 背の計数盤：十六枚の羽根。四段の柱で頭の上へ立ち上がり、羽根が開く
    add = un.add; LK = lambda *q: un.links.add(frozenset(q)); a = rad(66); n_ = V((0, sin(a), cos(a))); up_ = V((0, -cos(a), sin(a))); ex = V((1, 0, 0)); pv = n_ * 106; b = "chest"; Z0, Z1 = -12, pv.z - 6
    add("Mast 0", join(tube((0, pv.y, Z0), (0, pv.y, Z1 - 12), 10.6, 12.6), box((0, 80, 24), (16, 12, 10), 1)), "joint", "chest")
    for i in range(4):
        q = un.bone(f"Mast{i + 1}", b, slide((0, 0, 47), .66, .88), pv); LK(b, q); b = q; r1 = 10.2 - 2.4 * i
        add(f"Mast {i + 1}", tube((0, pv.y, Z0 - 16), (0, pv.y, Z1 - 9 + 3 * i), r1 - 2, r1) if i < 3 else rod((0, pv.y, Z0 - 16), (0, pv.y, Z1), 3), "steel" if i % 2 else "joint", b)
    d = un.bone("Dial", b, spin(pv, (1, 0, 0), -24, .72, .86), pv); LK(b, d); add("Dial pin", rod(pv - ex * 14, pv + ex * 14, 4), "brass", b); add("Dial yoke", join(rod(pv - ex * 9, pv + ex * 9, 7), rod(pv, n_ * 110, 6)), "joint", d)
    P = lambda r, q, h: n_ * h + (ex * cos(q) + up_ * sin(q)) * r
    add("Dial core", rod(n_ * 118, n_ * 124, 50, 1, 64), "dark", d); add("Dial hub", join(rod(n_ * 108, n_ * 119, 14, 1, 32), rod(n_ * 118, n_ * 138, 7, 1, 32)), "steel", d); T = M(((1, 0, 0, 0), (0, up_.y, n_.y, 0), (0, up_.z, n_.z, 0), (0, 0, 0, 1)))
    add("Dial hand", box((0, 20, 139), (7, 48, 2.4), .6), "cyan", d, tf=T)
    for i in range(16):
        q = 2 * math.pi * (i + .5) / 16; h = 125 if i % 2 else 131; b = un.bone(f"Petal{i}", d, slide(P(42, q, 0), .84, .98), P(36, q, h)); LK(d, b)
        R_ = M.Rotation(q - math.pi / 2, 4, "Z"); w = lambda r: r * math.tan(math.pi / 8) - 1.8
        pts = [(-2, 9), (2, 9), (w(17), 17), (w(46), 46), (6, 50), (-6, 50), (-w(46), 46), (-w(17), 17)]
        add(f"Petal {i}", poly([(R_ @ V((x, y, 0))).to_2d() for x, y in pts], 0, 5, .6), "ivory", b, tf=T @ M.Translation((0, 0, h)))
        for z_ in (-.5, 5): add(f"Mark {i}{z_}", poly([(R_ @ V((x, y + 42, 0))).to_2d() for x, y in rrect(7, 7, 1.5)], 0, .5, 0), "cyan" if i == 3 else "gold", b, tf=T @ M.Translation((0, 0, h + z_)))
