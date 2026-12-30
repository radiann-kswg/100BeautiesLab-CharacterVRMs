# 単体の武装姿の共通部：背の扉とコアの台、首振り、砲の後退、描き込み。armed.py と dress.py の後に exec する
OPEN = 0; TAU = 2 * pi_; FLEET = True; YAW = {"374": 7, "191": 3}   # 後ろに物が迫る機体は、首振りを小さく
_ahead, _bay, _claw = ahead, bay, claw
def ahead(z, y, w=340, h=180, crest=0): moved(lambda: _ahead(z, y, w, h, crest), M.Translation(V((0, y, 0))) @ M.Rotation(radians(YAW.get(UNIT, 14)) * sin(TAU * (CY or 0)), 4, "Z") @ M.Translation(V((0, -y, 0))))
def bay(y, z):
    _bay(y, z); [tele("Tray rail", V((j * 96, y - 160, z - 188)), V((0, 1, 0)), 330 + CORE, 3, 330, 22, 4, G, 16, 3) for j in sides]; box("Core tray", (0, y + CORE, z - 182), (236, 300, 9), D, 3)
    for j in sides: H_ = V((j * 226, y + 236, 0)); moved(lambda: box("Door", (j * 114, y + 218, z), (222, 32, 352), A, 10), M.Translation(H_) @ M.Rotation(radians(-j * 94 * OPEN), 4, "Z") @ M.Translation(-H_))
def claw(j, up_, y, z): about((0, y, z), -20 * up_ * (0 if CY is None else sm(CY / .1) - sm((CY - .9) / .1)), lambda: _claw(j, up_, y, z))   # 許可の爪が開いてから撃つ
phase = lambda i, n_: .16 + .68 * i / max(n_ - 1, 1)
def tick(fn, n_=1, h=26): t = CY or 0; up(h * sum(sm((t - phase(i, n_) + .12) / .06) - sm((t - phase(i, n_) + .045) / .025) for i in range(n_)), fn)
def dial(p, fn): t = CY or 0; aby(p, 90 * (sm((t - .45) / .1) - sm((t - .90) / .08)), fn)   # 左の砲、右の砲へ向き直る針
def spin3(p, fn): t = CY or 0; aby(p, 120 * sum(sm((t - c_) / .10) for c_ in (.28, .45, .62)), fn)
def tag(o, c, h, j, on, w, u, v, num, t=9):          # 銘板の文字。回して置いた部品でも、外側を向けて正しい並びで入れる
    f_ = (o.matrix_basis.to_3x3() @ V(X)).x < 0; on(o, lambda: moved(lambda: (tsmarks if len(num) == 4 else marks)(j, j * (h[0] + t + .6), -u if f_ else u, v, w, num), M.Translation(V(c)) @ M.Rotation(pi_ if f_ else 0, 4, "Z")))
