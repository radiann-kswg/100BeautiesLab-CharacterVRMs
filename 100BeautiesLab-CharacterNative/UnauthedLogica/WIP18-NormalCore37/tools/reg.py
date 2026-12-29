"""レジスタ系 (374・573・574)。箱の胴、両腕、車輪の付いた四本脚。胸の表示だけが機番で違う。
球の割り：頭／前後の胸板と左右の肩板 (極から78°まで)／赤道の八本の柱 (四隅=すね、前後=腹板、左右=前腕)／つま先／底の皿=骨盤"""
from limb import *
LO, MIDP, HI, W8 = 78, 118, 146, 22.5; SA = 32         # 屋根の下端、すねの下端、皿の縁、柱の半幅、肩板の半幅
L4 = {-135: "rightFront", -45: "leftFront", 45: "left", 135: "right"}
SPEC = {"74": dict(drop=163, neck=74, pillar=1, yaw=.78, out=138), "374": {}, "573": {}, "574": {}, "393": dict(legs={-135: "right", -45: "left", 90: "back"}, drop=175, out=150, foot="omni", yaw=0), "283": dict(drop=186, out=101, foot="boot", stack=1)}
def shade(a0, a1, H, lo, m=61):                        # 頭の穴から lo までの屋根板
    A = np.linspace(a0, a1, m); inn = [up(hole(x, H) * cos(rad(x)), hole(x, H) * sin(rad(x))).normalized() for x in A]; pol = lambda d: math.degrees(math.acos(d.z))
    return gore(a0, a1, pol(inn[0]), lo)[:18] + gore(a0, a1, pol(inn[-1]), lo)[18:28] + inn[-2:0:-1]
def surf(az):                                          # 方位 az を正面にした面の座標 x=横、y=上 (mm、弧の長さ)
    return lambda x, y: (lambda q: (q, q.normalized()))(sph(az + math.degrees(x / R / max(.3, cos(y / R))), 90 - math.degrees(y / R)) * R)
