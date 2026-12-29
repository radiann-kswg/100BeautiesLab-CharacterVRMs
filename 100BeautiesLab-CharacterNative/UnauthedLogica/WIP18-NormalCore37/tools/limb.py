"""頭・脚・腹の蓋。脚のある機体で共用する。"""
from kit import *
Y = (0, 1, 0)
PT, PB, FOOT = 68, 114, 136.5                         # 屋根と裾の境、裾の下端、足の上端 (上の極からの角度)
def Z(a): return M.Rotation(rad(a), 4, "Z")
def headline(g=0):                                    # 頭の上から見た輪郭。耳を含む
    w, d, e, h, r = 95 + g, 81 + g, 108 + g, 38 + g, 16; q = [(x, y) for x, y in rrect(2 * w, 2 * d, r + g)]
    n = len(q) // 4; f = lambda sx: [(sx * w, -sx * (h + 7)), (sx * e, -sx * (h - 5)), (sx * e, sx * (h - 5)), (sx * w, sx * (h + 7))]
    return f(1) + q[:2 * n] + f(-1) + q[2 * n:]
def up(x, y): return V((x, y, math.sqrt(R * R - x * x - y * y)))
def hole(az, pts):                                    # 方位 az で輪郭までの距離
    d = V((cos(rad(az)), sin(rad(az)))); best = 0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        a, b = V(a), V(b); e = b - a; k = d.x * e.y - d.y * e.x
        if abs(k) > 1e-9:
            t = (a.x * e.y - a.y * e.x) / k; s = (a.x * d.y - a.y * d.x) / k
            if -1e-6 <= s <= 1 + 1e-6 and t > 0: best = max(best, t)
    return best

def headset(un, rise=(61.4, .22, .62), foot=-38, inset=0, vee=False):   # rise=(高さ, 始まり, 終わり)、foot=首の柱の下端
    add = un.add
    # ---- 頭：上面が球の一部。まっすぐ持ち上がる
    un.bone("neck", "chest"); un.bone("head", "neck", (lambda u: M.Translation((0, 0, path(rise, u)[0]))) if isinstance(rise, list) else slide((0, 0, rise[0]), *rise[1:]), (0, 0, 77))
    top = [up(x, y).normalized() for x, y in dense([V(q) for q in rrect(190, 162, 16)], 6)]; add("Head shell", patch(top, b=2.2, floor=lambda p: V((p.x, p.y, 77))), "ivory", "head")
    for j in (-1, 1):
        ear = [up(j * x, y).normalized() for x, y in dense([V(q) for q in ((95.6, -44), (108, -33), (108, 33), (95.6, 44))], 6)]; add(f"Ear {j}", patch(ear, b=2, floor=lambda p: V((p.x, p.y, 88))), "light", "head")
        if vee: add(f"Ear ring {j}", rod((j * 100, 0, 104), (j * 108.8, 0, 104), 17, .6), "dark", "head"); add(f"Ear light {j}", tube((j * 100, 0, 104), (j * 109.2, 0, 104), 9, 13, 28, .3), "cyan", "head"); continue
        for y in (-18, 18): add(f"Ear groove {j}{y}", box((j * 108.2, y, 106), (1.6, 8, 30), .5), "dark", "head")
    add("Visor", prof([(-74, 126), (-74, 110), (0, 92), (74, 110), (74, 126), (0, 112)][::-1] if vee else [(x, z + 109) for x, z in rrect(134, 38, 9)], -85 + inset, -79 + inset, 1.5), "black", "head"); add("Eye", rod((0, max(-88.5 + inset * 1.8, -82.05 if inset else -99), 102 if vee else 109), (0, -80 + inset, 102 if vee else 109), 9 if vee else 14, 1.5), "cyan", "head")
    add("Neck post", rod((0, 0, foot), (0, 0, 79), 17, 1), "steel", "head"); add("Neck collar", tube((0, 0, 70), (0, 0, 77.5), 16, 40), "dark", "head")
    ontop = lambda dy: (lambda x, y: (up(x, y + dy), up(x, y + dy).normalized()))
    add("Logo top", decal(logo(50), ontop(30)), "ink", "head"); add("Number top", decal(text(un.n, 40), ontop(-34)), "ink", "head")
