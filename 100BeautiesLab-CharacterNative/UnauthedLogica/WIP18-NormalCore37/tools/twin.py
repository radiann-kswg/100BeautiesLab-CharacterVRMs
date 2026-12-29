"""2回路のデコーダ系 (139・156)。球が左右に割れ、装甲の輪が脚の台から持ち上がり、前後の板が縦の蝶番で内へ回って小さな輪になる。"""
from limb import *
SPEC = {"139": dict(sel=("F", "P")), "156": dict(sel=("F", "F"), hang=1)}      # sel=(右, 左) の選ばれている出力
DX, EX, UP, LG = 34, 24, 78, (-135, -45, 45, 135)             # 脚の台の動き、輪がさらに外へ出る量、輪の上昇、脚の方位
HEAD = [(0, (0,)), (.32, (164,)), (.50, (164,)), (.70, (134,)), (1, (134,))]
LIFT = [(0, (0,)), (.07, (0,)), (.27, (104,)), (.41, (104,)), (.55, (UP,)), (1, (UP,))]          # 脚の肘が下をくぐる間だけ高く上がる
def build(n):
    S = SPEC[n]; un = Unit(n); un.trunk((0, 0, 0), (0, 0, 40)); add = un.add; pods, rings = {}, {}; H = headline(GAP)
    add("Yoke", cut(box((0, 0, 38), (40, 36, 30), 3), rod((0, 0, 0), (0, 0, 80), 21.5)), "dark", "chest"); add("Neck sleeve", tube((0, 0, -44), (0, 0, 62), 17.6, 22), "joint", "chest")
    add("Keel", cut(box((0, 0, -52), (44, 76, 12), 2), rod((0, 0, -80), (0, 0, 0), 18.5)), "joint", "chest"); headset(un, HEAD, -112, 3.4)
    for j in (-1, 1):
        s = "R" if j < 0 else "L"; P = pods[j] = un.bone("Pod" + s, "hips", slide((j * DX, 0, 0), .0, .26), (j * 90, 0, 0)); D = un.bone("Sled" + s, P, slide((j * EX, 0, 0), .0, .08), (j * 72, 0, -40)); Q = rings[j] = un.bone("Ring" + s, D, lambda u: M.Translation((0, 0, path(LIFT, u)[0])), (j * 90, 0, 40)); un.links |= {frozenset(("chest", P)), frozenset((P, D)), frozenset((D, Q))}
        for y in (-27, 27): add(f"Pod rail {s}{y}", rod((j * 6, y, -52), (j * 92, y, -52), 4), "steel", P); add(f"Pod sleeve {s}{y}", tube((j * 1, y, -52), (j * 22, y, -52), 4.4, 8, 20), "joint", "chest")
        add("Sled " + s, box((j * 72, 0, -41), (36, 62, 8), 2), "joint", D)
        for y in (-20, 20): add(f"Lift column {s}{y}", rod((j * 72, y, -43), (j * 72, y, 48), 6), "steel", D); add(f"Lift sleeve {s}{y}", tube((j * 72, y, -10), (j * 72, y, 57), 6.4, 11, 24), "joint", Q)
        half = [(j * x, y) for x, y in ((30, -96), (90, -96), (112, -76), (128, -40), (128, 40), (112, 76), (90, 96), (30, 96))]
        add("Ring deck " + s, poly(half if j > 0 else half[::-1], 57, 62), "joint", Q); add("Ring core " + s, box((j * 98, 0, 20), (46, 30, 72), 3), "dark", Q)
        for tag, a0 in (("F", -67.5), ("O", -22.5), ("P", 22.5), ("B", 67.5)):       # F前 O・P外 B後ろ
            a = a0 if j > 0 else 180 - a0; on = S["sel"][0 if j < 0 else 1] == tag; nm = s + tag; z = Z(a); lo = PB - 4.4; b = Q
            if tag in "FB":
                k = 1 if tag == "F" else -1; h = V((j * cos(rad(45)), -k * sin(rad(45)))) * 137; pv = (h.x, h.y, 60)
                b = un.bone("Out" + nm, Q, spin(pv, (0, 0, 1), -22.5 * j * k, .50, .76), pv); un.links.add(frozenset((Q, b)))
                add("Swing pin " + nm, rod((h.x, h.y, 38), (h.x, h.y, 64), 4), "brass", Q); add("Swing bracket " + nm, plan_link((j * 108, -k * 72), h, 7, 57.5, 61.5), "joint", Q)
                e = V((cos(rad(a)), sin(rad(a)))) * 150; add("Swing arm " + nm, join(plan_link(h, e, 6, 44, 52), box(tuple(e * 1.055) + (48,), (12, 12, 8), 0)), "steel", b)
            else: e = V((cos(rad(a)), sin(rad(a)))); add("Out arm " + nm, plan_link(e * 120, e * 150, 9, 57.5, 61.5), "joint", Q)
            add("Panel " + nm, patch(gore(a - 22.5, a + 22.5, PT, lo), 8), "violet" if on else "ivory", b); add("Tip " + nm, patch(gore(a - 22.5, a + 22.5, lo + .15, PB), 7.5, 1), "cyan" if on else "dark", b)
            ha = a if tag in "FB" else 0 if j > 0 else 180; zh = Z(ha); e = V((cos(rad(ha)), sin(rad(ha)))); pv = V((*(e * 151), 67.5))      # 外の2枚の屋根は1枚の板として動く
            if tag != "P": p = un.bone("Roof" + nm, b, spin(pv, (-e.y, e.x, 0), -28 if tag in "FB" else -8, .50, .70), pv); un.links.add(frozenset((b, p)))
            add("Roof " + nm, patch(petal(a - 22.5, a + 22.5, H), 4, floor=roof_thin), "ivory", p)
            if tag != "P": add("Roof hinge " + nm, join(rod((151, -20, 67.5), (151, 20, 67.5), 2), box((151, 0, 71), (6, 26, 9), .6)), "brass", p, tf=zh); add("Roof lug " + nm, join(box((152, 26, 64), (6, 10, 12), .8), box((152, -26, 64), (6, 10, 12), .8)), "joint", b, tf=zh)
            if tag in "FO":
                add("Address " + nm, decal(ribbon([(0, y) for y in np.linspace(108, 150, 10)], 6), (lambda z: lambda x, y: (lambda d: (d * R, d))(z @ V((y, x, math.sqrt(R * R - x * x - y * y))) / R))(z), .5), "gold", p)
            on_ = lambda c, a=a: (lambda x, y: ((lambda q: (q, q.normalized()))(sph(a + math.degrees(x / R), 90 - math.degrees((y + c) / R)) * R)))
            for lb, bm, c in ([("Type A", text("AM-LG", 9), 8), ("Type B", text("7274IS" + n, 9), -8)] if tag == "O" and j > 0 else []): add(f"{lb} {nm}", decal(bm, on_(c)), "ink", b)
            if S.get("hang"):                          # 156：開放端の指。コアでは板の裏へ折れて入る
                off = (26 if tag in "FB" else 11) * (1 if (a % 90) > 45 else -1); hp = z @ V((146, off, -60)); f = un.bone("Finger" + nm, b, spin(hp, z @ V(Y), -168, .70, .96), hp); un.links.add(frozenset((b, f)))
                add("Finger " + nm, prof([(141, -64), (150, -64), (157, -30), (158, -18), (154, -6), (148, -6), (141, -30)], off - 11, off + 11), "cyan" if on else "ivory", f, tf=z); add("Finger pin " + nm, rod((146, off - 14, -60), (146, off + 14, -60), 3), "brass", b, tf=z)
    legset(un, LG, lambda a: (pods[1 if abs(a) < 90 else -1],) * 2, lambda a: {-45: 14, 45: -14, 135: 14, -135: -14}[a],
        kp=[(.02, None), (.09, (125, -8)), (.24, (125, -8)), (.29, (143, -22)), (.34, (152, -50)), (.41, (148, -98)), (.48, (150, -146)), (.56, (166, -160)), (.67, (204, -136)), (.80, (244, -84)), (.90, (258, -57)), (1, (258, -57))])
    belly(un, LG, lambda a: "chest" if abs(a % 180 - 90) < 1 else pods[1 if a % 360 < 90 or a % 360 > 270 else -1])
    return un