def legs(un, legs=L4, drop=203, out=128, foot="wheel", yaw=1, w=W8, **_):
    add = un.add; Hp, K0, arm = V((100, -30)), V((128, 0)), 90.8; W0 = V((sin(rad(142)), cos(rad(142)))) * 116; Wr = 43
    W1 = V((136, -138)); md = (W0 + W1) / 2; d = W1 - W0; h = 25; Q = md + V((-d.y, d.x)).normalized() * h; th = 2 * math.atan2(d.length / 2, h); print("ankle", [round(q) for q in Q], round(math.degrees(th)))
    KP = [(0, tuple(K0)), (.16, tuple(K0)), (.25, (170, 2)), (.36, (190, -36)), (.50, (172, -110)), (.66, (150, -172)), (.82, (out, -drop)), (1, (out, -drop))]
    SH = [(0, (0,)), (.24, (0,)), (.42, (rad(16),)), (.62, (rad(10),)), (.84, (0,)), (1, (0,))]
    def elbow(K): v = K - Hp; l = min(v.length, 2 * arm - .01); return (Hp + K) / 2 + V((-v.y, v.x)).normalized() * math.sqrt(arm * arm - l * l / 4)
    ang = lambda v: math.atan2(v.y, v.x); E0 = elbow(K0); p3 = lambda p: (p.x, 0, p.y)
    def fn(a, which):
        def f(u):
            K = V(path(KP, u)); E = elbow(K); a1 = ang(E - Hp) - ang(E0 - Hp); a2 = ang(K - E) - ang(K0 - E0); a2 = (a2 + math.pi) % (2 * math.pi) - math.pi if False else a2; s = path(SH, u)[0]; e1 = ease(u, .40, .72); e2 = ease(u, .36, .66)
            p, q = dict(leg1=(Hp, a1), leg2=(E0, a2 - a1), shin=(K0, s - a2), ank=(Q, th * e1), toe=(W0, -(th - rad(40)) * e2))[which]
            m = Z(a) @ about(p3(p), Y, -q) @ Z(-a); yw = yaw * (45 if (a % 180) < 90 else -45) * ease(u, .62, .86)
            return about(Z(a) @ V((Hp.x, 0, 0)), (0, 0, 1), rad(yw)) @ m if which == "leg1" else m
        return f
    for a, nm in legs.items():
        z = Z(a); wp = lambda p: z @ V(p3(p)); LK = lambda *q: un.links.add(frozenset(q)); y = lambda j, u, w: (min(j * u, j * w), max(j * u, j * w))
        B1 = un.bone(nm + "Hip", "hips", fn(a, "leg1"), wp(Hp)); B2 = un.bone(nm + "UpperLeg", B1, fn(a, "leg2"), wp(E0)); B3 = un.bone(nm + "LowerLeg", B2, fn(a, "shin"), wp(K0)); B4 = un.bone(nm + "Foot", B3, fn(a, "ank"), wp(Q)); B5 = un.bone(nm + "Toe", B4, fn(a, "toe"), wp(W0))
        for q in (("chest", B1), (B1, B2), (B2, B3), (B3, B4), (B4, B5)): LK(*q)
        for j in (-1, 1):
            add(f"{nm} hip bracket {j}", prof([(60, -20), (106, -44), (114, -34), (106, -18), (66, 0), (18, 0), (18, -14)], *y(j, 21, 26)), "joint", "chest", tf=z); add(f"{nm} thigh fork {j}", link(Hp, E0, 0, *y(j, 13, 18), 13.5), "ivory", B1, tf=z)
            add(f"{nm} shin rib {j}", prof([(118, 8), (152, 24), (163, 20), (160, -40), (140, -80), (Q.x - 8, Q.y - 2), (Q.x - 8, Q.y + 12), (134, -44), (118, -8)], *y(j, 33.5, 39)), "joint", B3, tf=z)
            add(f"{nm} ankle fork {j}", link(Q, W0, 0, *y(j, 27, 32), 11), "steel", B4, tf=z); add(f"{nm} axle cap {j}", rod((W0.x, y(j, 32, 34.5)[0], W0.y), (W0.x, y(j, 32, 34.5)[1], W0.y), 12, .8), "cyan", B4, tf=z)
        add(f"{nm} hip pin", rod((Hp.x, -27, Hp.y), (Hp.x, 27, Hp.y), 6), "brass", "chest", tf=z); add(f"{nm} elbow pin", rod((E0.x, -19, E0.y), (E0.x, 19, E0.y), 6), "brass", B1, tf=z)
        add(f"{nm} thigh", link(E0, K0, 0, -12, 12, 14), "ivory", B2, tf=z); add(f"{nm} knee pin", rod((K0.x, -40, K0.y), (K0.x, 40, K0.y), 7), "brass", B3, tf=z); add(f"{nm} ankle pin", rod((Q.x, -40, Q.y), (Q.x, 40, Q.y), 5), "brass", B3, tf=z)
        add(f"{nm} shin shell", patch(gore(a - w, a + w, LO + .2, MIDP - .2), 9), "ivory", B3); add(f"{nm} toe shell", patch(gore(a - w, a + w, MIDP + .2, HI - .2), 7), "ivory", B5)
        if foot == "sole":                              # 二本脚：前後の面を付けて箱のすねにし、平たい足で立つ
            back = z @ about(p3(Q), Y, th); add(f"{nm} sole", box((W1.x + 4, 0, W1.y - 33), (74, 126, 20), 4), "dark", B4, tf=back); add(f"{nm} foot frame", box((W1.x, 0, W1.y - 4), (24, 50, 44), 3), "joint", B4, tf=back)
            o = lambda z_: math.sqrt(166 ** 2 - 60 ** 2 - z_ * z_)
            for j in (-1, 1): add(f"{nm} shin face {j}", prof([(119, 33), (119, -76)] + [(o(q), q) for q in np.linspace(-76, 33, 12)], *y(j, 55, 60), 1), "ivory", B3, tf=z); add(f"{nm} toe face {j}", prof([(104, -84), (86, -118)] + [(o(q), q) for q in np.linspace(-118, -84, 6)], *y(j, 55, 60), 1), "ivory", B5, tf=z)
            add(f"{nm} shin web", join(*[box((140, 0, q), (24, 112, 7), 1.5) for q in (18,)]), "joint", B3, tf=z)
        elif foot == "boot":                              # 立ち姿の形で作り、くるぶしの軸でコアへ戻す
            back = z @ about(p3(Q), Y, th); add(f"{nm} sole", box((W1.x + 8, 0, W1.y - 31.5), (58, 36, 21), 4), "dark", B4, tf=back); add(f"{nm} foot frame", box((W1.x, 0, W1.y - 2), (24, 50, 44), 3), "joint", B4, tf=back)
        elif foot == "omni":                            # 縁に小さなころを並べた車輪。横へも転がる
            add(f"{nm} wheel", tube((W0.x, -17, W0.y), (W0.x, 17, W0.y), 14, 33, 44, 2), "steel", B4, tf=z); add(f"{nm} hub", rod((W0.x, -21, W0.y), (W0.x, 21, W0.y), 14.5, 1), "cyan", B4, tf=z)
            ro = []
            for i in range(9): t = 2 * math.pi * i / 9; c = V((W0.x + 35 * cos(t), 0, W0.y + 35 * sin(t))); e = V((-sin(t), 0, cos(t))) * 10.5; ro.append(rod(c - e, c + e, 9, 3, 16))
            add(f"{nm} rollers", join(*ro), "dark", B4, tf=z)
        else:
            for j in (-1, 1): add(f"{nm} wheel {j}", tube((W0.x, y(j, 3, 25)[0], W0.y), (W0.x, y(j, 3, 25)[1], W0.y), 20, Wr, 44, 3), "black", B4, tf=z); add(f"{nm} hub {j}", rod((W0.x, y(j, 4, 24)[0], W0.y), (W0.x, y(j, 4, 24)[1], W0.y), 20, 1), "steel", B4, tf=z)
        add(f"{nm} toe arm", join(*[link(W0, V((sin(rad(130)), cos(rad(130)))) * 160, 0, *y(j, 40.5, 44), 7) for j in (-1, 1)], rod((W0.x, -44, W0.y), (W0.x, -34, W0.y), 7), rod((W0.x, 34, W0.y), (W0.x, 44, W0.y), 7)), "joint", B5, tf=z)
        if foot == "omni":
            for q in (-16, 0, 16): add(f"{nm} input {q}", decal(ribbon([(q, y) for y in np.linspace(-20, -62, 12)], 9), surf(a), .5), "gold", B3)
        if foot == "boot" and a < 0:
            for q in (-24, -8, 8, 24): add(f"{nm} pipe {q}", decal(ribbon([(q, y) for y in np.linspace(10, -76, 16)], 8), surf(a), .5), "gold", B3)
