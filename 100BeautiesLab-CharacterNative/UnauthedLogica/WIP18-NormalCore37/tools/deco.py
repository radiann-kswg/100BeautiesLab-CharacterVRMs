"""デコーダ系 (154・138・238)。n枚の裾＝出力。屋根は出力ごとの花弁、脚は折りたたみ2節＋すね＋足。"""
from limb import *
SPEC = {"154": dict(n=16, start=-101.25, sel=13, legs=(-135, -45, 45, 135), gold=(0, 90, 180, 270)),
        "138": dict(n=8, start=-90, sel=1, legs=(-150, -30, 90), gold=(), lines=1), "238": dict(n=8, start=-90, sel=1, legs=(-150, -30, 90), gold=(), hi=True, lines=1)}
def build(n):
    S = SPEC[n]; un = Unit(n); st = 360 / S["n"]; un.trunk((0, 0, 0), (0, 0, 40)); add = un.add
    # ---- 胴：甲板、中心柱、内壁、脚の受け
    add("Deck", tube((0, 0, 57), (0, 0, 62), 21, 134, 72), "joint", "chest")
    add("Neck sleeve", tube((0, 0, -40), (0, 0, 60), 17.6, 22), "joint", "chest")
    L_ = S["legs"]; mids = [(L_[i] + ((L_[(i + 1) % len(L_)] - L_[i]) % 360) / 2) for i in range(len(L_))]
    for i, a in enumerate(mids):
        half = ((L_[(i + 1) % len(L_)] - L_[i]) % 360) / 2 - math.degrees(math.asin(54 / 126)); t = [rad(-half + 2 * half * k / 24) for k in range(25)]
        add(f"Core wall {i}", poly([(130 * cos(x), 130 * sin(x)) for x in t] + [(125.5 * cos(x), 125.5 * sin(x)) for x in t[::-1]], -62, 44), "dark", "chest", tf=Z(a))
        add(f"Core post {i}", box((120, 0, 50), (10, 40 if n == "154" else 7, 16)), "joint", "chest", tf=Z(a))
        add(f"Core spoke {i}", box((74, 0, -52), (106, 14, 10)), "joint", "chest", tf=Z(a))
    headset(un)
    # ---- 出力：レールで外へ出る裾と、同じ台車に付いた屋根の花弁
    def thin(p): q = p * ((R - 4) / R); k = min(1, max(0, (p.z - 72) / 25)); return V((q.x + (p.x - q.x) * k, q.y + (p.y - q.y) * k, q.z))
    H = headline(GAP); s2 = [a % 360 for a in S["gold"]]
    for i in range(S["n"]):
        a = S["start"] - st * i if n == "154" else S["start"] + st * i; on = i == S["sel"]; hi = S.get("hi"); e = (cos(rad(a)), sin(rad(a)), 0); a0, a1 = a - st / 2, a + st / 2
        near = lambda x: any(abs((x - g + 180) % 360 - 180) < .01 for g in s2); g0, g1 = (5.4 if near(a0) else GAP / 2), (5.4 if near(a1) else GAP / 2)
        b = un.bone(f"Out{i}", "chest", (lambda e, d: slide((e[0] * d, e[1] * d, 0), .0, .26))(e, 54 if on and not hi else 57), V(e) * 150)
        lo = PB - 4.4; ro = b
        if on and hi:                                 # 238：選んだ1枚は柱に沿って起き上がる
            b = un.bone(f"Lift{i}", ro, slide((0, 0, 58), .70, .96), V(e) * 160); un.links.add(frozenset((ro, b)))
            for q in (-42, -17): add(f"Lift post {q}", rod((153, q, -58), (153, q, 58), 3.4), "steel", ro, tf=Z(a)); add(f"Lift sleeve {q}", tube((153, q, -52), (153, q, -18), 3.7, 7, 20), "joint", b, tf=Z(a)); add(f"Lift lug {q}", box((157.5, q, -36), (6, 8, 26), 1), "joint", b, tf=Z(a))
            add("Lift bar", box((154, -20, 51), (7, 58, 8), 1), "joint", ro, tf=Z(a))
        add(f"Panel {i}", patch(gore(a0, a1, PT, lo, g0, g1), 8), "violet" if on else "ivory", b); add(f"Tip {i}", patch(gore(a0, a1, lo + .15, PB, g0, g1), 7.5, 1), "cyan" if on else "dark", b)
        for q in ((0,) if S["n"] == 16 else (-28, 28) if i == 4 else (-9, 9)): add(f"Rail {i} {q}", rod((77, q, 51), (161, q, 51), 3), "steel", ro, tf=Z(a)); add(f"Rail sleeve {i} {q}", tube((104, q, 51), (149, q, 51), 3.3, 5, 20), "joint", "chest", tf=Z(a))
        c = un.bone(f"Roof carriage{i}", "chest", (lambda e: slide((e[0] * 25, e[1] * 25, 0), .05, .32))(e), V(e) * 140); tan = (-e[1], e[0], 0); pv = V((e[0] * 151, e[1] * 151, 67.5))
        p = un.bone(f"Roof{i}", c, spin(pv, tan, -21, .29, .55), pv); un.links.add(frozenset((c, p)))
        g_ = math.degrees(GAP / 2 / 130); A = np.linspace(a0, a1, 9); inn = [up(hole(x, H) * cos(rad(x)), hole(x, H) * sin(rad(x))) for x in A]
        rim = gore(a0, a1, 40, PT - .4); n_ = 10; side0, side1 = rim[:n_], rim[n_ + 8:n_ * 2 + 8]
        pol = lambda d: math.degrees(math.acos(V(d).normalized().z)); lim0, lim1 = pol(inn[0]), pol(inn[-1])
        O = gore(a0, a1, lim0, PT - .4)[:n_] + rim[n_:n_ + 8] + gore(a0, a1, lim1, PT - .4)[n_ + 8:2 * n_ + 8] + [v.normalized() for v in inn[-2:0:-1]]
        add(f"Roof {i}", patch(O, 4, floor=thin), "ivory", p)
        if S.get("lines") and i == 0:                  # 屋根を渡る入力の筋
            for q in (-1, 0, 1): x = q * 25; ys = np.linspace(97 if q else 99, 156, 14); add(f"Address {q}", decal(ribbon([(x, -y) for y in ys], 6), lambda x, y: (up(x, y), up(x, y).normalized()), .5), "gold", p)
        w = 12; add(f"Roof runner {i}", join(box((119, 0, 64.6), (58, 2 * w - 6, 4), .8), box((150, 8.5, 66.5), (6, 3, 7), .6), box((150, -8.5, 66.5), (6, 3, 7), .6)), "joint", c, tf=Z(a))
        add(f"Roof hinge {i}", join(rod((151, -11, 67.5), (151, 11, 67.5), 2), box((151, 0, 71), (6, 13, 9), .6)), "brass", p, tf=Z(a))
    for g in S["gold"]:
        b = un.bone(f"Gate{g}", "chest", slide((cos(rad(g)) * 52, sin(rad(g)) * 52, 0), .0, .30), (130, 0, 0)); P = [(R * sin(rad(t)), R * cos(rad(t))) for t in np.linspace(PT + .5, PB, 14)]
        add(f"Gate {g}", prof(P + [(136, P[-1][1]), (136, P[0][1])], -4.3, 4.3), "gold", b, tf=Z(g))
    legset(un, L_); belly(un, L_)
    # ---- 番号とロゴ
    for i in range(S["n"]):                            # 正面寄りの2枚に番号とロゴ、左右の2枚に型番
        a = (S["start"] - st * i if n == "154" else S["start"] + st * i); d = (a + 180) % 360 - 180; one = S["n"] == 8
        on = lambda c, a=a: (lambda x, y: ((lambda q: (q, q.normalized()))(sph(a + math.degrees(x / R), 90 - math.degrees((y + c) / R)) * R)))
        mk = [("Type A", text("AM-LG", 9), 8), ("Type B", text("7274IS" + n, 9, 50), -8)] if min(abs(d - x) for x in ((0,) if one else (11.25,))) < 1 else []
        for k, bm, c in mk: add(f"{k} {i}", decal(bm, on(c)), "ink", f"Out{i}")
    return un
