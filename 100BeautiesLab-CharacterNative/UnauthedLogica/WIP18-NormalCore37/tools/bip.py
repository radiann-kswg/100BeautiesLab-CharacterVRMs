"""二本脚の体 (221・521)。球の割り：頭／左右=肩板とすね (±30°)／前=胸 (120°)／後ろ=背 (120°)／底の皿=骨盤"""
from reg import *; from reg import LO, HI, SA
SPEC = {"221": dict(drop=106, neck=62, out=116), "521": dict(drop=165, neck=81, out=112)}; WL = 30
def shoulders(un, out, down):
    add = un.add; H = headline(GAP)
    for j in (-1, 1):
        s = "right" if j < 0 else "left"; az = 0 if j > 0 else 180
        S = un.bone(s + "Shoulder", "chest", slide((j * out, 0, 0), .04, .26), (j * 110, 0, 52)); pv = V((j * 142, 0, 44)); P = un.bone(s + "Pauldron", S, lambda u, j=j, pv=pv: M.Translation((0, 0, -down * ease(u, .68, .88))) @ about(pv, (0, 1, 0), rad(j * 26) * ease(u, .66, .88)), pv)
        for q in (("chest", S), (S, P)): un.links.add(frozenset(q))
        for y in (-10, 10): add(f"Axle {s}{y}", rod((j * 34, y, 60), (j * 126, y, 60), 6), "violet", S); add(f"Axle sleeve {s}{y}", tube((j * 26, y, 60), (j * 74, y, 60), 6.4, 9), "joint", "chest")
        add(f"Shoulder block {s}", box((j * 131, 0, 56), (18, 44, 28), 2), "joint", S); add(f"Shoulder pin {s}", rod((j * 131, 0, 46), (j * 150, 0, 46), 10, 1.5), "brass", S)
        add(f"Pauldron {s}", patch(shade(az - WL, az + WL, H, LO - .2), 7, floor=roof_thin), "ivory", P); add(f"Pauldron rib {s}", box((j * 140, 0, 74), (12, 70, 14), 2), "joint", P)
        if j > 0:
            for t, h_, w_ in (("AM-LG", 8, None), ("7274IS" + un.n, -8, 54)): add(f"Type {t}", decal(text(t, 9, w_), (lambda h_: lambda x, y: surf(0)(x, y + 66 + h_))(h_)), "ink", P)
def frame_(un):
    add = un.add; un.links.add(frozenset(("hips", "chest")))
    add("Neck sleeve", tube((0, 0, -60), (0, 0, 52), 17.6, 22), "joint", "chest"); add("Yoke", cut(box((0, 0, 58), (56, 46, 18), 2), rod((0, 0, 40), (0, 0, 80), 17.6, 0)), "joint", "chest")
    add("Pelvis", patch([sph(a, HI + .2) for a in np.arange(0, 360, 6)], 9), "ivory", "hips"); add("Pelvis post", rod((0, 0, -168), (0, 0, -58), 14), "joint", "hips")