def arms(un, stack=0, **_):
    add = un.add; LK = lambda *q: un.links.add(frozenset(q)); H = headline(GAP)
    for j in (-1, 1):
        s = "right" if j < 0 else "left"; az = 0 if j > 0 else 180; X = V((0, j, 0))      # X: 前へ振る軸
        S = un.bone(s + "Shoulder", "chest", (lambda j: lambda u: M.Translation((j * (56 * ease(u, .06, .28) - (20 if stack else 32) * ease(u, .74, .94)), 0, 0)))(j), (j * 110, 0, 52)); LK("chest", S)
        pv = V((j * 142, 0, 40)); B = un.bone(s + "Riser", S, slide((j * 18, 0, 34), .60, .80), pv) if stack else S; LK(S, B)
        P = un.bone(s + "Pauldron", B, (lambda u, pv=pv, j=j: about(pv, (0, 1, 0), rad(j * (-14 * ease(u, .10, .28) - 38 * ease(u, .66, .90))))) if stack else lambda u, pv=pv, j=j: M.Translation((0, 0, -14 * ease(u, .70, .90))) @ about(pv, (0, 1, 0), rad(j * (-14 * ease(u, .10, .28) + 30 * ease(u, .66, .88)))), pv); LK(S, P); LK(B, P)
        U = un.bone(s + "UpperArm", S, lambda u, pv=pv: M.Identity(4), pv); LK(S, U); LK(P, U)
        L = un.bone(s + "LowerArm", U, slide((0, 0, -34), .34, .56), pv + V((0, 0, -40))); LK(U, L); hp = V((j * 143, 0, -77)); G = un.bone(s + "Hand", L, spin(hp, (0, 1, 0), j * 62, .60, .84), hp); LK(L, G)
        for y in (-10, 10): add(f"Shoulder bar {s}{y}", rod((j * 34, y, 60), (j * 128, y, 60), 4.5), "steel", S); add(f"Shoulder sleeve {s}{y}", tube((j * 26, y, 60), (j * 84, y, 60), 4.9, 7.5), "joint", "chest")
        add(f"Shoulder block {s}", box((j * 131, 0, 49), (18, 44, 24), 2) if stack else box((j * 132, 0, 54), (20, 44, 34), 2), "joint", S); add(f"Shoulder pin {s}", rod((j * 132, 0, 40), (j * 152, 0, 40), 12, 1.5), "brass", S)
        add(f"Pauldron {s}", patch(shade(az - SA, az + SA, H, LO - .2), 7, floor=roof_thin), "ivory", P)
        if stack:                                      # 肩の板が水平に起き、下にもう一枚が重なる
            T = M.Translation((j * 132, 0, 76)) @ M.Rotation(rad(j * 58), 4, "Y"); add(f"Stack plate {s}", box((0, 0, 0), (60, 112, 5), 1.5), "ivory", P, tf=T); add(f"Stack arm {s}", box((j * 6, 0, 10), (24, 40, 18), 2), "joint", P, tf=T); add(f"Stack rib {s}", box((0, 0, 0), (12, 30, 34), 2), "joint", P, tf=M.Translation((j * 144, 0, 52)))
            for y in (-1, 1): add(f"Stack light {s}{y}", box((0, y * 56, 0), (34, 2.4, 3), .4), "cyan", P, tf=T); add(f"Riser rod {s}{y}", rod((j * 131, y * 30, 26), (j * 131, y * 30, 58), 4.5), "steel", B); add(f"Riser sleeve {s}{y}", tube((j * 131, y * 30, 37), (j * 131, y * 30, 60), 5, 8.5), "joint", S)
            add(f"Riser bridge {s}", rod((j * 136, -32, 52), (j * 136, 32, 52), 5), "brass", B)
        else: add(f"Pauldron rib {s}", box((j * 140, 0, 74), (12, 70, 16), 2), "joint", P)
        add(f"Upper arm {s}", box((j * 148, 0, 6), (12, 26, 76), 2), "joint", U)
        add(f"Forearm {s}", patch(gore(az - W8, az + W8, LO + .2, MIDP - .2), 8), "ivory", L); add(f"Forearm core {s}", cut(box((j * 144, 0, -20), (34, 84, 76), 4), box((j * 148, 0, -10), (13.5, 27.5, 140), 0)), "dark", L)
        add(f"Cuff {s}", patch(gore(az - W8, az + W8, MIDP + .2, HI - .2), 12), "black", G); add(f"Wrist {s}", rod((j * 143, -24, -77), (j * 143, 24, -77), 5.5), "brass", L); add(f"Palm {s}", box((j * 134, 0, -88), (16, 40, 14), 2), "joint", G)
        for q in (-27, -9, 9, 27): add(f"Bit {s}{q}", decal(ribbon([(q * .8, y) for y in np.linspace(-92, -134, 10)], 7), surf(az), .5), "cyan" if j > 0 else "gold", G)
        if j > 0:
            for t, h_, w_ in (("AM-LG", 8, None), ("7274IS" + un.n, -8, 54)): add(f"Type {t}", decal(text(t, 9, w_), (lambda h_: lambda x, y: surf(0)(x, y + 66 + h_))(h_)), "ink", P)