def legset(un, L_, base=lambda a: ("hips", "chest"), yaw=lambda a: 0, kp=None):    # L_=脚の方位、base=(脚の親, 受けの骨)、yaw=立ち姿での脚の振り
    add = un.add
    # ---- 脚。脚の面 (x=外, z=上) で作って回す
    Hp, K0, AN = V((100, -50)), V((131, -8)), 26.; mid = rad(FOOT / 2 + PB / 2); C = V((sin(mid), cos(mid))) * R; dn = V((cos(mid), -sin(mid))) * -1; nn = V((sin(mid), cos(mid)))
    dn = V((cos(mid), -sin(mid))); K0 = C - dn * 65 - nn * 67; A0 = V((sin(rad(150)), cos(rad(150)))) * (R - AN); arm = 90.8
    d0 = math.atan2(dn.x, -dn.y); dA, nA = (A0 - K0).dot(dn), (A0 - K0).dot(nn); dl = rad(11)
    toe = V((-cos(rad(180 - 158)), -sin(rad(180 - 158)))); f0 = math.atan2(toe.y, toe.x) % (2 * math.pi)
    KP = [(0, tuple(K0)), (.14, tuple(K0)), (.20, (144, -16)), (.27, (149, -50)), (.34, (147, -98)), (.42, (145, -150)), (.50, (152, -172)), (.62, (190, -186)), (.76, (236, -160)), (.90, (263, -128)), (1, (263, -128))]
    if kp: KP = [(0, tuple(K0))] + [(u, q or tuple(K0)) for u, q in kp]
    SH = [(0, (d0,)), (.16, (d0,)), (.38, (rad(-4),)), (.60, (rad(38),)), (.9, (dl,)), (1, (dl,))]; FT = [(0, (f0,)), (.26, (f0,)), (.72, (2 * math.pi,)), (1, (2 * math.pi,))]
    if kp: SH = [(0, (d0,)), (.02, (d0,)), (.12, (d0 + rad(8),))] + SH[2:]
    def elbow(K): v = K - Hp; l = min(v.length, 2 * arm - .01); return (Hp + K) / 2 + V((-v.y, v.x)).normalized() * math.sqrt(arm * arm - l * l / 4)
    ang = lambda v: math.atan2(v.y, v.x); E0 = elbow(K0); p3 = lambda p: (p.x, 0, p.y)
    def legfn(a, which):
        def fn(u):
            K = V(path(KP, u)); E = elbow(K); a1 = ang(E - Hp) - ang(E0 - Hp); a2 = ang(K - E) - ang(K0 - E0); s = path(SH, u)[0] - d0; f = path(FT, u)[0] - f0
            q = dict(leg1=(Hp, a1), leg2=(E0, a2 - a1), shin=(K0, s - a2), foot=(A0, f - s))[which]
            m = Z(a) @ about(p3(q[0]), Y, -q[1]) @ Z(-a)
            return about((Hp.x * cos(rad(a)), Hp.x * sin(rad(a)), 0), (0, 0, 1), rad(yaw(a)) * ease(u, .5, .9)) @ m if which == "leg1" else m          # Y 軸まわりは x→z の向きが逆
        return fn
    names = {4: ("rightFront", "leftFront", "left", "right"), 3: ("right", "left", "back")}[len(L_)]
    for a, nm in zip(L_, names):
        z = Z(a); wp = lambda p: z @ V(p3(p)); B1 = un.bone(nm + "Hip", base(a)[0], legfn(a, "leg1"), wp(Hp)); B2 = un.bone(nm + "UpperLeg", B1, legfn(a, "leg2"), wp(E0)); B3 = un.bone(nm + "LowerLeg", B2, legfn(a, "shin"), wp(K0)); B4 = un.bone(nm + "Foot", B3, legfn(a, "foot"), wp(A0))
        for q in ((base(a)[1], B1), (B1, B2), (B2, B3), (B3, B4)): un.links.add(frozenset(q))
        for j in (-1, 1):
            y = lambda u, w: (min(j * u, j * w), max(j * u, j * w))
            add(f"{nm} hip bracket {j}", prof([(58, -62), (108, -62), (110, -44), (100, -38), (58, -44)], *y(25.5, 31)), "joint", base(a)[1], tf=z)
            add(f"{nm} thigh fork {j}", link(Hp, E0, 0, *y(15.6, 22), 14), "joint", B1, tf=z)
            add(f"{nm} knee {j}", rod((K0.x, y(10.6, 47)[0], K0.y), (K0.x, y(10.6, 47)[1], K0.y), 31, 2.5, 40), "violet", B3, tf=z)
            add(f"{nm} knee cap {j}", rod((K0.x, y(47, 49)[0], K0.y), (K0.x, y(47, 49)[1], K0.y), 13, .8), "joint", B3, tf=z)
        add(f"{nm} hip pin", rod((Hp.x, -32.5, Hp.y), (Hp.x, 32.5, Hp.y), 6), "brass", base(a)[1], tf=z); add(f"{nm} elbow pin", rod((E0.x, -25, E0.y), (E0.x, 25, E0.y), 6), "brass", B1, tf=z)
        add(f"{nm} thigh blade", join(link(E0, K0, 0, -9.8, 9.8, 13.5), link(E0, E0.lerp(K0, .52), 0, -13, 13, 13.5)), "ivory", B2, tf=z); add(f"{nm} knee pin", rod((K0.x, -46, K0.y), (K0.x, 46, K0.y), 8), "steel", B3, tf=z)
        # すね：外は球面の板、中は骨組み
        hw = 49; g3 = lambda po, y_: V((math.sqrt(max(0, (R * sin(rad(po))) ** 2 - y_ * y_)), y_, R * cos(rad(po)))).normalized(); p0, p1 = PB + .4, FOOT - .4
        O = [g3(p, -hw) for p in np.linspace(p0, p1, 8)] + [g3(p1, y_) for y_ in np.linspace(-hw, hw, 10)[1:-1]] + [g3(p, hw) for p in np.linspace(p1, p0, 8)] + [g3(p0, y_) for y_ in np.linspace(hw, -hw, 10)[1:-1]]
        sn = V((nn.x, 0, nn.y)); add(f"{nm} shin shell", patch(O, b=3, floor=lambda p, sn=sn: p * ((R - 40) / p.dot(sn))), "ivory", B3, tf=z)
        L3 = lambda d, i: C + dn * d - nn * i
        for j in (-1, 1): add(f"{nm} shin rib {j}", prof([tuple(L3(-62, 40)), tuple(L3(-38, 20)), tuple(L3(34, 12)), tuple(L3(30, 40)), tuple(L3(-6, 45)), tuple(L3(-34, 45)), tuple(L3(-60, 72)), tuple(L3(-74, 66))], *((17, 23) if j > 0 else (-23, -17))), "joint", B3, tf=z)
        a3 = lambda d, i: tuple(L3(d, i)); ad, ai = (A0 - C).dot(dn), -(A0 - C).dot(nn)
        add(f"{nm} ankle blade", link(L3(8, 32), A0, 0, -9, 9, 11), "steel", B3, tf=z); add(f"{nm} shin web", prof([a3(-8, 12), a3(24, 12), a3(22, 42), a3(-8, 46)], -18, 18), "joint", B3, tf=z)
        # 足：外面は球面、裏は平ら。すねが裏へ回るための溝を後ろへ抜く
        fh, n3 = 60, V((sin(rad(158)), 0, cos(rad(158)))); sole = R - 45; q0 = FOOT + .4; half = 180 / len(L_) if len(L_) > 3 else 60
        w = min(half, 45); tip = V((GAP / 2 / sin(rad(w)), 0)); xk = tip.x + fh / math.tan(rad(w)); xe = lambda y_: math.sqrt((R * sin(rad(q0))) ** 2 - y_ * y_); fl = lambda x, y_: V((x, y_, -math.sqrt(R * R - x * x - y_ * y_))).normalized()
        O = [fl(tip.x, 0), fl(xk, -fh)] + [fl(xe(y_), y_) for y_ in np.linspace(-fh, fh, 12)] + [fl(xk, fh)]
        def floor(p, n3=n3): d = V((-.42 * min(1, max(0, (p.x - 70) / 45)), 0, 1)); return p + d * ((sole - p.dot(n3)) / d.dot(n3))
        ft = patch(O, b=2.5, floor=floor); ax = V((cos(rad(158)), 0, -sin(rad(158)))) * -1          # 足のかかと向き (すね側)
        slot = box((0, 0, 0), (140, 25, 120), 0); F = M((( -cos(rad(158)), 0, sin(rad(158)), 0), (0, 1, 0, 0), (sin(rad(158)), 0, cos(rad(158)), 0), (0, 0, 0, 1)))
        slot.transform(M.Translation(V((A0.x, 0, A0.y))) @ F.to_3x3().to_4x4() @ M.Translation((70 - 14, 0, 0))); add(f"{nm} foot", cut(ft, slot), "dark", B4, tf=z)
        add(f"{nm} ankle pin", rod((A0.x, -30, A0.y), (A0.x, 30, A0.y), 5), "brass", B4, tf=z)