def slash(i, p, fn): t = CY or 0; c_ = (.30, .62)[i]; about(p, -16 * (sm((t - c_ + .12) / .09) - sm((t - c_) / .035)), fn)
def flop(i, fn): t = CY or 0; c_ = (.32, .64)[i // 2]; up((-180 if i % 2 == 0 else 180) * (sm((t - c_) / .05) - sm((t - c_ - .28) / .05)), fn)
def gape(i, p, fn): t = CY or 0; c_ = phase(i, 2); about(p, -13 * (sm((t - c_ + .14) / .08) - sm((t - c_ - .10) / .05)), fn)
def remain(i, L, fn): t = CY or 0; a, w = ((.16, .20), (.40, .46))[i]; moved(fn, M.Translation(V((0, -L * (sm((t - a + .04) / .04) - min(max((t - a) / w, 0), 1)), 0))))
def flip(i, p, ax, fn): t = CY or 0; c_ = .06 + .065 * i; moved(fn, M.Translation(V(p)) @ M.Rotation(pi_ * (sm((t - c_) / .06) + sm((t - c_ - .46) / .06)), 4, V(ax)) @ M.Translation(-V(p)))
def grip(i, q, p, fn): t = CY or 0; c_ = phase(i, 3); aby(p, -22 * (sm((t - c_ + .16 - .03 * q) / .06) - sm((t - c_) / .03)), fn)
def pile(i, L, fn): t = CY or 0; c_ = phase(i, 4); moved(fn, M.Translation(V((0, L * (sm((t - c_ + .13) / .10) - sm((t - c_) / .025)), 0))))
def swing(j, p, fn): t = CY or 0; moved(fn, M.Translation(V(p)) @ M.Rotation(radians(j * 36) * (sm((t - .22) / .16) - sm((t - .52) / .14)), 4, "Z") @ M.Translation(-V(p)))
def bolt(fn): t = CY or 0; up(335 * (sm((t - .08) / .13) - sm((t - .70) / .08)), fn)
def LIFT(i): t = CY or 0; c_ = phase(i, 4); return sm((t - c_ + .13) / .06) - sm((t - c_ + .055) / .05)   # 台を沈め、上げ切ってから撃つ
def EXT(q): t = CY or 0; return 1 - sm((t - .02) / .06) + sm((t - .92) / .06) if q == 0 else sm((t - q / 4 + .08) / .06) - sm((t - q / 4 - .17) / .06)   # 選ばれた番号だけ伸ばす
def knob(fn): t = CY or 0; aby((0, -300, 872), 90 * sum(sm((t - q / 4 + .15) / .08) for q in (1, 2, 3, 4)), fn)   # 番号を送る操作輪
def pend(x, p, fn): about(p, x * 12.7 * (cos(2 * TAU * (CY or 0)) - 1), fn)   # 左右の振り子は、いつも逆へ振れる
_tsface = tsface
def tsface(z, y, k): moved(lambda: _tsface(z, y, k), M.Translation(V((0, y, 0))) @ M.Rotation(radians(10) * sin(TAU * (CY or 0)), 4, "Z") @ M.Translation(V((0, -y, 0))))
def tsmarks(j, x, y, z, w, num):                     # 右は 72・TS と番号。左は型番だけ彫り、シンフォニー.XVI のロゴの場所を空けておく
    k = w / 244
    if j > 0: cut("AM-LG 72TS" + num, x, y, z - 30 * k, 228 * k, 25 * k)
    else: [cut(t, x, y - a * k, z + b * k, c_ * k, d_ * k) for t, a, b, c_, d_ in (("72", -92, 18, 50, 31), ("TS", -92, -18, 50, 31), (num, 30, 0, 176, 72))]
def raised(): return max(OPEN - .15, 0) / .85         # 扉の砲は、まず外へ出て屋根の縁をかわし、それから上がる
def outed(): return min(OPEN / .15, 1)
def risen(): t = CY or 0; return 1 - sm((t - .42) / .12) + sm((t - .78) / .14)
def chute(): [tele("Tray rail", V((j * 150, -160, 606)), V((0, 1, 0)), 330 + CORE, 3, 330, 22, 4, G, 16, 3) for j in sides]; box("Core tray", (0, CORE, 599), (330, 300, 9), D, 3)
def chop(j, x, upper, fore):                         # 肩と肘で振り上げ、左の腕、右の腕の順に一気に打ち下ろす
    t = CY or 0; c_ = phase(int(j > 0), 2); u = sm((t - c_ + .15) / .10) - sm((t - c_ + .035) / .05)
    about((x, 190, 900), -14 * u, lambda: (upper(), about((x, -270, 1165), -52 * u, fore)))
def fire(i, n_, fn, d=(0, 46, 0)): moved(fn, M.Translation(V(d) * pulse(phase(i, n_), .055)))
def detail(o, k, c, h, j, num, plate, vent, groove, trim, on, pt):   # 名前ごとの描き込み。真なら済み
    A_ = (o, c, h); MK = MARKS.get(num)
    if MK and k == MK[0] and (o.matrix_basis @ V(c)).z > MK[6]: [(plate(*A_, "x", q, MK[1], MK[2], MK[3], MK[4], W if len(num) == 4 else A, False), tag(*A_, q, on, MK[5], MK[3], MK[4], num)) for q in (sides if k == "Brow" else (j,))]; return True
    if len(num) == 4: return k != "Door"                 # 72TS は静かな面のまま。扉の金具だけ足す
    if k == "Head" and num == "04" or k == "Pod" and num == "10": return True                  # 横顔の形から起こした頭。箱の頭の描き込みは合わない
    if k == "Road wheel": on(o, lambda: (cyl("Race", (0, 0, j * h[2]), h[0] * .78, 6, D, Z, 2), [cyl("Bolt", (h[0] * .6 * cos(radians(a)), h[0] * .6 * sin(radians(a)), j * (h[2] + 3)), 6, 6, A, Z, 1) for a in range(0, 360, 60)]))
    elif k == "Fender":
        [groove(*A_, "z", 1, h[0] * 1.9, 4, 0, v) for v in (-h[1] * .62, h[1] * .62)]; trim(*A_, "x", j, h[1] * 1.7, 10, 0, 0, G, 8)
        on(o, lambda: [cyl("Screw", pt(c, h, "z", 1, j * (h[0] - 16), v * h[1] * .9, 1), 7, 6, G, Z, 1) for v in (-1, -.55, .55, 1)])
    elif k == "Pylon":
        if h[1] > 200: vent(*A_, "x", j, 150, 70, -130, 0, 3)
    elif k == "Deck":
        trim(*A_, "y", -1, h[0] * 1.6, 12, 0, 0, G, 8)
        if h[0] > 150: groove(*A_, "z", 1, h[0] * 1.8, 4, 0, h[1] * .62); trim(*A_, "x", j, h[1] * (.9 if h[0] > 185 else 1.6), 12, -h[1] * .45 if h[0] > 185 else 0, 0, G, 8); vent(*A_, "z", 1, 200, 64, -j * 20, h[1] * .80, 3)
        if h[0] > 185 and num not in MARKS: plate(*A_, "x", j, 250, 122, 262, -35, A, False); on(o, lambda: marks(j, c[0] + j * (h[0] + 9.6), c[1] + 262, c[2] - 35, 200, num))   # 銘板は床の外側の縁から下げ、影に入れない
    elif k == "Breech" and h[1] > 120: [groove(*A_, "z", 1, 4, h[1] * 1.6, x * h[0] * .62) for x in sides]; vent(*A_, "y", 1, h[0] * 1.3, h[2] * .9, 0, 0, 3); trim(*A_, "y", -1, h[0] * 1.7, 10, 0, h[2] - 14, B, 6); [plate(*A_, "x", s, h[1] * 1.1, h[2] * 1.1, 0, 0, A, True, 5) for s in sides]; num in ("191", "193") and tag(*A_, j, on, 176, 0, 0, num, 5)
    elif k == "Barrel" and h[2] > 120 and h[0] > 25: on(o, lambda: (cyl("Jacket", (0, 0, h[2] * .62), h[0] + 5, h[2] * .42, D, Z, 3), [box("Rib", (h[0] * cos(radians(a)), h[0] * sin(radians(a)), -h[2] * .45), (9, 9, h[2] * .5), D, 2) for a in range(45, 405, 90)]))
    elif k == "Muzzle" and h[0] > 30: on(o, lambda: [box("Slot", (s * h[0] * cos(radians(a)), s * h[0] * sin(radians(a)), 4), (16 if a == 0 else 5, 5 if a == 0 else 16, h[2] * .8), D, 1) for a in (0, 90) for s in sides])
    elif k == "Glacis": plate(*A_, "y", -1, 170, 120, 0, 8); [vent(*A_, "y", -1, 74, 96, x * 146, 8, 4) for x in sides]
    elif k == "Wheel":                               # 大きな車輪は、外側に溝の輪とボルト
        if h[0] > 120: on(o, lambda: [cyl("Race", (0, 0, s * h[2]), h[0] * .74, 5, D, Z, 2) for s in sides] + [cyl("Bolt", (h[0] * .62 * cos(radians(a)), h[0] * .62 * sin(radians(a)), s * (h[2] + 1)), 8, 8, G, Z, 1) for a in range(0, 360, 45) for s in sides])
    elif k == "Hub": on(o, lambda: [cyl("Bolt", (h[0] * .72 * cos(radians(a)), h[0] * .72 * sin(radians(a)), j * h[2]), 8, 7, D, Z, 1) for a in range(0, 360, 60)])
    elif k == "Fork arm": trim(*A_, "x", 1 if o.matrix_basis.translation.x > 0 else -1, 60, 8, 0, 40, G, 6)
    elif k == "Bay wall" and num in BLADES: plate(*A_, "x", j, 200, 116, 86, 60, A, False); on(o, lambda: marks(j, c[0] + j * (h[0] + 9.6), c[1] + 86, c[2] + 60, 166, num))
    elif k == "Merge": vent(*A_, "y", -1, h[0] * 1.3, h[2] * .9, 0, 0, 4); groove(*A_, "z", 1, h[0] * 1.5, 4)
    elif k == "Shared select" or k == "Select half": [plate(*A_, "y", -1, 90, 44, x * h[0] * .72, 0, P, True, 5) for x in sides]
    elif k == "Upper arm": groove(*A_, "x", 1, 4, h[2] * 1.4) if h[0] > 5 else None; [on(o, lambda s=s: cyl("Screw", pt(c, h, "x", s, 0, v * h[2] * .7, -1), 9, 6, G, X, 1)) for s in sides for v in (-1, 1)]
    elif k == "Shoulder" or k == "Steer": on(o, lambda: [(cyl("Race", (0, 0, s * h[2]), h[0] * .78, 8, G, Z, 3), cyl("Pin", (0, 0, s * (h[2] + 6)), h[0] * .3, 10, B, Z, 3)) for s in sides] if k == "Shoulder" else [])
    elif k == "Pod":
        [trim(*A_, "x", 1, h[1] * 1.6, 10, 0, v * (h[2] - 16), G, 6) for v in sides]; [on(o, lambda y=y, z=z: cyl("Bolt", pt(c, h, "x", 1, y * (h[1] - 22), z * (h[2] - 40), 1), 8, 8, D, X, 1)) for y in sides for z in sides]
        [groove(*A_, "y", s, 3, h[2] * 1.3, -h[0] * .35) for s in sides]; vent(*A_, "z", 1, h[0] * 1.1, h[1] * .7, 0, 0, 3) if h[1] > 85 else None
    elif k in ("Roof", "Drum roof"):                    # 銘板は屋根の左右の縁に立てる
        for s in (sides if k == "Roof" else ((1 if (o.matrix_basis @ V(c)).x > 0 else -1) * (1 if (o.matrix_basis.to_3x3() @ V(X)).x > 0 else -1),)):
            on(o, lambda s=s: (box("Seam", (c[0] + s * (h[0] - 6), c[1], c[2] - 6), (12, 206, 96), D, 2), box("Panel", (c[0] + s * (h[0] + 2), c[1], c[2] - 6), (12, 200, 90), A, 5), marks(s, c[0] + s * (h[0] + 8.6), c[1], c[2] - 6, 150, num, side=s * (1 if (o.matrix_basis.to_3x3() @ V(X)).x > 0 else -1))))
        on(o, lambda: [cyl("Bolt", (h[0] * .84 * cos(radians(a)), h[0] * .84 * sin(radians(a)), h[2]), 9, 7, G, Z, 1) for a in range(15, 360, 30)] + [ring("Seam", (0, 0, h[2]), h[0] * .7, 2.5, D, Z)])
    elif k in ("Thigh", "Shin"): [on(o, lambda a=a, s=s, v=v: cyl("Screw", pt(c, h, a, s, 0, v * h[2] * (.35 if num == "393" else .55), 0), 9, 7, G, X if a == "x" else Y, 1)) for a in ("y" if num == "393" and k == "Shin" else "xy") for s in sides for v in sides]
    elif k == "Foot": num != "393" and groove(*A_, "z", 1, h[0] * 1.6, 3)
    elif k == "Toe": groove(*A_, "z", 1, 3, h[1] * 1.7); trim(*A_, "x", 1, h[1] * 1.5, 10, 0, 0, B, 6)
    elif k in ("Lower deck", "Yoke roof"): [plate(*A_, "y", s, 180, 60 if h[2] > 40 else 24, x * 330, 0, G if h[2] > 40 else A, h[2] > 40, 6) for s in sides for x in sides]; groove(*A_, "z", 1, h[0] * 1.5, 3)
    elif k == "Lower ring" or k == "Drum": on(o, lambda: [cyl("Bolt", (h[0] * cos(radians(a)), h[0] * sin(radians(a)), 0), 11, 10, G, V((cos(radians(a)), sin(radians(a)), 0)), 1) for a in range(15, 360, 30)] if k == "Lower ring" else [])
    elif k == "Quarter post": vent(*A_, "x", 1, h[1] * 1.2, h[2] * .8, 0, 0, 4) if h[1] > 25 else None
    elif k == "Side armor":
        s = j if (o.matrix_basis.to_3x3() @ V(X)).x > 0 else -j; groove(*A_, "x", s, h[1] * 1.8, 3, 0, h[2] * .62)
        if num == "393": plate(*A_, "x", s, 172, 110, -88, -20, A, False); tag(*A_, j, on, 146, -88, -20, num)
        else: vent(*A_, "x", s, 120, 90, 60, -20, 4)
    elif k == "Rack end": plate(*A_, "x", j, 300, 128, 0, -20, A, False); tag(*A_, j, on, 212, 0, -20, num); on(o, lambda: [cyl("Screw", pt(c, h, "x", j, y, z, 1), 8, 7, G, X, 1) for y in (-250, 250) for z in (-90, 20)])
    elif k in ("Clock beam", "Clock blade", "Latch shaft", "Clock shaft"): [plate(*A_, "y", s, 90, h[2] * 1.2, x * h[0] * .8, 0, P, h[2] > 30, 4) for x in sides for s in sides]
    elif k == "Rack": trim(*A_, "y", -1, h[0] * 1.5, 12, 0, 0, G, 8); [on(o, lambda x=x: cyl("Bolt", pt(c, h, "y", 1, x * h[0] * .8, 0, 1), 10, 8, G, Y, 1)) for x in (-1, -.35, .35, 1)]
    elif k == "Front plate" or k == "Chest": groove(*A_, "z", 1, h[0], 3); [on(o, lambda x=x, z=z: cyl("Screw", pt(c, h, "y", -1, x * h[0] * .62, z * h[2] * .72, 1), 8, 7, G, Y, 1)) for x in sides for z in sides]
    elif k == "Chest plate": plate(*A_, "y", -1, h[0] * 1.5, h[2] * 1.3)
    elif k in ("Gun case", "Case ring"): on(o, lambda: [cyl("Bolt", ((h[0] - 14) * cos(radians(a)), (h[0] - 14) * sin(radians(a)), s * h[2]), 8, 7, D if k == "Gun case" else G, Z, 1) for a in range(0, 360, 45) for s in sides])
    elif k == "Rail": [groove(*A_, "x", 1 if (o.matrix_basis @ V(c)).x > 0 else -1, h[1] * 1.1, 3, 0, -h[2] * .55)]; on(o, lambda: [cyl("Screw", pt(c, h, "x", j, y, -h[2] * .78, 1), 9, 7, G, X, 1) for y in (-380, -130, 130, 380)])
    elif k == "Helmet": [groove(*A_, "x", s, h[1] * 1.2, 3, 0, h[2] * .3) for s in sides]; vent(*A_, "y", 1, 0, 0) if 0 else None
    elif k == "Turret disc": on(o, lambda: [cyl("Bolt", (h[0] * .84 * cos(radians(a)), h[0] * .84 * sin(radians(a)), s * h[2]), 7, 6, G, Z, 1) for a in range(30, 390, 60) for s in sides])
    elif k == "Hull": [on(o, lambda x=x: cyl("Tow eye", pt(c, h, "z", -1, x * 150, -160, 0), 20, 20, G, X, 3)) for x in sides]
    elif k == "Fore deck": [groove(*A_, "z", 1, 4, h[1] * 1.8, x * 310) for x in (-1, 0, 1)]
    elif k == "Joint beam": [plate(*A_, "y", -1, 250, 70, x * 300, 0, A, True, 7) for x in sides]
    elif k == "Bay roof": plate(*A_, "z", 1, 150, 120, -130, 120); plate(*A_, "z", 1, 150, 120, 130, 120); vent(*A_, "z", 1, 100, 100, 0, 120, 4); trim(*A_, "y", 1, 380, 12, 0, 0, G, 8)
    elif k == "Enable shield": trim(*A_, "x", j, 90, 10, -10, 60, G, 6); on(o, lambda: [cyl("Screw", (c[0] + j * h[0], c[1] + a, c[2] + b), 7, 7, G, X, 1) for a, b in ((60, 40), (-70, -20))])
    elif k == "Enable axle": on(o, lambda: [cyl("Boss", (0, 0, s * h[2]), h[0] * .6, 10, G, Z, 3) for s in sides])
    elif k == "Crest": groove(*A_, "z", 1, 4, h[1] * 1.7); vent(*A_, "y", 1, h[0] * 1.3, h[2], 0, 0, 2)
    elif k == "Neck": on(o, lambda: [ring("Collar", (0, 0, z_), h[0], 5, G, Z) for z_ in (-h[2] * .35, h[2] * .35)])
    elif k == "Upper pylon": vent(*A_, "x", j, 220, 40, 0, 0, 2)
    else: return k not in ("Head", "Ear", "Door", "Hip", "Knee", "Elbow", "Knee cap")
    return True
#        部品、銘板の幅と高さ、前後と上下の位置、文字の幅、この高さより上の物だけ
MARKS = {"74": ("Column", 250, 126, 0, 330, 200, 0), "109": ("Shoulder box", 132, 104, -104, 0, 110, 0), "221": ("Shin", 190, 104, 0, 20, 160, 0), "283": ("Upper arm", 160, 100, 0, 10, 140, 0), "521": ("Shin", 196, 104, 0, 12, 164, 0), "32": ("Merge", 140, 104, 0, 0, 116, 1200), "132": ("Breech", 280, 116, 0, 0, 196, 1100), "04": ("Side armor", 200, 108, -30, 110, 170, 0), "10": ("Brow", 210, 74, 40, 0, 120, 0)}
BLADES = ("153", "151", "157", "257", "161")
BODY = {}                                            # 機番: (作り方, 人型の骨の位置, 部品の割り当て)
P_BUS = dict(hips=(0, 0, 300), spine=(0, 0, 400), chest=(0, 0, 520), neck=(0, 40, 690), head=(0, 30, 790), Shoulder=(200, 0, 560), UpperArm=(285, 0, 600), LowerArm=(420, -70, 602), Hand=(420, -300, 602), UpperLeg=(300, 0, 330), LowerLeg=(440, 0, 240), Foot=(440, -60, 80))
R_HEAD = [("Head|Visor|Eye|Ear|Groove|Crest", "head"), ("Neck", "neck")]
R_BUS = R_HEAD + [("Barrel|Muzzle|Bore|Out|Band|Hook.*|Collar|Curl|Inverted out", "*Hand"), ("Breech", "*LowerArm"), ("Enable.*", "*Shoulder"), ("Input", "*LowerArm"), ("Fender|Pylon", "*UpperLeg"), ("Road wheel|Cap", "*LowerLeg"), ("Track|Shoe", "*Foot"), ("Hull|Glacis|Core sill", "hips")]
for q in ("240", "241", "244", "245", "540", "541", "760"): BODY[q] = (globals()[f"u{q}P"], P_BUS, R_BUS)
P_SEL = dict(hips=(0, 0, 440), spine=(0, 60, 540), chest=(0, 150, 700), neck=(0, 150, 930), head=(0, 150, 990), Shoulder=(300, 190, 880), UpperArm=(430, 190, 900), LowerArm=(430, -270, 1165), Hand=(430, -500, 960), UpperLeg=(400, 200, 460), LowerLeg=(480, 300, 380), Foot=(520, 330, 120))
R_SEL = R_HEAD + [("Blade|Spine|Heat|Inverted out|Twin yoke", "*Hand"), ("Fore arm", "*LowerArm"), ("Upper arm|Elbow", "*UpperArm"), ("Shoulder|Arm post|Enable latch", "*Shoulder"), ("Fender", "*UpperLeg"), ("Wheel|Hub|Cap", "*LowerLeg"), ("Steer|Fork arm", "hips"), ("Floor|Belly|Merge|Feed|Input|Select.*|Shared.*|Post.*|Out link", "hips")]
for q, f_ in (("153", u153Q), ("151", u151P), ("157", u157P), ("257", u257P)): BODY[q] = (f_, P_SEL, R_SEL)
P_RING = dict(hips=(0, 0, 500), spine=(0, 0, 600), chest=(0, 0, 780), neck=(0, 0, 1040), head=(0, -10, 1120), Shoulder=(300, 0, 960), UpperArm=(400, 0, 840), LowerArm=(470, 0, 800), Hand=(560, 0, 780), UpperLeg=(300, 0, 490), LowerLeg=(600, 0, 500), Foot=(700, 0, 110))
R_RING = R_HEAD + [("Barrel|Muzzle|Bore|Out|Hook.*|Collar", "*Hand"), ("Pod|Selected", "*LowerArm"), ("Hip|Thigh", "*UpperLeg"), ("Knee|Shin|Rod", "*LowerLeg"), ("Foot|Toe", "*Foot"), ("Lower ring|Lower deck|Bay floor", "hips")]
for q, f_ in (("138", u138Q), ("238", u238P), ("154", u154P), ("139", u139P), ("156", u156P)): BODY[q] = (f_, P_RING, R_RING)
P_LOW = dict(hips=(0, 0, 440), spine=(0, 60, 540), chest=(0, 150, 700), neck=(0, 150, 930), head=(0, 150, 1000), Shoulder=(260, 0, 780), UpperArm=(340, 0, 760), LowerArm=(430, -60, 740), Hand=(430, -400, 740), UpperLeg=(400, 200, 460), LowerLeg=(480, 300, 380), Foot=(520, 330, 120))
R_LOW = R_HEAD + [("Barrel|Muzzle|Bore|Out|Band", "*Hand"), ("Breech|Pawl.*|Load port|Window", "*LowerArm"), ("Gun seat", "*UpperArm"), ("Fender", "*UpperLeg"), ("Wheel|Hub|Cap|Axle box|Hanger", "*LowerLeg"), ("Floor|Belly|Axle|Rail|Hood", "hips")]
P_TALL = dict(hips=(0, 30, 545), spine=(0, 30, 650), chest=(0, 30, 900), neck=(0, 0, 1190), head=(0, -10, 1270), Shoulder=(330, 40, 1010), UpperArm=(400, 40, 1010), LowerArm=(470, 0, 1030), Hand=(470, -300, 1030), UpperLeg=(210, 0, 540), LowerLeg=(430, 0, 480), Foot=(460, 0, 140))
R_TALL = R_HEAD + [("Helmet.*|Crown.*|Visor.*|V window|Chin", "head"), ("Barrel.*|Muzzle|Bore|Out|Band|Turret.*|Small ring", "*Hand"), ("Breech|Input|Gun case|Case.*|Intake.*", "*LowerArm"), ("Rack.*|Brace.*|Trunnion", "*UpperArm"), ("Shoulder", "*Shoulder"), ("Hip.*|Thigh|Rod.*", "*UpperLeg"), ("Knee.*|Shin|Fork|Bogie", "*LowerLeg"), ("Foot|Sole|Wheel|Hub|Cap|Axle|Ankle.*", "*Foot"), ("Pelvis|Turntable.*", "hips")]
for q, f_ in (("161", u161P), ("193", u193Q), ("191", u191P)): BODY[q] = (f_, P_LOW, R_LOW)
for q, f_ in (("393", u393R), ("574", u574R), ("374", u374R), ("573", u573R)): BODY[q] = (f_, P_TALL, R_TALL)
def bi(dz=0): return dict(hips=(0, 30, 640 + dz), spine=(0, 30, 720 + dz), chest=(0, 30, 900 + dz), neck=(0, 0, 1150 + dz), head=(0, -10, 1260 + dz), Shoulder=(340, 30, 1040 + dz), UpperArm=(430, 20, 1030 + dz), LowerArm=(440, -20, 850 + dz), Hand=(440, -300, 840 + dz), UpperLeg=(170, 30, 610 + dz), LowerLeg=(228, 30, 405 + dz), Foot=(235, 0, 110))
R_BI = R_HEAD + [("Barrel|Muzzle|Bore|Out|Band|Blade|Heat|Spine|Fist.*|Knuckle|Finger|Sum ring|Carry out", "*Hand"), ("Forearm|Wrist.*|Breech|Blade root|Elbow.*|Bit|Carry breech", "*LowerArm"), ("Upper arm|Arm band|Stack.*|Column.*|Window.*|Set claw|Turret base|Mast|Tube.*|Slot|Slider|Time.*|Trigger|Carry mount", "*UpperArm"), ("Shoulder.*", "*Shoulder"), ("Hip|Thigh", "*UpperLeg"), ("Knee.*|Shin|Leg.*|Input", "*LowerLeg"), ("Sole|Boot|Wheel|Axle|Hub|Cap|Fork|Bogie|Hanger", "*Foot"), ("Pelvis|Skirt.*", "hips")]
for q, f_, dz in (("74", u74P, 0), ("221", u221Q, 0), ("283", u283Q, 0), ("521", u521T, -70)): BODY[q] = (f_, bi(dz), R_BI)
P_CRAWL = dict(hips=(0, 40, 560), spine=(0, 40, 620), chest=(0, 40, 780), neck=(0, -300, 780), head=(0, -440, 780), Shoulder=(290, 60, 900), UpperArm=(400, 100, 950), LowerArm=(480, 100, 1200), Hand=(480, -270, 1330), UpperLeg=(280, 40, 580), LowerLeg=(460, 40, 560), Foot=(530, 40, 110))
R_CRAWL = R_HEAD + [("Snout|Brow|Antenna|Helmet|Visor", "head"), ("Barrel|Muzzle|Bore|Out|Band|Hook blade|J line|Invert ring|Jaw.*|Blade.*|Heat|Flip axle|Pile.*|High step|Low step|Claw.*", "*Hand"), ("Breech|Upper|Elbow.*|Clock ring|Merge|Feed.*|Pod.*", "*LowerArm"), ("Arm base|Post|Rod|Rack.*|Fan.*|Mast|Mount", "*UpperArm"), ("Shoulder.*", "*Shoulder"), ("Hip|Thigh|Fork|Arch|Input", "*UpperLeg"), ("Knee.*|Shin|Low knee|Curl leg|J mark|K mark", "*LowerLeg"), ("Sole|Ankle|Low shin|Wheel|Axle|Hub|Cap", "*Foot"), ("Pelvis|Cross beam|Beam mount|Turntable.*", "hips")]
P_CAR = dict(P_CRAWL, neck=(0, -20, 960), head=(0, -30, 1090), Shoulder=(290, 0, 640), UpperArm=(480, 0, 700), LowerArm=(480, 0, 1000), Hand=(480, -300, 1100))
P_TRI = dict(P_CRAWL, neck=(0, 0, 1070), head=(0, 0, 1130), Shoulder=(260, 0, 850), UpperArm=(310, 0, 790), LowerArm=(440, 100, 790), Hand=(560, 140, 790), LowerLeg=(560, 40, 400), Foot=(570, 40, 60))
for q, f_, p_ in (("109", u109R, P_CRAWL), ("04", u04R, P_CRAWL), ("132", u132Q, P_CRAWL), ("32", u32Q, P_CAR), ("10", u10R, P_TRI)): BODY[q] = (f_, p_, R_CRAWL)
R_TS = [("TS (head|bezel|screen|eye|dial|handle|vent).*", "head"), ("TS neck|Neck", "neck"), ("Barrel|Muzzle|Bore|Out|Band|Blade", "*Hand"), ("TS breech.*|TS leaf|Leaf.*", "*LowerArm"), ("Scissor lift|Lift.*|Arm|Rod guide|Link.*|Select rod|Pendulum.*|Bob|Gimbal.*|Bearing.*|Frame", "*UpperArm"), ("Hip.*|Wishbone|Damper.*|Track beam", "*UpperLeg"), ("Scissor|Tie|Knee|Crank.*|Knuckle|TS fender|TS cover.*|Bogie.*|Bell crank|Spring.*", "*LowerLeg"), ("TS foot.*|TS sole|Wheel|Rim.*|Track|Shoe|Cap", "*Foot"), ("TS hull.*|TS base", "hips")]
def drawn(fn):                                       # 調べた機構の描き込みを足した形
    def go(): global DT; DT = True; fn(); DT = False
    return go
BODY["4030"] = (drawn(u4030Q), dict(hips=(0, 40, 610), spine=(0, 40, 700), chest=(0, 40, 850), neck=(0, -40, 1130), head=(0, -60, 1190), Shoulder=(290, 20, 800), UpperArm=(380, 10, 790), LowerArm=(470, 20, 960), Hand=(470, -300, 1090), UpperLeg=(250, 0, 590), LowerLeg=(440, 0, 330), Foot=(460, 0, 100)), R_TS)
BODY["4052"] = (drawn(u4052P), dict(hips=(0, 40, 390), spine=(0, 40, 560), chest=(0, 40, 760), neck=(0, 0, 1110), head=(0, -10, 1210), Shoulder=(150, 40, 1062), UpperArm=(300, 40, 1062), LowerArm=(470, 40, 1062), Hand=(600, 40, 1062), UpperLeg=(220, 40, 370), LowerLeg=(420, 40, 290), Foot=(590, 40, 180)), R_TS)
BODY["4060"] = (drawn(u4060Q), dict(hips=(0, 40, 240), spine=(0, 40, 320), chest=(0, 40, 420), neck=(0, -255, 520), head=(0, -350, 560), Shoulder=(180, 60, 640), UpperArm=(200, 60, 720), LowerArm=(200, 60, 1040), Hand=(180, -100, 1380), UpperLeg=(310, 40, 300), LowerLeg=(420, 40, 240), Foot=(420, 0, 100)), R_TS)