def pillars(un, **_):
    """74：両腕が縦長の柱。外へ出た台に沿って昇り、上半分がさらに伸びて頭より高くなる"""
    add = un.add; LK = lambda *q: un.links.add(frozenset(q)); H = headline(GAP)
    for j in (-1, 1):
        s = "right" if j < 0 else "left"; az = 0 if j > 0 else 180; yy = 55
        S = un.bone(s + "Shoulder", "chest", slide((j * 78, 0, 0), .06, .32), (j * 110, 0, 52)); LK("chest", S)
        L = un.bone(s + "UpperArm", S, slide((0, 0, 92), .34, .62), (j * 140, 0, -20)); LK(S, L); P = un.bone(s + "LowerArm", L, slide((0, 0, 48), .60, .82), (j * 140, 0, 60)); LK(L, P); LK(S, P)
        for y in (-10, 10): add(f"Axle {s}{y}", rod((j * 34, y, 60), (j * 126, y, 60), 6), "violet", S); add(f"Axle sleeve {s}{y}", tube((j * 26, y, 60), (j * 84, y, 60), 6.4, 9), "joint", "chest")
        add(f"Mast head {s}", box((j * 131, 0, 58), (14, 46, 16), 2), "joint", S)
        for y in (-16, 16): add(f"Mast {s}{y}", rod((j * 131, y, -62), (j * 131, y, 56), 4.5), "steel", S)
        add(f"Mast foot {s}", box((j * 131, 0, -66), (14, 52, 12), 2), "dark", S)
        for y in (-19, 19): add(f"Finger {s}{y}", box((j * 129, y, -82), (11, 12, 26), 2), "ivory", S)
        add(f"Pillar low {s}", patch(gore(az - W8, az + W8, LO + .2, HI - .2), 9), "ivory", L); add(f"Pillar high {s}", patch(shade(az - SA, az + SA, H, LO - .2), 7, floor=roof_thin), "ivory", P)
        out = lambda z, y=yy + 5: math.sqrt(171 ** 2 - y * y - z * z)
        for k in (-1, 1):                              # 柱の前後の面。窓の灯と、下の端の刻み
            y0, y1 = sorted((k * yy, k * (yy + 5))); zs = np.linspace(-56, 34, 12)
            add(f"Face low {s}{k}", prof([(j * 124, 34), (j * 124, -56)] + [(j * max(126, out(z)), z) for z in zs], y0, y1, 1), "ivory", L)
            zu = np.linspace(40, 106, 9); add(f"Face high {s}{k}", prof([(j * 112, 106), (j * 122, 40)] + [(j * out(z), z) for z in zu], y0, y1, 1), "ivory", P)
            f = k * (yy + 5.4); a, b = sorted((f, f - k * 3)); add(f"Window bed {s}{k}", prof([(j * x, z) for x, z in ((130, 28), (130, -28), (150, -28), (150, 28))], a, b, .6), "dark", L)
            f = k * (yy + 6); a, b = sorted((f, f - k * 3)); add(f"Window {s}{k}", prof([(j * x, z) for x, z in ((133, 25), (133, -2), (147, -2), (147, 25))], a, b, .5), "cyan" if j < 0 else "violet", L)
            add(f"Clock {s}{k}", prof([(j * x, z) for x, z in ((128, -50), (138, -34), (148, -50), (143, -50), (138, -42), (133, -50))], a, b, .4), "gold", L)
        for y in (-30, 30): add(f"Lift rod {s}{y}", rod((j * 143, y, -40), (j * 143, y, 74), 4), "steel", P); add(f"Lift sleeve {s}{y}", tube((j * 143, y, -20), (j * 143, y, 32), 4.4, 7.5), "joint", L)
        add(f"Pillar rib {s}", box((j * 138, 0, 74), (14, 104, 10), 2), "joint", P); add(f"Pillar web {s}", box((j * 143, 0, 28), (12, 106, 8), 1.5), "joint", L); add(f"Pillar foot {s}", box((j * 143, 0, -50), (12, 106, 10), 1.5), "joint", L)
        for y in (-16, 16): add(f"Mast sleeve {s}{y}", tube((j * 131, y, -57), (j * 131, y, -36), 5, 7.5), "joint", L)
        if j > 0:
            for t, h_, w_ in (("AM-LG", 8, None), ("7274IS" + un.n, -8, 54)): add(f"Type {t}", decal(text(t, 9, w_), (lambda h_: lambda x, y: surf(0)(x, y + 66 + h_))(h_)), "ink", P)