def belly(un, L_, base=lambda a: "chest"):
    add = un.add; mids = [(L_[i] + ((L_[(i + 1) % len(L_)] - L_[i]) % 360) / 2) for i in range(len(L_))]
    # ---- 腹の蓋：脚の間を埋め、立ち姿では平らに畳む
    for i, a in enumerate(mids):
        dhalf = ((L_[(i + 1) % len(L_)] - L_[i]) % 360) / 2; ww = 60 + GAP; xt = (ww + 1) / sin(rad(dhalf)); zt = PB + .5; ys = lambda x: (x * sin(rad(dhalf)) - ww) / cos(rad(dhalf)) if dhalf < 89 else 0
        r1 = R * sin(rad(zt)); f = lambda x, y_: V((x, y_, -math.sqrt(max(0, R * R - x * x - y_ * y_)))).normalized()
        lim = lambda az: r1 * sin(rad(dhalf - az)) - (50.4 if True else ww)
        E_ = [];  az = 0
        while lim(az) > 0 and az < dhalf: az += .25
        azm = az - .25; arcp = [f(r1 * cos(rad(x)), r1 * sin(rad(x))) for x in np.linspace(-azm, azm, 14)]; wing = [arcp[-1]]
        O = [f(xt, 0)] + arcp; b = un.bone(f"Belly{i}", base(a), (lambda pv, tn: spin(pv, tn, 36, .66, .92))(Z(a) @ V((r1 - 6, 0, R * cos(rad(zt)) + 3)), Z(a) @ V((0, 1, 0))), Z(a) @ V((r1 - 6, 0, R * cos(rad(zt)) + 3)))
        add(f"Belly {i}", patch(O, 4), "ivory", b, tf=Z(a)); un.links.add(frozenset((b, base(a))))
def roof_thin(p): q = p * ((R - 4) / R); k = min(1, max(0, (p.z - 72) / 25)); return V((q.x + (p.x - q.x) * k, q.y + (p.y - q.y) * k, q.z))
def petal(a0, a1, H, m=13):                            # 頭の穴から裾の上端までの屋根1枚の輪郭
    A = np.linspace(a0, a1, m); inn = [up(hole(x, H) * cos(rad(x)), hole(x, H) * sin(rad(x))).normalized() for x in A]; pol = lambda d: math.degrees(math.acos(d.z)); n_ = 10
    return gore(a0, a1, pol(inn[0]), PT - .4)[:n_ + 8] + gore(a0, a1, pol(inn[-1]), PT - .4)[n_ + 8:2 * n_ + 8] + inn[-2:0:-1]
def plan_link(a, b, r, z0, z1):                        # 上から見て長円の腕
    a, b = V(a), V(b); t = math.atan2(b.y - a.y, b.x - a.x); n = 10; c = lambda o, s: [o + V((cos(t + s + math.pi * i / n), sin(t + s + math.pi * i / n))) * r for i in range(n + 1)]
    return poly([tuple(p) for p in c(b, -math.pi / 2) + c(a, math.pi / 2)], z0, z1, 1)