def b221(un):
    add = un.add; H = headline(GAP); LK = lambda *q: un.links.add(frozenset(q)); pv = V((0, -166, 38)); T = 32
    c = un.bone("ChestFront", "chest", lambda u: M.Translation((0, 0, 5 * ease(u, 0, .12))) @ about(pv, (1, 0, 0), rad(T) * ease(u, .04, .40)), pv); LK("chest", c)
    add("Chest front", patch(shade(-150, -30, H, LO - .2), 7, floor=roof_thin), "ivory", c); add("Shelf", box((0, 0, 0), (150, 60, 4), 1), "dark", c, tf=about(pv, (1, 0, 0), rad(-T)) @ M.Translation((0, -116, 108)))
    for x in (-10, 10): add(f"Chest bracket {x}", join(box((x, -90, 28), (8, 138, 12), 1.5), box((x * 2.6, -155, 32), (34, 12, 18), 1.5)), "joint", "chest")
    add("Chest beam", rod((-36, -157, 38), (36, -157, 38), 4.5), "brass", "chest"); add("Chest foot", box((0, -157, 46), (40, 12, 16), 1), "joint", c)
    add("Waist front", patch(gore(-150, -30, LO + .2, HI - .2), 8), "ivory", "chest"); add("Waist post", box((0, -142, -14), (110, 12, 84), 1.5), "joint", "chest")
    on = lambda x, y: surf(-90)(x, y + 80); add("Latch bed", decal(poly(rrect(122, 66, 8), 0, .01, 0), on, .4), "dark", c)                # 一発だけの脈
    P = dense([V(p) for p in ((-46, -16), (-20, -16), (-20, 16), (20, 16), (20, -16), (46, -16))], 4); add("One pulse", decal(ribbon(P, 7), on, .9), "cyan", c)
    for j, up_ in ((-1, 100), (1, 40)):                # 背の筒：右は長く、左は短い。三段の入れ子で昇る
        s = "R" if j < 0 else "L"; a0, a1 = (90, 150) if j < 0 else (30, 90); x, y = j * 50, 90
        B1 = un.bone("TubeMid" + s, "chest", slide((0, 0, up_), .20, .50), (x, y, 0)); B2 = un.bone("Tube" + s, B1, slide((0, 0, up_), .44, .76), (x, y, 0)); LK("chest", B1); LK(B1, B2); LK("chest", B2)
        add(f"Tube base {s}", tube((x, y, -106), (x, y, 26), 32.5, 37), "joint", "chest"); add(f"Tube mid {s}", tube((x, y, -104), (x, y, 60), 28, 32), "steel", B1); add(f"Barrel {s}", tube((x, y, -102), (x, y, 88), 20, 27.5), "ivory", B2); add(f"Bore {s}", tube((x, y, 88.3), (x, y, 95), 19, 29), "dark", B2)
        add(f"Tube shell {s}", patch(shade(a0, a1, H, HI - .2), 8, floor=roof_thin), "ivory", B2); add(f"Tube web {s}", cut(box((x, y + 12, 74), (70, 52, 9), 2), rod((x, y, 60), (x, y, 90), 27, 0)), "joint", B2)
        az = (a0 + a1) / 2; q = surf(az); add(f"Slot {s}", decal(poly([(x_, y_ + 10) for x_, y_ in rrect(20, 150, 6)], 0, .01, 0), q, .4), "dark", B2); add(f"Slide mark {s}", decal(poly([(x_, y_ + (66 if j < 0 else 20)) for x_, y_ in rrect(30, 22, 4)], 0, .01, 0), q, .9), "cyan", B2)
        add(f"Detent {s}", rod((j * 92, 106, 52), (j * 100, 114, 56), 8, 1.5), "violet", B2)
    add("Back frame", box((0, 60, -40), (150, 12, 60), 2), "joint", "chest")
def b521(un):
    add = un.add; H = headline(GAP); LK = lambda *q: un.links.add(frozenset(q))
    add("Back shell", patch(shade(30, 150, H, HI - .2, 81), 8, floor=roof_thin), "ivory", "chest"); add("Back frame", join(box((0, 104, 0), (120, 92, 12), 2), box((0, 60, 0), (90, 14, 90), 2)), "joint", "chest")
    add("Front plate", box((0, -60, -20), (170, 9, 160), 3), "ivory", "chest"); add("Front stay", box((0, -42, 10), (40, 34, 40), 2), "joint", "chest")
    add("Bolt", box((0, -96, -6), (18, 62, 186), 4), "cyan", "chest")                # 八段の歯が全部そろうと中央の錠が通る
    for i in range(8):
        for j in (-1, 1): add(f"Tooth {i}{j}", box((j * 33, -90, -88 + i * 23.5), (42, 54, 12), 2), "gold" if j < 0 else "violet", "chest")
    for j in (-1, 1):
        s = "R" if j < 0 else "L"; D = un.bone("Door" + s, "chest", slide((j * 52, 0, 0), .04, .30), (j * 90, -100, 0)); LK("chest", D); a0, a1 = (-150, -90) if j < 0 else (-90, -30)
        add(f"Door {s}", patch(shade(a0, a1, H, HI - .2), 8, floor=roof_thin), "ivory", D)
        for z in (-110, 88): add(f"Door rail {s}{z}", rod((j * 16, -76, z), (j * 104, -76, z), 4.5), "steel", D); add(f"Door sleeve {s}{z}", tube((j * 12, -76, z), (j * 60, -76, z), 5, 8.5), "joint", "chest"); add(f"Door lug {s}{z}", box((j * 98, -84, z), (12, 30, 14), 2), "joint", D)
        add(f"Rail post {s}", box((j * 44, -66, -106), (30, 18, 12), 2), "joint", "chest"); add(f"Rail post up {s}", box((j * 44, -66, 74), (30, 14, 26), 2), "joint", "chest")
def build(n):
    S = SPEC[n]; un = Unit(n); un.trunk((0, 0, 0), (0, 0, 40)); headset(un, (S["neck"], .0, .26), -56, 4.5); frame_(un); dict([("221", b221), ("521", b521)])[n](un)
    shoulders(un, *((20, 10) if n == "221" else (52, 14))); legs(un, {180: "right", 0: "left"}, S["drop"], S["out"], "sole", 0, WL); return un