def torso(un, legs=L4, stack=0, **_):
    add = un.add; LK = lambda *q: un.links.add(frozenset(q)); H = headline(GAP); n = un.n
    add("Neck sleeve", tube((0, 0, -60), (0, 0, 52), 17.6, 22), "joint", "chest"); add("Yoke", cut(box((0, 0, 58), (56, 46, 18), 2), rod((0, 0, 40), (0, 0, 80), 17.6, 0)), "joint", "chest")
    add("Pelvis", patch([sph(a, HI + .2) for a in np.arange(0, 360, 6)], 9), "ivory", "hips"); add("Pelvis post", rod((0, 0, -168), (0, 0, -58), 14 if stack else 22), "joint", "hips"); un.links.add(frozenset(("hips", "chest")))
    for j in (-1, 1): add(f"Side wall {j}", box((j * 119, 0, -14), (7, 78, 116), 3), "ivory", "chest"); add(f"Side stay {j}", box((j * 68, 0, -6), (98, 16, 12), 1.5), "joint", "chest")
    for k in (-1, 1):                                  # 前後の胸板 (下端の軸で起きて垂直になり、裏の棚板が肩の上をふさぐ) と腹板
        az = 90 * k; N = "Front" if k < 0 else "Back"; pv = V((0, k * 166, 38)); T = 32
        b = un.bone("Chest" + N, "chest", lambda u, pv=pv, k=k, az=az: M.Translation((0, 0, (17 if az in legs else 5) * ease(u, 0, .2) - (12 if az in legs else 0) * ease(u, .5, .68))) @ about(pv, (1, 0, 0), rad(-k * T) * ease(u, .04, .40)), pv); LK("chest", b)
        leg = az in legs
        for x in (-1, 1): add(f"Chest bracket {N}{x}", join(box((x * (28 if leg else 10), k * 88, 34 if leg else 28), (7 if leg else 8, 134, 11), 1.5), box((x * 30, k * 150, 41), (13, 7, 24), 1) if leg else box((x * 26, k * 155, 32), (34, 12, 18), 1.5)), "joint", "chest")
        if leg:
            for x in (-1, 1): add(f"Chest beam {N}{x}", rod((x * 23, k * 150, 46), (x * 46, k * 150, 46), 4), "brass", b); add(f"Chest foot {N}{x}", box((x * 42, k * 150, 50), (8, 10, 12), 1), "joint", b)
        else: add(f"Chest beam {N}", rod((-36, k * 157, 38), (36, k * 157, 38), 4.5), "brass", "chest"); add(f"Chest foot {N}", box((0, k * 157, 46), (40, 12, 16), 1), "joint", b)
        a0, a1 = az - (90 - SA), az + (90 - SA); add(f"Chest {N}", patch(shade(a0, a1, H, LO - .2), 7, floor=roof_thin), "ivory", b)
        add(f"Shelf {N}", box((0, 0, 0), (104 if stack else 150, 36 if leg else 66, 4), 1), "dark", b, tf=about(pv, (1, 0, 0), rad(k * T)) @ M.Translation((0, k * (129 if leg else 114), 108)))
    for az in range(-180, 180, 45):                    # 脚も腕も通らない柱は胴の固定板
        if az in legs or az % 180 == 0: continue
        N = {-90: "Front", 90: "Back"}.get(az, str(az)); add(f"Waist {N}", patch(gore(az - W8, az + W8, LO + .2, HI - .2), 8), "ivory", "chest"); add(f"Waist post {N}", box((145, 0, -10), (13, 84, 78), 1.5), "joint", "chest", tf=Z(az))
    if n == "74":                                      # 保持した一つの値
        on = lambda x, y: surf(-90)(x, y + 80); add("Fixed eye bed", decal(poly(rrect(40, 82, 8), 0, .01, 0), on, .4), "dark", "ChestFront"); add("Fixed eye", decal(poly(rrect(20, 62, 5), 0, .01, 0), on, .9), "cyan", "ChestFront")
    if n == "374":                                     # 上段=出力、下段=入力が半歩ずれて並ぶ
        on = lambda x, y: surf(-90)(x, y + 78); add("Face", decal(poly([(x, y) for x, y in rrect(184, 72, 8)], 0, .01, 0), on, .4), "dark", "ChestFront")
        for i in range(8): add(f"Bit {i}", decal(poly([(x + (i - 3.5) * 22, y + (16 if i % 2 else -16)) for x, y in rrect(14, 28, 2)], 0, .01, 0), on, .9), "cyan" if i % 2 else "gold", "ChestFront")
    if n == "393":                                     # 四段の計数が左右に二組。中央の橋でつなぐと八段になる
        on = lambda x, y: surf(-90)(x, y + 80); add("Bridge", decal(poly(rrect(9, 80, 3), 0, .01, 0), on, .9), "gold", "ChestFront")
        for j in (-1, 1):
            add(f"Face {j}", decal(poly([(x + j * 50, y) for x, y in rrect(80, 80, 7)], 0, .01, 0), on, .4), "dark", "ChestFront"); add(f"Clock {j}", decal(poly([(j * 78 + 6 * cos(t), 28 + 6 * sin(t)) for t in np.linspace(0, 2 * math.pi, 20)[:-1]], 0, .01, 0), on, .9), "cyan", "ChestFront")
            for i in range(4): add(f"Stage {j}{i}", decal(poly([(x + j * 50, y + 28 - i * 18.5) for x, y in rrect(26 + i * 13, 11, 2)], 0, .01, 0), on, .9), "ivory", "ChestFront")
    if n == "283":                                     # 四桁の和を下から積み、桁上げが左右交互に渡る
        on = lambda x, y: surf(-90)(x, y + 80); add("Face", decal(poly(rrect(184, 82, 8), 0, .01, 0), on, .4), "dark", "ChestFront")
        for i in range(4):
            y0 = -29 + i * 19.3; j = 1 if i % 2 == 0 else -1; add(f"Sum {i}", decal(poly([(x, y + y0) for x, y in rrect(118, 11, 2)], 0, .01, 0), on, .9), "ivory", "ChestFront"); add(f"Sum bit {i}", decal(poly([(x - j * 74, y + y0) for x, y in rrect(12, 11, 2)], 0, .01, 0), on, .9), "cyan", "ChestFront")
            add(f"Carry {i}", decal(ribbon([(j * x, y) for x, y in dense([V(p) for p in ((62, y0), (78, y0), (78, min(y0 + 19.3, 36)))] , 4)[:-int(abs(62 - 78) // 4 + 5)]], 6), on, .9), "gold", "ChestFront")
    if n == "573":                                     # 九枚の羽板。間の八本が保持した値
        on = lambda x, y: surf(-90)(x, y + 62)
        on = lambda x, y: surf(-90)(x, y + 80)
        for i in range(8): add(f"Slot {i}", decal(poly([(x + (i - 3.5) * 23, y) for x, y in rrect(12, 76, 4)], 0, .01, 0), on, .4), "dark", "ChestFront"); add(f"Bit {i}", decal(poly([(x + (i - 3.5) * 23, y - 4) for x, y in rrect(6, 44, 2)], 0, .01, 0), on, .9), "cyan", "ChestFront")
    if n == "574":                                     # 左の入力八本が、中央の門を通って右の出力八本へ
        on = lambda x, y: surf(-90)(x, y + 82); add("Latch gate", decal(poly(rrect(14, 84, 3), 0, .01, 0), on, .9), "violet", "ChestFront")
        for i in range(8):
            for j in (-1, 1): add(f"Bit {i}{j}", decal(ribbon([(x, (i - 3.5) * 10) for x in (np.linspace(16, 84, 14) if j > 0 else np.linspace(-84, -16, 14))], 5), on, .5), "cyan" if j > 0 else "gold", "ChestFront")
def build(n):
    un = Unit(n); un.trunk((0, 0, 0), (0, 0, 40)); S = SPEC[n]; headset(un, (S.get("neck", 81), .0, .26), -56, 4.5, vee=n == "393"); torso(un, **S); (pillars if "pillar" in S else arms)(un, **S); legs(un, **S); return un
