"""blender -b --factory-startup -P rough.py -- 10 32 132   新規機の通常姿の立体ラフ。部品関数は WIP17-Units10/rough/rough.py の前半を使う。mm、正面 -Y。"""
import sys, pathlib
from mathutils import Matrix as M
HERE = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path(r"D:\Unity UserFile\Claude Cowork Projects\100BeautiesLab-CharacterVRMs\100BeautiesLab-CharacterNative\UnauthedLogica\WIP17-Units10\rough\rough.py")
_f, __file__ = __file__, str(SRC)
exec(SRC.read_text("utf8").split("\ndef body():")[0])
R = 48
def prism(label, pts, y0, y1, m=A, b=10):          # XZ の多角形を Y 方向へ押し出す
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y0, z)) for x, z in pts])
    e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, vec=(0, y1 - y0, 0), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, label, (0, 0, 0), m, b)
def arc(label, cx, cz, r0, r1, a0, a1, y0, y1, m=A, b=8, n=20):   # XZ 面の円弧の板。角度は +X から上回り
    t = [radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return prism(label, [(cx + r1 * cos(a), cz + r1 * sin(a)) for a in t] + [(cx + r0 * cos(a), cz + r0 * sin(a)) for a in reversed(t)], y0, y1, m, b)
def turn(deg, fn):                                  # fn の部品を Z 軸まわりに回す (deg=0 が +X)
    old = set(col.objects); fn()
    for o in set(col.objects) - old:
        o.matrix_basis = M.Translation(offset) @ M.Rotation(radians(deg), 4, "Z") @ M.Translation(-offset) @ o.matrix_basis
def head(z, w, d, hh, y=0, eye=15, vz=0):
    box("Head", (0, y, z), (w, d, hh), A, hh * .22); box("Visor", (0, y - d / 2, z + vz), (w * .86, 22, 40), D, 8)
    cyl("Eye", (0, y - d / 2 - 13, z + vz), eye, 12, T, Y)

def u10B():
    prism("Chest", [(-205, 505), (-62, 505), (0, 385), (62, 505), (205, 505), (190, 440), (66, 285), (-66, 285), (-190, 440)], -80, 75, A, 14)
    prism("Notch", [(-50, 500), (50, 500), (0, 400)], -60, 60, D, 4)
    cyl("Neck", (0, 15, 505), 42, 70); head(548, 168, 150, 104, 12, 17, -22)
    for j in sides:
        for i in range(3): line("Input", [(j * (178 - 34 * i), -40, 508), (j * (178 - 34 * i), -92, 494), (j * (124 - 24 * i), -92, 400 - 14 * i), (j * 34, -92, 322)], 7, B)
    box("Merge", (0, -90, 316), (92, 24, 44), P, 8); cyl("Hip", (0, 0, 262), 78, 60, D, Z, 8)
    def leg():
        bar("Thigh", (40, 0, 262), (130, 0, 246), 58); cyl("Knee", (128, 0, 238), 40, 112, P, Y, 6)
        arc("Shell", 118, 140, 62, 112, 84, -62, -52, 52); arc("Curl", 104, 206, 20, 44, 60, 270, -44, 44, A, 5)
        for i in (-1, 0, 1): line("Input", [(118 + 114 * cos(radians(a)), i * 30, 140 + 114 * sin(radians(a))) for a in range(-50, 85, 9)], 6, B)
        box("Foot", (146, 0, 20), (112, 96, 40), D, 10); ring("Inverted out", (222, 0, 70), 17, 6, T, X)
    for d in (-140, -40, 90): turn(d, leg)
def u32B():
    for i in sides:
        for k in sides: box("Gate", (i * 62, 0, 330 + k * 62), (98, 150, 98), A, 16); cyl("Merge", (i * 62, -80, 330 + k * 62), 24, 18, P, Y)
    box("Cross post", (0, 45, 330), (60, 50, 230), D, 6); box("Cross beam", (0, 45, 330), (230, 50, 60), D, 6)
    cyl("Neck", (0, 0, 455), 40, 50); head(514, 176, 150, 96)
    box("Hip", (0, 0, 200), (170, 190, 54), D, 12)
    def corner():
        bar("Arm", (70, 0, 205), (196, 0, 190), 46)
        for y in sides:                                 # 2枚の弓板が先で1つに合わさる (ORの2入力)
            arc("Bow", 118, 92, 118, 146, 112, 22, *sorted((y * 8, y * 62)), A, 9)
            line("Input", [(118 + 150 * cos(radians(a)), y * 35, 92 + 150 * sin(radians(a))) for a in range(38, 112, 9)], 7, B)
        arc("Merge", 118, 92, 114, 156, 32, 12, -50, 50, P, 8); arc("Tip", 118, 92, 118, 160, 10, -4, -30, 30, T, 6)
    for d in (-140, -40, 40, 140): turn(d, corner)
    for i in sides:
        for k in sides: cyl("Wheel", (i * 160, k * 138, 66), 66, 52, D, X, 9); cyl("Hub", (i * 189, k * 138, 66), 30, 10, A, X)
def u132B():
    box("Deck", (0, 0, 318), (300, 230, 62), A, 12); box("Step shadow", (0, 0, 278), (252, 190, 30), D, 4); box("Lower deck", (0, 0, 240), (208, 160, 56), A, 10)
    box("Upper step", (0, 10, 366), (206, 170, 40), A, 10)
    box("Head low", (0, -8, 412), (196, 150, 60), A, 12); box("Head high", (14, 14, 452), (138, 108, 34), A, 8)
    box("Visor", (0, -84, 410), (168, 20, 32), D, 7); cyl("Eye", (0, -96, 410), 13, 12, T, Y)
    box("Loop bed", (0, -118, 318), (150, 12, 50), D, 5)
    line("Hysteresis", [(-62, -127, 302), (18, -127, 302), (30, -127, 334), (62, -127, 334)], 5, P); line("Hysteresis", [(62, -127, 334), (-18, -127, 334), (-30, -127, 302), (-62, -127, 302)], 5, P)
    def leg():
        bar("Thigh", (110, 0, 262), (236, 0, 262), 52)
        box("Knee high", (240, 0, 268), (112, 106, 86), A, 14); box("Shadow", (262, 0, 214), (92, 84, 30), D, 4)
        box("Knee low", (290, 0, 160), (112, 96, 84), A, 14); box("Shadow", (300, 0, 106), (80, 74, 30), D, 4)
        for y in sides: line("Guide", [(150, y * 32, 296), (190, y * 32, 318), (268, y * 32, 318), (302, y * 32, 268), (302, y * 32, 212)], 8, B)
        box("Pawl", (352, 0, 176), (24, 40, 34), P, 5); ring("Inverted out", (352, 0, 128), 15, 6, T, X)
        prism("Foot", [(258, 0), (372, 0), (372, 26), (330, 92), (272, 92)], -46, 46, D, 8)
    for d in (-142, -38, 38, 142): turn(d, leg)

def ears(z, w, y=0, hh=70):                         # 溝2本の耳板
    for j in sides:
        box("Ear", (j * (w / 2 + 6), y, z), (16, 78, hh), A, 6)
        for t in sides: box("Groove", (j * (w / 2 + 15), y + t * 16, z), (4, 8, hh * .62), D, 1)
def u10A():                                         # V字の斜面へ畳む板腕、広げた前脚、背の縦溝
    prism("Chest", [(-222, 505), (-62, 505), (0, 375), (62, 505), (222, 505), (206, 440), (66, 285), (-66, 285), (-206, 440)], -80, 75, A, 14)
    prism("Notch", [(-50, 500), (50, 500), (0, 392)], -60, 60, D, 4); box("Back slot", (0, 74, 345), (54, 14, 120), D, 4)
    cyl("Neck", (0, 15, 500), 42, 60); head(534, 172, 150, 100, 8, 17, -20); ears(536, 172, 8)
    for j in sides:
        for i in range(3): line("Input", [(j * (194 - 34 * i), -40, 508), (j * (194 - 34 * i), -92, 494), (j * (128 - 24 * i), -92, 400 - 14 * i), (j * 34, -92, 322)], 7, B)
        cyl("Shoulder", (j * 226, 0, 462), 34, 92, P, Y, 6); bar("Arm plate", (j * 238, 0, 440), (j * 150, 0, 326), 40, A, 104)
        bar("Forearm", (j * 146, 0, 322), (j * 128, -44, 296), 34, D, 70)
    box("Merge", (0, -90, 316), (92, 24, 44), P, 8); cyl("Hip", (0, 0, 262), 78, 60, D, Z, 8)
    def leg(out):
        bar("Thigh", (40, 0, 262), (130 + out, 0, 246), 58); cyl("Knee", (128 + out, 0, 238), 40, 112, P, Y, 6)
        arc("Shell", 118 + out, 140, 62, 112, 84, -72, -52, 52); arc("Curl", 104 + out, 206, 20, 46, 60, 285, -44, 44, A, 5)
        for i in (-1, 0, 1): line("Input", [(118 + out + 114 * cos(radians(a)), i * 30, 140 + 114 * sin(radians(a))) for a in range(-50, 85, 9)], 6, B)
        box("Foot", (142 + out, 0, 20), (118, 108, 40), D, 10); ring("Inverted out", (222 + out, 0, 70), 17, 6, T, X)
    for d, out in ((-148, 26), (-32, 26), (90, 50)): turn(d, lambda: leg(out))
def u32A():                                         # 四隅の凸肩が車輪を覆う低い四輪。中央は背景の通る十字
    cyl("Neck", (0, 40, 338), 38, 60); head(404, 194, 150, 92, 0); ears(404, 194)
    box("Spine", (0, 62, 262), (52, 40, 150), D, 6); box("Bridge", (0, 0, 330), (190, 150, 26), D, 8); box("Hip", (0, 0, 168), (150, 200, 44), D, 10)
    for i in sides:
        for k in sides: box("Gate", (i * 86, -4, 252 + k * 40), (112, 150, 66), A, 15); cyl("Merge", (i * 146, -20, 252 + k * 40), 17, 14, P, X)
    def corner():
        bar("Arm", (60, 0, 170), (196, 0, 176), 44)
        for y in sides:
            arc("Bow", 150, 96, 128, 164, 146, 28, *sorted((y * 7, y * 74)), A, 10, 26)
            line("Input", [(150 + 169 * cos(radians(a)), y * 41, 96 + 169 * sin(radians(a))) for a in range(44, 142, 9)], 7, B)
        arc("Merge", 150, 96, 124, 176, 40, 16, -62, 62, P, 8); arc("Tip", 150, 96, 128, 182, 13, -8, -36, 36, T, 6)
    for d in (-140, -40, 40, 140): turn(d, corner)
    for i in sides:
        for k in sides: cyl("Wheel", (i * 182, k * 152, 68), 68, 54, D, X, 9); cyl("Hub", (i * 212, k * 152, 68), 31, 10, A, X)
def u132A():                                        # 頭は低く1段、膝は上が外・下が内の2段
    box("Deck", (0, 0, 300), (292, 226, 56), A, 12); box("Step shadow", (0, 0, 264), (246, 186, 26), D, 4); box("Lower deck", (0, 0, 232), (200, 152, 46), A, 10)
    box("Neck", (0, 0, 334), (170, 130, 22), D, 4); box("Head", (0, -22, 376), (222, 158, 72), A, 14); box("Crown", (0, -10, 418), (150, 112, 16), A, 5); ears(376, 222, -22, 52)
    box("Visor", (0, -102, 374), (190, 20, 34), D, 7); cyl("Eye", (0, -114, 374), 13, 12, T, Y)
    box("Loop bed", (0, -114, 300), (150, 12, 46), D, 5)
    line("Hysteresis", [(-62, -123, 285), (18, -123, 285), (30, -123, 315), (62, -123, 315)], 5, P); line("Hysteresis", [(62, -123, 315), (-18, -123, 315), (-30, -123, 285), (-62, -123, 285)], 5, P)
    def leg():
        bar("Thigh", (100, 0, 252), (250, 0, 270), 50)
        box("Knee high", (274, 0, 282), (128, 118, 84), A, 13); box("Shadow", (258, 0, 222), (74, 78, 46), D, 4)
        box("Knee low", (252, 0, 158), (104, 98, 84), A, 13); box("Shadow", (258, 0, 104), (72, 72, 30), D, 4)
        for y, e in ((-1, 212), (1, 176)): line("Guide", [(150, y * 34, 306), (206, y * 34, 330), (318, y * 34, 330), (344, y * 34, 304), (344, y * 34, 238), (312, y * 34, e), (308, y * 34, e - 24)], 8, B)
        box("Pawl high", (340, 0, 282), (20, 44, 34), P, 5); box("Pawl low", (308, 0, 170), (20, 40, 30), P, 5); ring("Inverted out", (308, 0, 132), 14, 6, T, X)
        prism("Foot", [(196, 0), (322, 0), (322, 26), (286, 92), (228, 92)], -54, 54, D, 8)
    for d in (-134, -46, 38, 142): turn(d, leg)

def wleg(x, top, r=70, y=0):                        # 太い脛＋車輪の脚
    j = 1 if x > 0 else -1
    cyl("Hip", (x * .72, y, top), 34, 70, P, X, 6); bar("Thigh", (x * .8, y, top), (x, y + 24, top - 70), 52)
    box("Shin", (x, y + 6, (top - 70 + r) / 2 + 26), (104, 118, top - 70 - r + 30), A, 16)
    for i in sides: cyl("Wheel", (x + i * 30, y, r), r, 40, D, X, 9)
    cyl("Hub", (x + j * 52, y, r), r * .46, 8, A, X); box("Heel", (x, y + 62, r + 22), (74, 34, 60), D, 8)
def fleg(x, top):                                   # 太い脛＋平足の脚
    cyl("Hip", (x * .8, 0, top), 34, 66, P, X, 6); bar("Thigh", (x * .85, 0, top), (x, -8, top - 84), 54)
    cyl("Knee", (x, -10, top - 90), 30, 96, D, X, 5); box("Shin", (x, 0, (top - 60) / 2 + 12), (112, 122, top - 104), A, 16)
    box("Foot", (x, -22, 20), (124, 186, 40), D, 10)
def u74(arm):                                       # 独立した二柱。表と裏の窓が反対の値
    cyl("Waist", (0, 0, 268), 62, 50, D, Z, 6); box("Hip", (0, 0, 236), (170, 120, 46), A, 12)
    box("Chest", (0, 0, 330), (140 if arm else 150, 128, 96), A, 14); box("Fixed eye", (0, -68, 330), (18, 12, 66), T, 4)
    cyl("Neck", (0, 0, 386), 34, 40); h = 440 if arm else 432; head(h, 150, 138, 90); ears(h, 150)
    for j in sides:
        x, z = j * (206 if arm else 150), 420 if arm else 430
        if not arm: x = j * 158
        cyl("Pillar axle", (j * (118 if arm else 92), 0, 352 if arm else 330), 30, 90 if arm else 60, P, X, 6)
        box("Pillar", (x, 0, z), (104, 132, 312), A, 14); box("Cap", (x, 0, z + 160), (76, 100, 14), D, 4)
        for f, m in ((-1, T if j < 0 else D), (1, D if j < 0 else T)):
            box("Window bed", (x, f * 66, z + 34), (66, 10, 184), D, 5); box("Window", (x, f * 72, z + (74 if m is T else 74)), (42, 8, 80), T if m is T else P, 5)
        line("Clock", [(x - 26, -72, z - 140), (x - 26, -72, z - 92), (x, -72, z - 74), (x + 26, -72, z - 92), (x + 26, -72, z - 140)], 6, B)
        if arm:
            box("Wrist", (x, 0, z - 172), (64, 74, 36), D, 6)
            for t in sides: box("Finger", (x + t * 27, -6, z - 214), (30, 78, 62), A, 8)
        else: box("Pillar foot", (x, 0, z - 172), (78, 96, 36), D, 6)
        wleg(j * 104, 226, 66)
def u74A(): u74(True)
def u74B(): u74(False)
def u109(A_):                                       # 左右の顎。上はまっすぐなJ、下は輪で折り返すK
    box("Deck", (0, 40, 290), (150, 250, 70), A, 14); box("Valley", (0, -20, 336), (60, 170, 30), D, 6)
    cyl("Neck", (0, 70, 346), 38, 60); head(412, 160, 140, 88, 66); ears(412, 160, 66)
    def jaw():                                      # +X が前
        box("Jaw root", (96, 0, 300), (90, 74, 110), D, 10); cyl("Jaw axle", (76, 0, 300), 26, 100, P, Y, 5)
        prism("Upper jaw", [(60, 326), (60, 392), (190, 392), (330, 362), (330, 334), (300, 326)], -44, 44, A, 12)
        line("J", [(90, 0, 400), (190, 0, 400), (322, 0, 371)], 8, B)
        prism("Lower jaw", [(80, 224), (80, 282), (200, 282), (236, 262), (226, 232), (180, 218)], -38, 38, A, 11)
        ring("K_n", (252, 0, 252), 22, 8, T, Y)
        for i in range(3): prism("Upper tooth", [(196 + i * 42, 328), (226 + i * 42, 328), (211 + i * 42, 300)], -26, 26, D, 3)
    if A_:
        for j in sides:
            offs = j * 74; old = set(col.objects); turn(-90, jaw)
            for o in set(col.objects) - old: o.matrix_basis = M.Translation((offs, 60, 0)) @ o.matrix_basis
    else:
        for a in (-24, -156): turn(a, jaw)
    for j in sides:
        yf, xf = (-64, 150) if A_ else (-112, 96)
        cyl("Front hip", (j * (xf - 40), yf, 262), 32, 60, P, X, 5); bar("Front leg", (j * (xf - 20), yf, 262), (j * xf, yf, 226), 48)
        box("Front shin", (j * xf, yf, 138), (92, 96, 184), A, 14); box("Front foot", (j * xf, yf - 12, 20), (100, 124, 40), D, 9)
        line("J leg", [(j * xf, yf - 52, 222), (j * xf, yf - 52, 60)], 7, B)
        xr = 150
        cyl("Rear hip", (j * 100, 130, 270), 34, 60, P, X, 5); bar("Rear thigh", (j * 124, 130, 270), (j * xr, 230, 226), 56, A, 78)
        cyl("Rear knee", (j * xr, 236, 218), 36, 92, P, X, 5); bar("Rear shin", (j * xr, 232, 210), (j * xr, 158, 60), 74, A, 88)
        box("Rear foot", (j * xr, 150, 20), (100, 124, 40), D, 9); ring("K leg", (j * (xr + 50), 238, 218), 20, 7, T, X)
def u109A(): u109(True)
def u109B(): u109(False)
def u221(arm):                                      # 背に長短の角筒。長い溝と短い切欠き
    box("Hip", (0, 0, 238), (176, 122, 50), A, 12); cyl("Waist", (0, 0, 274), 58, 40, D, Z, 5)
    box("Chest", (0, 0, 348), (226, 136, 120), A, 16); box("Latch bed", (0, -70, 352), (112, 10, 54), D, 5)
    line("One pulse", [(-46, -78, 338), (-18, -78, 338), (-18, -78, 368), (18, -78, 368), (18, -78, 338), (46, -78, 338)], 5, T)
    cyl("Neck", (0, -6, 412), 34, 40); head(462, 154, 136, 88, -8); ears(462, 154, -8)
    box("Back frame", (0, 84, 350), (210, 40, 70), D, 8)
    for x, h, z, g in ((-68, 372, 414, 270), (68, 220, 372, 74)):
        box("Tube", (x, 140, z), (96, 92, h), A, 12); box("Bore", (x, 140, z + h / 2), (62, 60, 14), D, 5)
        box("Slot", (x, 188, z + h / 2 - 28 - g / 2), (24, 10, g), D, 4); box("Rod", (x, 192, z + h / 2 - 44), (34, 16, 26), T, 4)
        cyl("Detent", (x * 1.72, 140, z + h / 2 - 62), 17, 16, P, X); line("Trigger", [(x * 1.2, 90, 318), (x * 1.5, 0, 414), (x * 1.5, -72, 398)], 6, B)
    for j in sides:
        fleg(j * 92, 224)
        if not arm: box("Shoulder plate", (j * 124, 0, 372), (34, 110, 84), A, 10); continue
        w = 104 if j < 0 else 56
        cyl("Shoulder", (j * 140, 0, 378), 38, 60, P, X, 6); bar("Upper arm", (j * 168, 0, 374), (j * 184, 0, 300), 44)
        box("Forearm", (j * (190 + (16 if j < 0 else 0)), -18, 236), (w, 108 if j < 0 else 62, 136), A, 14)
        box("Hand", (j * (190 + (16 if j < 0 else 0)), -20, 152), (w * .66, 66, 38), D, 8)
def u221A(): u221(True)
def u221B(): u221(False)

def wheel(x, y, r, w=46, hub=1):
    cyl("Wheel", (x, y, r), r, w, D, X, 9)
    if hub: cyl("Hub", (x + (1 if x > 0 else -1) * (w / 2 + 2), y, r), r * .46, 8, A, X)
def windows(y, z, xs, w, h):                        # 奥まった窓。1つおきに点いた値
    for i, x in enumerate(xs): box("Window bed", (x, y, z), (w, 12, h), D, 4); box("Value", (x, y - 6, z), (w * .58, 10, h * .62), T if i % 2 == 0 else P, 4)
def u161A():                                        # 横一線の低床台車。四つの踵を一本の軸で同時に送る
    xs = [-165, -55, 55, 165]
    box("Bed", (0, 20, 118), (452, 210, 50), D, 12); box("Hood", (0, 24, 178), (470, 196, 76), A, 18)
    box("Window bar", (0, -76, 178), (452, 30, 66), A, 10); windows(-92, 180, xs, 78, 46)
    cyl("Common shaft", (0, -96, 124), 13, 470, P, X, 3)
    for x in xs:
        cyl("Heel cam", (x, -96, 124), 27, 40, B, X, 4); prism("Heel", [(x - 34, 44), (x + 34, 44), (x + 28, 100), (x - 28, 100)], -126, -74, A, 9)
    for x in xs: line("Load", [(x, 60, 217), (x, 96, 222), (x, 128, 196)], 6, B)
    cyl("Neck", (0, 34, 226), 40, 30, D); head(276, 172, 138, 74, 26, 15); ears(276, 172, 26, 54)
    for j in sides:
        for y in (-34, 98): wheel(j * 228, y, 62, 44)
        box("Fender", (j * 230, 32, 148), (58, 236, 22), A, 8)
    prism("Carry pawl", [(236, 190), (292, 206), (292, 226), (236, 218)], -12, 30, P, 5)
def u161B():                                        # 四窓を胸に持つ直立型
    box("Bed", (0, 16, 120), (300, 210, 50), D, 12); box("Skirt", (0, 16, 160), (316, 200, 40), A, 12); cyl("Waist", (0, 10, 200), 62, 50, D, Z, 6)
    box("Chest", (0, 0, 306), (356, 150, 160), A, 20); windows(-78, 314, [-126, -42, 42, 126], 64, 96)
    cyl("Common shaft", (0, -82, 244), 11, 330, P, X, 3)
    for x in (-126, -42, 42, 126): line("Load", [(x, -30, 390), (x, -72, 384), (x, -88, 366)], 6, B); cyl("Cam", (x, -84, 244), 19, 26, B, X, 3)
    cyl("Neck", (0, 0, 396), 38, 40); head(452, 168, 142, 86); ears(452, 168)
    for j in sides:
        for y in (-62, 92): wheel(j * 166, y, 70, 48)
        box("Fender", (j * 168, 15, 160), (58, 250, 22), A, 8); box("Shoulder plate", (j * 192, 0, 320), (30, 116, 96), A, 9)
def hull(x, w, lift, y1=250):                       # 前後が反る舟形の側枠 (YZ面)
    pts = [(-y1, 150 + lift), (-y1 + 34, 168 + lift), (-150, 178), (150, 178), (y1 - 34, 168 + lift), (y1, 150 + lift), (y1 - 60, 116 + lift * .28), (130, 78), (-130, 78), (-y1 + 60, 116 + lift * .28)]
    turn(90, lambda: prism("Hull", pts, -x - w / 2, -x + w / 2, A, 12))
def u193(boat):
    box("Bed", (0, 0, 122), (170, 300, 44), D, 10)
    for j in sides:
        if boat: hull(j * 128, 58, 116)
        else:
            box("Side", (j * 128, 0, 128), (58, 400, 84), A, 14)
            for y in sides: box("End post", (j * 128, y * 196, 234), (70, 70, 250), A, 13); box("Post cap", (j * 128, y * 196, 362), (48, 48, 12), D, 3)
        for y in sides: wheel(j * 188, y * 112, 66, 48)
        c = P if j < 0 else T                       # 左右で逆向きの送り爪 (加算/減算)
        z = 192
        line("Direction", [(j * 128, -j * 96, z), (j * 128, j * 96, z)], 8, B)
        turn(90, lambda: prism("Pawl", [(j * 70, z + 2), (j * 118, z + 2), (j * 70, z + 40)] if j > 0 else [(-70, z + 2), (-118, z + 2), (-70, z + 40)], -j * 128 - 13, -j * 128 + 13, c, 4))
    for i in range(4): box("Rack", (0, -81 + i * 54, 152 + (6 if i % 2 else 0)), (128, 36, 26), A, 6)
    box("Head post", (0, 0, 196), (70, 80, 64), D, 8); head(270 if boat else 276, 150, 132, 82, 0, 16); ears(270 if boat else 276, 150)
def u193A(): u193(True)
def u193B(): u193(False)
def stairs(x, y0, dy, z0, dz, w, d, h, f=-1):          # 四段の階段。値は段ごとに順に渡る
    for i in range(4):
        y, z = y0 + dy * i, z0 + dz * i
        box("Step", (x, y, z), (w, d, h), A, 10); box("Step face", (x, y + f * (d / 2 + 2), z), (w * .6, 8, h * .5), D, 3); cyl("Bit", (x, y + f * (d / 2 + 8), z), 9, 8, T if i % 2 == 0 else P, Y, 2)
def u393(leg):
    box("Hip", (0, 10, 232), (180, 130, 56), A, 13); cyl("Waist", (0, 10, 272), 56, 36, D, Z, 5)
    box("Chest", (0, 10, 338), (190, 138, 112), A, 16); cyl("Neck", (0, 4, 402), 36, 40); head(454, 160, 140, 90); ears(454, 160)
    for j in sides:
        x = j * 142; cyl("Hip axle", (j * 104, 10, 232), 36, 60, P, X, 6)
        box("Shin", (x, 40, 168), (112, 130, 150), A, 18)
        for i in sides: cyl("Wheel", (x + i * 32, 40, 78), 78, 44, D, X, 10)
        cyl("Hub", (x + j * 56, 40, 78), 36, 8, A, X)
        if leg: stairs(x, -78 - (24 if j > 0 else 0), 40, 92, 62, 104, 66, 56)
        else:
            box("Shoulder plate", (j * 112, 10, 356), (36, 110, 78), A, 10)
            stairs(j * 78, 214 + (34 if j > 0 else 0), -30, 262, 84, 116, 78, 74, 1); box("Back rail", (j * 78, 96, 372), (44, 70, 190), D, 5)
    if leg: line("Bridge", [(-142, -8, 312), (-104, -76, 372), (0, -74, 330), (104, -74, 268), (142, -128, 150)], 13, B)
    else: line("Bridge", [(-78, 176, 540), (-40, 186, 520), (30, 290, 340), (78, 304, 290)], 13, B)
def u393A(): u393(True)
def u393B(): u393(False)

def slab(label, pts, z0, z1, m=A, b=10):            # XY の多角形を Z 方向へ押し出す
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts])
    e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, label, (0, 0, 0), m, b)
def u138(up, hi=False):                                       # 3本の筋から8枚の扇へ。選んだ1枚だけ沈む
    box("Hip", (0, 30, 226), (190, 150, 54), A, 13); box("Chest", (0, 10, 312), (176, 150, 124), A, 18)
    cyl("Neck", (0, -10, 382), 36, 36); head(430, 156, 138, 86, -14); ears(430, 156, -14)
    cyl("Fan hub", (0, 104, 330 if up else 350), 50, 60, P, Y, 8)
    n = 8; ang = [18 + 144 * i / 7 for i in range(n)] if up else [a for j in (0, 1) for a in ([-14, 10, 34, 58] if j == 0 else [122, 146, 170, 194])]
    for i, a in enumerate(ang):
        sel = i == (3 if hi else 0); r0, r1 = 62, ((272 if sel else 208) if hi else 196 if sel else 268) if up else (190 if sel else 262); z = 330 if up else 350; w = 9 if up else 11
        prism("Rib", [(r * cos(radians(a + d)), z + r * sin(radians(a + d))) for r, d in ((r0, -w * 1.5), (r1, -w * .86), (r1, w * .86), (r0, w * 1.5))], 96 - (14 if sel and not hi else 0), 122 - (14 if sel and not hi else 0), P if sel else A, 7)
        c = (r1 - 20); ring("Port", (c * cos(radians(a)), 88 - (14 if sel and not hi else 0), z + c * sin(radians(a))), 11, 5, T if sel else D, Y)
    for i in (-1, 0, 1): line("Address", [(i * 34, -66, 262), (i * 34, -70, 330), (i * 44, -40, 376), (i * 26, 60, 384), (i * 12, 96, 340 if up else 372)], 7, B)
    for j in sides:
        cyl("Hip axle", (j * 104, 56, 226), 34, 56, P, X, 6); bar("Thigh", (j * 128, 56, 222), (j * 142, 96, 160), 54)
        box("Shin", (j * 142, 104, 104), (100, 116, 136), A, 16); box("Foot", (j * 142, 92, 18), (112, 164, 36), D, 9)
    cyl("Steer", (0, -84, 196), 30, 70, P); box("Fork", (0, -104, 146), (112, 60, 50), A, 11); wheel(0, -112, 66, 60, 0)
    for j in sides: box("Fork arm", (j * 44, -112, 96), (18, 56, 82), A, 6)
def u138A(): u138(True)
def u138B(): u138(False)
def u151(long):                                     # 8本の溝を広い背から二股の鼻先へ。短い方だけ反転環
    f = -196 if long else -128; w = 206 if long else 232
    slab("Back", [(-w, 190), (w, 190), (w, 90), (74, f), (-74, f), (-w, 90)], 176, 238, A, 16)
    slab("Belly", [(-w + 40, 170), (w - 40, 170), (w - 40, 80), (50, f + 20), (-50, f + 20), (-w + 40, 80)], 140, 180, D, 6)
    for i in range(8): x = (i - 3.5) * (w * 2 - 50) / 7; line("Input", [(x, 196, 214), (x, 184, 242), (x, 92, 242), ((i - 3.5) * 14, f + 40, 242)], 6, B)
    box("Mux gate", (0, f + 30, 236), (124, 44, 34), P, 8)
    L, S = (f - 150, f - 82) if long else (f - 74, f - 36)
    for j, e in ((-1, L), (1, S)):
        slab("Fork", [(j * 14, f + 14), (j * 72, f + 14), (j * 60, e), (j * 22, e)], 168, 226, A, 11); cyl("Out", (j * 41, e - 4, 196), 14, 10, T, Y)
    ring("Inverted out", (41, S - 14, 196), 21, 6, T, Y)
    cyl("Neck", (0, 60, 254), 42, 40); head(312, 176, 142, 86, 52); ears(312, 176, 52)
    for j in sides: wheel(j * (w - 16), 128, 88, 54); box("Fender", (j * (w - 14), 128, 190), (70, 170, 26), A, 9)
    y = f + 34; cyl("Steer", (0, y, 132), 24, 50, P); wheel(0, y, 58, 52, 0)
    for j in sides: box("Fork arm", (j * 40, y, 84), (16, 50, 70), A, 5)
def u151A(): u151(True)
def u151B(): u151(False)
def u154(rnd):                                      # 4区画×4枚=16枚の裾。選んだ1枚だけ沈む
    cyl("Core", (0, 0, 268), 118, 110, D, Z, 10); (cyl("Roof", (0, 0, 336), 168, 44, A, Z, 14) if rnd else box("Roof", (0, 0, 336), (324, 324, 44), A, 18))
    cyl("Neck", (0, 0, 368), 44, 34); head(416, 170, 144, 86); ears(416, 170)
    def panel(x, y, i, w):
        s = i == 13; o = -16 if s else 0
        box("Panel", (x + o, y, 256), (26, w, 128), P if s else A, 7); box("Tip", (x + o + 4, y, 186), (24, w * .5, 14), T if s else D, 3)
    if rnd:
        for i in range(16): turn(-11.25 - 22.5 * i + 22.5, lambda: panel(204, 0, i, 70))
        for a in (0, 90, 180, 270): turn(a, lambda: box("Divider", (206, 0, 262), (40, 9, 150), B, 2))
    else:
        for q in range(4): turn(90 * q, lambda: [panel(196, (k - 1.5) * 84, q * 4 + k, 74) for k in range(4)])
        for a in (45, 135, 225, 315): turn(a, lambda: box("Divider", (262, 0, 262), (40, 34, 156), B, 5))
    def leg():
        bar("Thigh", (96, 0, 214), (232, 0, 168), 54); cyl("Knee", (236, 0, 164), 34, 90, P, Y, 6)
        bar("Shin", (240, 0, 158), (272, 0, 52), 76, A, 92); box("Foot", (280, 0, 20), (124, 112, 40), D, 10)
    for a in (-135, -45, 45, 135): turn(a, leg)
def u154A(): u154(True)
def u154B(): u154(False)

def torso(w=170, z=330, hz=226, d=130, neck=34, hw=150):      # 二脚・四脚で共用の腰・胸・頭
    box("Hip", (0, 0, hz), (w * .92, d * .9, 50), A, 12); cyl("Waist", (0, 0, hz + 36), 50, 34, D, Z, 5)
    box("Chest", (0, 0, z), (w, d, 110), A, 16); cyl("Neck", (0, 0, z + 64), neck, 44); head(z + 118, hw, 134, 84); ears(z + 118, hw)
def qleg(a, x0, z0, x1, foot=(112, 100)):           # 斜めへ出る関節脚
    def f():
        bar("Thigh", (x0, 0, z0), (x1 - 34, 0, z0 - 6), 52); cyl("Knee", (x1 - 30, 0, z0 - 10), 34, 92, P, Y, 6)
        bar("Shin", (x1 - 26, 0, z0 - 16), (x1 + 4, 0, 54), 74, A, 90); box("Foot", (x1 + 10, 0, 20), (*foot, 40), D, 10)
    turn(a, f)
def u04A():                                         # 肩に3枚ずつ、閉じた軸環を持つ反転板
    torso(150, 330)
    for j in sides:
        fleg(j * 84, 214); bar("Axle", (j * 70, 0, 352), (j * 262, 0, 352), 30, D)
        for i in range(3):
            x = j * (112 + 62 * i); box("Invert plate", (x, 0, 330), (46, 128, 176), A, 10); cyl("Pivot", (x, 0, 352), 25, 52, P, X, 4)
            line("Input", [(x, 40, 424), (x, -40, 424), (x, -72, 404)], 7, B); ring("Inverted out", (x, -70, 262), 17, 6, T, Y)
def u04B():                                         # 足首に閉じた輪を持つ六脚
    box("Long body", (0, 0, 236), (150, 420, 84), A, 20); box("Spine", (0, 40, 286), (70, 280, 24), D, 6)
    head(272, 150, 132, 84, -196); ears(272, 150, -196); box("Neck", (0, -130, 256), (76, 80, 60), D, 8)
    for y, a in ((-130, -32), (0, 0), (130, 32)):
        for j in sides:
            old = set(col.objects)
            turn(a if j > 0 else 180 - a, lambda: (cyl("Hip", (86, 0, 232), 30, 60, P, X, 5), bar("Thigh", (100, 0, 236), (210, 0, 262), 46, A, 62), cyl("Knee", (212, 0, 260), 30, 74, P, Y, 5),
                bar("Shin", (214, 0, 254), (252, 0, 70), 50, A, 62), bar("Ankle", (250, 0, 90), (257, 0, 20), 34, D), ring("Inverted out", (254, 0, 62), 38, 10, T, Z), box("Foot", (258, 0, 16), (92, 84, 32), D, 8), line("Input", [(104, 0, 266), (212, 0, 298), (246, 0, 240), (262, 0, 130)], 7, B)))
            for o in set(col.objects) - old: o.matrix_basis = M.Translation((0, y, 0)) @ o.matrix_basis
def u540A():                                        # 541と同じ床、縁だけ折り返す。左右の許可爪
    box("Bed", (0, 20, 268), (460, 210, 34), D, 8)
    for i in range(8):
        x = (i - 3.5) * 56; box("Lane", (x, 20, 296), (46, 220, 30), A, 7); line("Input", [(x, 126, 316), (x, -70, 316)], 6, B)
        turn(-90, lambda: arc("Curl", 88, 258, 34, 64, 90, -110, x - 23, x + 23, A, 6)); ring("Inverted out", (x, -92, 224), 12, 5, T, Y)
    for j in sides: cyl("Enable axle", (j * 244, -10, 300), 22, 40, P, X, 5); bar("Enable claw", (j * 258, 0, 300), (j * 258, -112, 344), 32, P, 26)
    cyl("Neck", (0, 40, 326), 40, 44); head(386, 160, 138, 84, 32); ears(386, 160, 32); box("Hip", (0, 20, 232), (210, 170, 50), A, 12)
    for a in (-140, -40, 40, 140): qleg(a, 80, 226, 214)
def u540B():                                        # 8枚の横板を抱く縦長の枠
    for j in sides:
        box("Frame", (j * 146, 10, 372), (38, 96, 410), A, 11); box("Sled", (j * 118, -10, 30), (96, 320, 36), D, 12); box("Shin", (j * 118, 10, 108), (92, 116, 130), A, 15)
        for y in (-116, 96): cyl("Sled wheel", (j * 118, y, 20), 20, 60, D, X, 4)
        cyl("Hip axle", (j * 118, 10, 184), 28, 96, P, X, 5); line("Enable rod", [(j * 146, -46, 196), (j * 146, -46, 552)], 7, P)
    for z in (190, 566): box("Frame bar", (0, 10, z), (330, 96, 36), A, 11); box("Enable latch", (0, -48, z), (56, 22, 26), P, 5)
    for i in range(8):
        z = 224 + 30 * i; box("Slat", (0, -4, z), (246, 96, 20), A, 5); line("Input", [(-112, -54, z), (52, -54, z)], 5, B); ring("Inverted out", (88, -54, z), 9, 4, T, Y)
    box("Backplate", (0, 40, 372), (252, 20, 350), D, 5); head(506, 160, 96, 72, -14, 15); 
def cross(x, y, z, L, w, a=34, m=A):                # 交点に軸を持つ2枚の板
    for d, yy in ((a, -11), (-a, 11)):
        c, k = L * cos(radians(90 - d)), L * sin(radians(90 - d)); bar("Cross", (x - c, y + yy, z - k), (x + c, y + yy, z + k), 20, m, w)
    cyl("Pivot", (x, y, z), 20, 62, P, Y, 4)
def u4030A():                                       # 四脚の肩で交わる4組の顎
    box("Deck", (0, 0, 250), (190, 190, 66), A, 15); box("Deck low", (0, 0, 208), (150, 150, 30), D, 6); cyl("Neck", (0, 0, 290), 40, 40); head(346, 158, 138, 86); ears(346, 158)
    def f():
        for d, y in ((52, -16), (-52, 16)):
            c, k = 84 * cos(radians(90 - d)), 84 * sin(radians(90 - d)); bar("Jaw", (214 - c, y, 316 - k), (214 + c, y, 316 + k), 30, A, 44)
            line("Input", [(214 - c, y * 2.5, 316 - k), (214 + c, y * 2.5, 316 + k)], 6, B)
        cyl("Pivot", (214, 0, 316), 22, 88, P, Y, 4); box("Jaw seat", (206, 0, 236), (74, 74, 56), D, 6); ring("One of two", (262, 0, 214), 17, 6, T, X)
    for a in (-138, -42, 42, 138): qleg(a, 80, 226, 216); turn(a, f)
def u4030B():                                       # 二本の棒が交わるはさみ形の四脚
    box("Slim body", (0, 0, 330), (130, 260, 96), A, 18); box("Belly", (0, 0, 272), (96, 200, 30), D, 6); cyl("Neck", (0, -70, 384), 34, 36); head(434, 150, 132, 82, -76); ears(434, 150, -76)
    def f():
        cyl("Hip", (84, 0, 322), 32, 92, P, Y, 5)
        for y, p, q in ((-20, (92, 330), (262, 56)), (20, (96, 250), (252, 190))):
            pass
        bar("Scissor", (92, -22, 330), (236, -22, 54), 30, A, 34); bar("Scissor", (236, 22, 330), (120, 22, 54), 30, A, 34); cyl("Pivot", (172, 0, 184), 26, 92, P, Y, 5)
        bar("Tie", (92, 22, 326), (236, 22, 326), 26, D); prism("Claw", [(226, 318), (252, 342), (296, 268), (262, 292)], 6, 38, T, 4)
        line("Input", [(96, -44, 322), (236, -44, 54)], 6, B); line("Input", [(236, 44, 322), (122, 44, 60)], 6, B); box("Foot", (178, 0, 20), (178, 84, 40), D, 10)
    for a in (-128, -52, 52, 128): turn(a, f)
def u191A():                                        # 一本の送り軸と、向きを決める一つのレバー
    box("Bed", (0, 0, 122), (230, 380, 44), D, 10); box("Hull", (0, 0, 164), (250, 400, 56), A, 17)
    cyl("Clock shaft", (0, -84, 208), 15, 236, P, X, 3); cyl("Lever hub", (0, -84, 208), 36, 60, B, X, 6)
    bar("Lever", (0, -84, 214), (112, -84, 372), 30, A, 34); box("Lever knob", (122, -84, 384), (54, 46, 40), T, 10)
    for i in range(4): box("Bit bed", (-96 + 64 * i, -200, 166), (50, 12, 40), D, 4); box("Bit", (-96 + 64 * i, -207, 166), (28, 8, 22), T if i % 2 == 0 else P, 3)
    cyl("Neck", (0, 90, 204), 40, 36); head(258, 160, 138, 84, 84); ears(258, 160, 84)
    for j in sides:
        for y in sides: wheel(j * 160, y * 122, 74, 54)
        box("Fender", (j * 158, 0, 166), (66, 420, 22), A, 8)
def u191B():                                        # 背に立つ16等分の大車輪
    cyl("Disc", (0, 86, 372), 208, 44, A, Y, 10); cyl("Disc core", (0, 86, 372), 150, 54, D, Y, 6)
    for i in range(16): a = radians(22.5 * i); box("Tick", (180 * cos(a), 62, 372 + 180 * sin(a)), (16, 10, 16), T if i == 15 else B, 3)
    for i in range(4): a = radians(45 + 90 * i); box("Load plate", (104 * cos(a), 118, 372 + 104 * sin(a)), (62, 18, 62), P, 8)
    box("Chest", (0, -6, 296), (180, 130, 120), A, 17); cyl("Neck", (0, -16, 364), 34, 36); head(414, 150, 132, 82, -24); ears(414, 150, -24)
    bar("Direction", (0, 126, 372), (92, 126, 470), 22, T); box("Hip", (0, 0, 222), (160, 120, 46), A, 11); fleg(-104, 212); fleg(104, 212)
    bar("Tail", (0, 60, 224), (0, 236, 66), 58, A, 66); box("Tail foot", (0, 246, 20), (100, 110, 40), D, 9)
def u245(spool):
    ys = [(-1.5 + i % 4) * 34 for i in range(8)]
    if not spool:                                   # 左右対称の大梁を貫く8本。向きの楔だけ非対称
        box("Bed", (0, 10, 118), (250, 220, 44), D, 10); box("Pylon", (0, 10, 190), (130, 130, 110), A, 16)
        box("Beam", (0, 10, 268), (420, 176, 84), A, 18)
        for i in range(8): x = 0; line("Lane", [(-262, 10 + (i % 4 - 1.5) * 40, 250 + 38 * (i // 4)), (262, 10 + (i % 4 - 1.5) * 40, 250 + 38 * (i // 4))], 10, B)
        for j in sides: box("End bed", (j * 212, 10, 268), (14, 158, 72), D, 4)
        prism("Direction", [(-46, 246), (-46, 292), (52, 269)], -96, -78, T, 4); cyl("Neck", (0, 14, 320), 40, 34); head(374, 160, 138, 84, 4); ears(374, 160, 4)
        for j in sides:
            for y in sides: wheel(j * 158, 10 + y * 92, 72, 52)
    else:                                           # 両端の太い輪を8本の軸が貫く糸巻き
        cyl("Barrel", (0, 0, 176), 62, 250, D, X, 6); cyl("Band", (52, 0, 176), 92, 60, P, X, 9)
        for i in range(8): a = radians(45 * i + 22.5); line("Lane", [(-176, 78 * cos(a), 176 + 78 * sin(a)), (292, 78 * cos(a), 176 + 78 * sin(a))], 11, B); cyl("Tip", (296, 78 * cos(a), 176 + 78 * sin(a)), 13, 12, T, X, 3)
        for j in sides: cyl("Drive tyre", (j * 190, 0, 176), 176, 56, D, X, 14); cyl("Drive face", (j * 190, 0, 176), 140, 64, A, X, 12); cyl("Lane ring", (j * 190, 0, 176), 100, 70, D, X, 6)
        box("Head post", (0, 0, 288), (70, 70, 90), D, 8); head(366, 160, 134, 84); ears(366, 160)
        bar("Tail", (0, 40, 150), (0, 208, 74), 50, A, 60); wheel(0, 230, 44, 44, 0)
def u245A(): u245(False)
def u245B(): u245(True)
def u238A(): u138(True, True)
def u238B():                                        # 八角の筒から立つ一本の角。三つの浮上部
    def ngon(rad, n=8, o=22.5): return [(rad * cos(radians(o + 360 / n * i)), rad * sin(radians(o + 360 / n * i))) for i in range(n)]
    slab("Tube", ngon(150), 150, 372, A, 14); slab("Mouth", ngon(116), 368, 380, D, 4)
    for i in range(8):
        a = radians(45 * i); hi = i == 6; h = 560 if hi else 404; (cyl("Horn", (88 * cos(a), 88 * sin(a), (h + 340) / 2), 21, h - 340, A, Z, 7), cyl("Horn tip", (88 * cos(a), 88 * sin(a), h + 8), 17, 26, T if hi else D, Z, 6))
    box("Visor", (0, -140, 296), (112, 22, 42), D, 8); cyl("Eye", (0, -153, 296), 16, 12, T, Y); cyl("Hover core", (0, 0, 132), 84, 50, D, Z, 8)
    for i in (-1, 0, 1): line("Address", [(i * 28, -148, 158), (i * 28, -148, 258)], 7, B)
    def pod():
        bar("Pod arm", (90, 0, 150), (190, 0, 128), 46); slab("Pod", [(150, -84), (232, -66), (262, 0), (232, 66), (150, 84)], 40, 142, A, 15); slab("Skid", [(160, -66), (222, -52), (244, 0), (222, 52), (160, 66)], 0, 40, D, 7); cyl("Lift", (200, 0, 150), 26, 14, P)
    for a in (-90, 30, 150): turn(a, pod)
def u283A():                                        # 四つの和の窓と、横切る桁上げの橋
    box("Beam", (0, 0, 312), (470, 150, 96), A, 20); windows(-78, 306, [-165, -55, 55, 165], 80, 56); box("Hip", (0, 0, 238), (200, 160, 60), D, 9)
    for j in sides:
        for i in range(4): x = j * (74 + 44 * i); line("Input", [(x, 70, 352), (x, 0, 366), (x, -66, 354)], 7, B)
    line("Carry", [(-236, -96, 262), (-150, -104, 262), (150, -104, 372), (250, -96, 372)], 13, T); ring("Carry in", (-250, -96, 262), 20, 7, B, X); prism("Carry out", [(238, 350), (238, 394), (292, 372)], -112, -80, T, 5)
    cyl("Neck", (0, 16, 376), 38, 40); head(430, 160, 138, 84, 12); ears(430, 160, 12)
    for a in (-140, -40, 40, 140): qleg(a, 80, 232, 214)
def u283B():                                        # ひし形の胸と一本角
    prism("Diamond", [(0, 262), (178, 372), (0, 482), (-178, 372)], -72, 72, A, 18); prism("Inner", [(0, 306), (106, 372), (0, 438), (-106, 372)], -84, -66, D, 6)
    for x, z in ((0, 338), (52, 372), (0, 406), (-52, 372)): cyl("Sum", (x, -90, z), 15, 14, T if z != 406 else P, Y, 3)
    for j in sides:
        for i in range(4): line("Input", [(j * (150 - i * 26), -40, 396 + i * 16), (j * (138 - i * 26), -80, 392 + i * 12), (j * (92 - i * 14), -88, 378 + i * 10)], 6, B)
        cyl("Shoulder", (j * 176, 0, 372), 30, 64, P, X, 5); box("Short arm", (j * 210, -10, 316), (56, 84, 116), A, 13); box("Hand", (j * 210, -14, 246), (42, 60, 30), D, 6); fleg(j * 100, 206)
    box("Hip", (0, 0, 226), (150, 116, 50), A, 12); box("Carry in", (0, -72, 262), (40, 24, 26), B, 5)
    head(486, 150, 130, 74, -6, 15); ears(486, 150, -6, 52); prism("Carry horn", [(-20, 520), (20, 520), (0, 606)], -12, 22, T, 6)
def clover(z, sel=0, x=0, y=0, r=70, R0=92):        # 四つ葉の切替板。選んだ葉へ腕が伸びる
    cyl("Common", (x, y, z), 42, 44, D, Z, 6)
    for i in range(4):
        a = radians(-90 + 90 * i); cyl("Leaf", (x + R0 * 1.18 * cos(a), y + R0 * 1.18 * sin(a), z), r, 24, A, Z, 8); cyl("Contact", (x + R0 * 1.28 * cos(a), y + R0 * 1.28 * sin(a), z + 14), 16, 8, T if i == sel else D, Z, 2)
    a = radians(-90 + 90 * sel); bar("Wiper", (x, y, z + 28), (x + R0 * 1.3 * cos(a), y + R0 * 1.3 * sin(a), z + 28), 20, P)
def u4052A():                                       # 上下に重なる四つ葉
    cyl("Column", (0, 0, 236), 48, 330, D, Z, 6); clover(176, 1); clover(316, 1); head(426, 156, 136, 84); ears(426, 156)
    cyl("Column band", (0, 0, 246), 60, 40, B, Z, 5)
    for a in (-90, 0, 90, 180):
        turn(a, lambda: (bar("Axle arm", (30, 0, 108), (190, 0, 72), 44), box("Fender", (196, 0, 136), (120, 62, 22), A, 7), cyl("Wheel", (196, 0, 60), 60, 50, D, Y, 9), cyl("Hub", (196, -28, 60), 27, 8, A, Y), cyl("Hub", (196, 28, 60), 27, 8, A, Y)))
def u4052B():                                       # 両肩に並ぶ四つ葉。一本の選択棒でつなぐ
    torso(160, 326)
    for j in sides:
        wleg(j * 98, 220, 66); old = set(col.objects); clover(0, 1, 0, 0, 44, 60)
        for o in set(col.objects) - old: o.matrix_basis = M.Translation((j * 186, -20, 372)) @ M.Rotation(radians(90), 4, "X") @ o.matrix_basis
        cyl("Shoulder", (j * 104, 0, 352), 28, 70, P, X, 5); bar("Shoulder arm", (j * 100, 10, 356), (j * 186, 10, 372), 40)
    line("Select", [(-186, 34, 470), (-186, 40, 520), (186, 40, 520), (186, 34, 470)], 10, B)
def spiral(cx, cz, y0, y1, r0, dr, a0, da, w, gap=3, outs=(4, 5, 6, 7, 8, 9, 10, 12, 13, 14)):   # 14段の渦。外へ出る10段だけ窓
    for i in range(14):
        a = a0 + da * i; q = r0 + dr * i; arc("Stage", cx, cz, q, q + w, a, a + da - gap, y0, y1, A, 5, 6)
        m = radians(a + (da - gap) / 2); p = q + w / 2
        if i + 1 in outs: cyl("Q", (cx + p * cos(m), y0 - 3, cz + p * sin(m)), 9 if w < 50 else 13, 12, T if i % 2 else P, Y, 2)
def u4060A():                                       # 胸の真ん中の渦。中心が発振部
    box("Hip", (0, 10, 226), (170, 120, 50), A, 12); box("Back", (0, 40, 352), (170, 80, 220), D, 12); spiral(0, 356, -52, 14, 44, 6.2, 200, -46, 40)
    cyl("Oscillator", (0, -40, 356), 34, 50, P, Y, 6); bar("Pendulum", (0, -70, 356), (0, -70, 322), 12, B); cyl("Bob", (0, -70, 318), 12, 14, B, Y, 3)
    cyl("Neck", (0, 30, 478), 34, 46); head(546, 156, 134, 82, 22); ears(546, 156, 22)
    for j in sides: fleg(j * 96, 210)
def u4060B():                                       # 背を一周する14節。左右の短い履帯
    turn(-90, lambda: spiral(-30, 300, -58, 58, 78, 6.4, 236, -27.5, 60))
    for j in sides:
        turn(-90, lambda: prism("Track", [(-170, 28), (-136, 0), (136, 0), (170, 28), (170, 84), (130, 116), (-130, 116), (-170, 84)], -j * 128 - 38, -j * 128 + 38, D, 12))
        box("Track cover", (j * 128, 0, 118), (88, 270, 22), A, 8)
        for y in (-104, 0, 104): cyl("Roller", (j * 168, y, 56), 28, 8, A, X, 3)
    box("Bed", (0, 0, 112), (190, 250, 56), A, 14); cyl("Oscillator", (0, 30, 300), 40, 130, P, X, 6); bar("Pendulum", (70, 30, 300), (70, 30, 240), 14, B); cyl("Bob", (70, 30, 234), 18, 16, B, X, 3)
    box("Post", (0, 30, 216), (60, 60, 160), D, 7); box("Head post", (0, -128, 156), (80, 50, 40), D, 7); head(196, 150, 110, 78, -156, 15); ears(196, 150, -156, 54)

def hull3(label, rings, m=A, b=12):                 # (z, 幅, 奥行, y) の断面を重ねた凸の塊
    bm = bmesh.new()
    for z, w, d, y in rings:
        for x, yy in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)): bm.verts.new((x, y + yy, z))
    bmesh.ops.convex_hull(bm, input=list(bm.verts)); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, label, (0, 0, 0), m, b)
def bars4(x, y, z, w, dz, first, rot=False):        # 下ほど幅の広い4段 (Q0〜Q3)。先頭の丸はクロック入口
    for i in range(4): box("Stage", (x, y, z - dz * i), (w * (.34 + .2 * i), 10, dz * .56), A, 3)
    cyl("Clock in", (x - w * .36 if first else x + w * .36, y, z + dz * .1), 9, 10, T, Y, 2)
def frame93():                                      # 93(カウンタフ)と同じ骨格。兜形の頭・前の開いた樽形の胴・三脚の全方向車輪
    hull3("Helmet", [(452, 74, 84, -4), (486, 158, 140, -4), (536, 204, 186, 4), (572, 188, 168, 10), (592, 120, 110, 14)], A, 14)
    for j in sides: bar("V visor", (j * 4, -92, 511), (j * 92, -80, 524), 24, D, 20)
    cyl("Eye", (0, -104, 512), 12, 14, T, Y, 3); cyl("Neck", (0, 0, 446), 42, 30, D)
    barrel()
def barrel(see=False):                             # 前の開いた樽形の胴と肩
    box("Top frame", (0, 4, 432), (250, 186, 18), D, 5); box("Bottom frame", (0, 4, 236), (236, 190, 26), D, 9)
    if not see: box("Back shell", (0, 66, 334), (262, 76, 176), A, 26); box("Cavity", (0, 18, 334), (214, 40, 160), D, 6)
    for j in sides:
        box("Side shell", (j * 124, 0, 334), (42, 182, 180), A, 18)
        hull3("Pauldron", [(318, 30, 110, 6), (356, 56, 140, 4), (424, 46, 126, 4), (440, 24, 90, 4)], A, 10).matrix_basis @= M.Translation((j * 178, 0, 380)) @ M.Rotation(radians(-j * 10), 4, "Y") @ M.Translation((0, 0, -380))
        cyl("Shoulder", (j * 156, 0, 392), 26, 40, D, X, 5)
    for z in (262, 410): box("Front lip", (0, -80, z), (234, 22, 26), A, 8)
def tri93():                                        # 前二・後一。脛の三筋と全方向車輪
    def f():
        bar("Thigh", (46, 0, 226), (118, 0, 176), 44); hull3("Shin", [(70, 78, 70, 0), (112, 104, 96, 0), (186, 84, 82, 0)], A, 14).matrix_basis @= M.Translation((132, 0, 0))
        for y in (-18, 0, 18): line("Input", [(178, y, 164), (190, y, 150), (188, y, 122)], 9, B)
        cyl("Omni", (140, 0, 49), 44, 42, D, Y, 8)
        for i in range(8): a = radians(45 * i); cyl("Roller", (140 + 40 * cos(a), 0, 49 + 40 * sin(a)), 9, 40, D, Y, 3)
        for t in sides: cyl("Axle", (140, t * 23, 49), 15, 8, T, Y, 2)
    for a in (-138, -42, 90): turn(a, f)
def u393C():                                        # 胸に4段の表示器を二枚。左の末尾から右の先頭へ橋一本
    frame93(); tri93()
    for j in sides:
        box("Panel", (j * 55, -98, 334), (100, 14, 150), D, 7); bars4(j * 55, -108, 378, 88, 32, j < 0)
        bar("Upper arm", (j * 186, 0, 330), (j * 188, 0, 292), 36); box("Forearm", (j * 188, -4, 268), (60, 78, 74), A, 14); box("Cuff", (j * 190, -8, 222), (76, 100, 40), D, 8)
        for i in range(4): box("Value", (j * 190 + (i - 1.5) * 16, -60, 222), (9, 8, 24), T if i % 2 else B, 2)
    line("Bridge", [(-20, -112, 276), (0, -118, 276), (0, -118, 402), (18, -112, 402)], 9, B)
def u393D():                                        # 両腕がそのまま4段の表示器。胸の橋が二本の腕をつなぐ
    frame93(); tri93()
    box("Chest panel", (0, -98, 334), (196, 14, 120), D, 7)
    line("Bridge", [(-140, -106, 288), (-70, -114, 288), (70, -114, 380), (140, -106, 380)], 13, B); cyl("Joint", (0, -114, 334), 24, 18, P, Y, 4)
    for j in sides:
        for i in range(4):
            w = 52 + 13 * i; box("Arm stage", (j * 196, -6, 316 - 42 * i), (w, 84 + 9 * i, 34), A, 8); box("Value", (j * 196, -52 - 4.5 * i, 316 - 42 * i), (w * .56, 8, 16), T if i % 2 else P, 3)
        box("Arm spine", (j * 196, 0, 252), (34, 44, 160), D, 5)

def sector(label, r0, r1, a0, a1, z0, z1, m=A, b=8, n=10):      # 上から見た円弧の板
    t = [radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return slab(label, [(r1 * cos(a), r1 * sin(a)) for a in t] + [(r0 * cos(a), r0 * sin(a)) for a in reversed(t)], z0, z1, m, b)
def ringdec(n, r, sel, hi=False, crown=False, z=256, h=128, nin=3, start=-90.0):   # 154(デコ.4)と同じ丸屋根＋n枚の裾。負論理は沈み、正論理は起きる
    cyl("Core", (0, 0, z + 12), r - 86 if r > 150 else r - 44, h - 18, D, Z, 8); cyl("Roof", (0, 0, z + 80), r - 36, 44, A, Z, 14); st = 360 / n
    for i in range(n):
        a = start + st * i; on = i == sel; g = 2.6 if r > 150 else 5
        d = 0 if not on else (0 if hi else -18); up = (74 if hi and on else 0) + (62 if crown else 0) - (62 if crown and on and not hi else 0)
        sector("Panel", r - 13 + d, r + 13 + d, a - st / 2 + g, a + st / 2 - g, z - h / 2 + up, z + h / 2 + up, P if on else A, 7)
        c = radians(a); cyl("Out", ((r + 14 + d) * cos(c), (r + 14 + d) * sin(c), z - 34 + up), 10, 12, T if on else D, X, 2).matrix_basis @= M.Identity(4)
    for i in range(nin):                            # 入力の本数だけ屋根を渡る筋
        x = (i - (nin - 1) / 2) * 34; line("Address", [(x, r - 44, z + 100), (x, -(r - 58), z + 104), (x, -(r - 30), z + 92)], 7, B)
def dleg(x0=96, x1=232, z=214):
    bar("Thigh", (x0, 0, z), (x1, 0, 168), 54); cyl("Knee", (x1 + 4, 0, 164), 34, 90, P, Y, 6)
    bar("Shin", (x1 + 8, 0, 158), (x1 + 40, 0, 52), 76, A, 92); box("Foot", (x1 + 48, 0, 20), (124, 112, 40), D, 10)
def dhead(z=416): cyl("Neck", (0, 0, z - 48), 44, 34); head(z, 170, 144, 86); ears(z, 170)
def u138C(): ringdec(8, 204, 1); dhead(); [turn(a, dleg) for a in (-150, -30, 90)]
def u138D(): ringdec(8, 204, 1, crown=True); dhead(430); [turn(a, dleg) for a in (-150, -30, 90)]
def u238C(): ringdec(8, 204, 1, hi=True); dhead(); [turn(a, dleg) for a in (-150, -30, 90)]
def u238D(): ringdec(8, 204, 1, hi=True, crown=True); dhead(430); [turn(a, dleg) for a in (-150, -30, 90)]
def shift(v, fn):
    old = set(col.objects); fn()
    for o in set(col.objects) - old: o.matrix_basis = M.Translation(v) @ o.matrix_basis
def u139C(sels=(0, 3)):                                        # 4枚の輪を左右に。片方ずつ2本の入力と2本の脚
    for j, sel in zip((-1, 1), sels):
        shift((j * 138, 0, 0), lambda: (ringdec(4, 118, sel, nin=2, start=-90), ))
        for t in sides: shift((j * 138, 0, 0), lambda: turn((-90 + j * 34) if t < 0 else (90 - j * 34), lambda: dleg(50, 118, 206)))
    box("Yoke", (0, 0, 268), (60, 70, 60), D, 6); box("Head post", (0, 0, 330), (52, 64, 90), D, 6); head(416, 170, 144, 86); ears(416, 170)
def u139D():                                        # 4枚の輪を上下に二段。二脚
    ringdec(4, 148, 0, z=250, h=104, nin=0, start=-90); ringdec(4, 148, 3, z=384, h=104, nin=2, start=-90); cyl("Gap", (0, 0, 318), 96, 40, D, Z, 5)
    dhead(530)
    for j in sides: shift((j * 6, 0, 0), lambda: fleg(j * 92, 204))

RUN = None
def bus(end, split, cart=False, claws=(1, 1), over=0):   # 540(採用A案)と同じ床。end: curl=反転 / lip=非反転 / hook=開放端
    g = 26 if split else 0; top = 296
    if split:
        for j in sides: box("Bed", (j * (112 + g), 20, 268), (232, 210, 34), D, 8)
    else: box("Bed", (0, 20, 268), (460, 210, 34), D, 8)
    for i in range(8):
        x = (i - 3.5) * 56 + (g if i > 3 else -g); y1 = 126
        box("Lane", (x, 20 - over / 2, top), (46, 220 + over, 30), A, 7); line("Input", [(x, y1, 316), (x, -70 - over, 316)], 6, B)
        if end == "curl": turn(-90, lambda: arc("Curl", 88, 258, 34, 64, 90, -110, x - 23, x + 23, A, 6)); ring("Inverted out", (x, -92, 224), 12, 5, T, Y)
        if end == "lip": box("Lip", (x, -96 - over, top - 4), (38, 34, 22), D, 4); cyl("Out", (x, -116 - over, top - 4), 10, 10, T, Y, 2)
        if end == "hook":
            bar("Finger", (x, -84, top), (x, -128, 268), 28, A, 34); bar("Finger", (x, -128, 272), (x, -128, 186), 28, A, 34); bar("Finger tip", (x, -128, 190), (x, -104, 158), 26, A, 32); cyl("Dent", (x, -147, 214), 9, 6, T, Y, 2)
    w = 244 + g
    for j, up in zip(sides, claws):
        if RUN and up < 0: cyl("Enable axle", (j * w, 34, 300), 22, 40, P, X, 5); bar("Enable claw", (j * (w + 14), 34, 300), (j * (w + 14), 34, 196), 32, P, 26); continue   # 下向きの爪は前後の車輪の間へ
        cyl("Enable axle", (j * w, -10, 300), 22, 40, P, X, 5); bar("Enable claw", (j * (w + 14), 0, 300), (j * (w + 14), -112, 300 + 44 * up * (1 if up > 0 else 1.7)), 32, P, 26)
    cyl("Neck", (0, 40, 326), 40, 44); head(386, 160, 138, 84, 32); ears(386, 160, 32)
    if not cart:
        box("Hip", (0, 20, 232), (210, 170, 50), A, 12)
        for a in (-140, -40, 40, 140): RUN(a) if RUN else qleg(a, 80, 226, 214)
    else:
        box("Head yoke", (0, 40, 292), (76, 70, 50), D, 6)
        for j in sides:
            box("Pylon", (j * 132, 20, 218), (120, 150, 74), A, 14); box("Chassis", (j * 132, 20, 158), (108, 250, 50), D, 9)
            for y in (-86, 126): wheel(j * 132 + j * 26, y, 74, 60); 
            box("Fender", (j * 150, 20, 172), (96, 300, 20), A, 7)
def u541A(): bus("lip", False, over=70)
def u541B(): bus("lip", False)
def u244A(): bus("lip", True)
def u244B(): bus("lip", True, True)
def u240A(): bus("curl", True)
def u240B(): bus("curl", True, True)
def u241A(): bus("lip", True, claws=(1, -1))
def u241B(): bus("lip", True, True, claws=(1, -1))
def u760A(): bus("hook", True)
def u760B(): bus("hook", True, True)

# --- 151(採用B案)の低い車体に寄せたセレクタ
def selcar(split):
    cyl("Neck", (0, 70, 254), 42, 44); head(314, 176, 142, 86, 62); ears(314, 176, 62)
    if split: box("Yoke", (0, 100, 204), (110, 90, 44), D, 6)
    for j in sides:
        wheel(j * 216, 128, 88, 54); box("Fender", (j * 218, 128, 190), (70, 170, 26), A, 9)
        x = j * 112; cyl("Steer", (x, -84, 132), 22, 50, P); wheel(x, -84, 54, 44, 0)
        for t in sides: box("Fork arm", (x + t * 34, -84, 82), (14, 46, 66), A, 5)
def u153(split):                                    # 四本ずつが左右の鼻先へ。選択の横棒は共通
    selcar(split); g = 26 if split else 0
    for j in sides:
        slab("Back", [(j * g, 190), (j * 232, 190), (j * 232, 80), (j * 156, -128), (j * 68, -128), (j * g, 40)], 176, 238, A, 14); slab("Belly", [(j * (g + 14), 170), (j * 196, 170), (j * 196, 80), (j * 140, -110), (j * 84, -110), (j * (g + 14), 50)], 142, 180, D, 5)
        for i in range(4): x = j * (44 + 54 * i); line("Input", [(x, 196, 214), (x, 184, 242), (x, 70, 242), (j * (91 + 14 * i), -76, 242)], 6, B)
        box("Out nose", (j * 112, -148, 200), (54, 56, 50), A, 10); cyl("Out", (j * 112, -178, 200), 15, 12, T, Y)
    box("Shared select", (0, -92, 252), (330, 30, 24), P, 7)
def u157(split, up=False, two=False):               # 二本ずつが四つの出口へ。桁が選ぶ
    selcar(split); g = 30 if split else 0
    for j in sides:
        slab("Back", [(j * g, 190), (j * 232, 190), (j * 232, 60), (j * 214, -122), (j * g, -122)], 176, 238, A, 14); slab("Belly", [(j * (g + 12), 170), (j * 196, 170), (j * 196, -104), (j * (g + 12), -104)], 142, 180, D, 5)
        for k in (0, 1):
            x = j * (72 + 100 * k)
            for t in sides: line("Input", [(x + t * 28, 196, 214), (x + t * 28, 184, 242), (x + t * 28, 40, 242), (x, -20, 242), (x, -112, 242)], 6, B)
            box("Out nose", (x, -138, 200), (46, 44, 48), A, 9); cyl("Out", (x, -164, 200), 13, 12, T, Y)
        if two and not up: box("Select half", (j * 142, -66, 262), (210, 40, 32), P, 9)
        if two and up: bar("Select half", (j * 238, -66, 262), (j * 118, -66, 372), 34, P, 40)
        if up: box("Post", (j * 238, -66, 254 if two else 312), (26, 36, 70 if two else 176), D, 5)
    if not two: box("Select beam", (0, -66, 404 if up else 262), (510, 40, 32), P, 9)
def u153A(): u153(False)
def u153B(): u153(True)
def u157A(): u157(False)
def u157B(): u157(False, True)
def u257A(): u157(True)                              # 車体は割れても、選択の桁は共通の一本
def u257B(): u157(True, True, True)
# --- 273(現行機)の胴と四輪脚に寄せた8ビットの記憶
def reg(see):
    barrel(see); cyl("Neck", (0, 0, 446), 46, 30, D); head(500, 190, 160, 92); ears(500, 190)
    for j in sides:
        bar("Upper arm", (j * 186, 0, 330), (j * 188, 0, 292), 36); box("Forearm", (j * 188, -4, 268), (60, 78, 74), A, 14); box("Cuff", (j * 190, -8, 222), (76, 100, 40), D, 8)
        for i in range(4): box("Bit", (j * 190 + (i - 1.5) * 16, -60, 222), (9, 8, 24), T if j > 0 else B, 2)
        for y in (-78, 78): bar("Thigh", (j * 70, y * .6, 226), (j * 92, y, 190), 44); box("Shin", (j * 92, y, 142), (74, 84, 110), A, 14); wheel(j * 92, y, 50, 46, 0); cyl("Axle", (j * 118, y, 50), 18, 8, T, X, 2)
def u374(out):                                      # 入出力の歯が交互。クリア棒なし
    reg(False); y = -150 if out else -104; box("Chest box", (0, (y - 60) / 2, 338), (212, -60 - y, 146), A, 14); box("Face", (0, y - 4, 338), (190, 12, 126), D, 5)
    for i in range(8): x = (i - 3.5) * 22; box("Tooth", (x, y - 16, 372 if i % 2 else 304), (15, 20, 50), T if i % 2 else B, 3)
    box("Clock edge", (0, y - 14, 338), (180, 14, 10), P, 2)
def u573(vert):                                     # 透過。桟の間から背景が見通せる
    reg(True)
    for i in range(8):
        if vert: box("Louver", ((i - 3.5) * 25, -30, 334), (9, 120, 156), A, 2); box("Bit", ((i - 3.5) * 25, -92, 334), (9, 8, 60), T, 2)
        else: z = 268 + 19 * i; bar("Rung", (-104, -40, z), (104, -40, z), 9, A, 70); box("In", (-92, -80, z), (20, 14, 9), B, 2); box("Out", (92, -80, z), (20, 14, 9), T, 2)
def u574(step):                                     # 閉じた箱。左の入口と右の出口を中央の刃で断つ
    reg(False); box("Chest box", (0, -78, 338), (212, 40, 146), A, 12)
    if step: box("Out step", (56, -116, 338), (96, 44, 134), A, 10)
    for i in range(8):
        z = 283 + 15.5 * i; box("In", (-58, -100, z), (76, 10, 8), B, 2); box("Out", (58, -140 if step else -100, z), (76, 10, 8), T, 2)
    box("Clock blade", (0, -104, 338), (16, 34, 150), P, 4)
def u374A(): u374(True)
def u374B(): u374(False)
def u573A(): u573(False)
def u573B(): u573(True)
def u574A(): u574(True)
def u574B(): u574(False)
# --- 156 は 139 と同じ二つの輪。裾の先を開放端の垂れ指にする
def hang(sx, z, r, sels):                           # z は裾の下端。1枚に太い垂れ指を1本
    for i in range(4):
        d = 18 if i == sels else 0; q = radians(-90 + 90 * i); c, n = cos(q), sin(q); p = lambda k, h: (sx + (r - d + k) * c, (r - d + k) * n, z + h)
        bar("Open finger", p(6, 26), p(26, -22), 26, T if i == sels else A, 40); bar("Open finger", p(26, -18), p(-6, -62), 24, T if i == sels else A, 36)
def u156A():
    u139C((0, 0)); [hang(j * 138, 192, 118, 0) for j in sides]   # 選択線は左右で共通
def u156B():
    u139D(); hang(0, 334, 148, 3); hang(0, 198, 148, 0)
# --- 284・285 は対の四脚。交差する4+4本の筋と4段。284は上へ、285は下へ
def mul(hi, side):
    box("Torso", (0, 0, 312), (230, 170, 130), A, 18); box("Lattice bed", (0, -88, 312), (190, 14, 106), D, 5)
    for i in range(4):
        x = -54 + 36 * i; line("A", [(x - 24, -100, 270), (x + 24, -100, 354)], 6, B); line("B", [(x + 24, -110, 270), (x - 24, -110, 354)], 6, P)
    cyl("Neck", (0, -10, 388), 40, 40); head(436, 160, 138, 84, -20); ears(436, 160, -20)
    for i in range(4):
        if side: j = 1 if hi else -1; x = j * (140 + 46 * i); z = 330 + 52 * i if hi else 316 - 52 * i; box("Stair", (x, 0, z), (60, 150, 34), A, 8); cyl("P", (x, -80, z), 12, 10, T, Y, 2)
        elif hi: box("Stair", (0, 96 + 40 * i, 350 + 50 * i), (250 - 0 * i, 56, 34), A, 8); [cyl("P", (j * 131, 96 + 40 * i, 350 + 50 * i), 11, 10, T, X, 2) for j in sides]
        else: box("Stair", (0, -124 - 38 * i, 232 - 46 * i), (190 + 18 * i, 60, 32), A, 8); [cyl("P", (j * (99 + 9 * i), -124 - 38 * i, 232 - 46 * i), 11, 10, T, X, 2) for j in sides]
    if side: j = 1 if hi else -1; [bar("Stair rail", (j * 110, y, 300 if hi else 330), (j * 290, y, 470 if hi else 140), 20, D) for y in (50,)]
    elif hi: [bar("Stair rail", (j * 80, 80, 318), (j * 80, 226, 478), 20, D) for j in sides]
    else: [bar("Stair rail", (j * 70, -80, 250), (j * 70, -230, 76), 20, D) for j in sides]
    box("Hip", (0, 0, 234), (190, 150, 46), D, 9)
    for a in (-140, -40, 40, 140): qleg(a, 80, 230, 206)
def u284A(): mul(True, True)
def u284B(): mul(True, False)
def u285A(): mul(False, True)
def u285B(): mul(False, False)
# --- 521 は8歯どうしの比較台。中央の閂が落ちれば一致
def u521(arms):
    cyl("Neck", (0, 10, 452), 40, 44); head(502, 160, 138, 84, 6); ears(502, 160, 6); box("Hip", (0, 0, 236), (180, 140, 50), D, 9)
    for j in sides: fleg(j * 104, 214)
    if arms: box("Torso", (0, 40, 350), (220, 120, 180), A, 20)
    else: box("Spine", (0, 40, 350), (250, 60, 190), D, 8)
    y = -96 if arms else -30
    for j in sides:
        if arms: cyl("Shoulder", (j * 140, 20, 404), 32, 70, P, X, 6); bar("Upper arm", (j * 176, 20, 400), (j * 176, -60, 350), 44)
        box("Compare", (j * (118 if arms else 110), y, 348), (108, 84, 196), A, 14)
        for i in range(8): box("Tooth", (j * 48, y - 18, 264 + 24 * i), (36, 40, 12), B if j < 0 else P, 3)
    box("Bolt", (0, y - 18, 342), (20, 34, 210), T, 5)
def u521A(): u521(True)
def u521B(): u521(False)

# --- 283 は 82(ビアド) の体。二段の和の窓を四つにし、桁上げが順に渡る
def body82(boots=True):
    barrel(); cyl("Neck", (0, 0, 446), 46, 30, D); head(504, 200, 164, 100); ears(504, 200)
    box("Panel", (0, -98, 334), (196, 14, 154), D, 7)
    for j in sides:
        bar("Upper arm", (j * 186, 0, 330), (j * 188, 0, 292), 36); box("Forearm", (j * 188, -4, 268), (60, 78, 74), A, 14); box("Cuff", (j * 190, -8, 222), (76, 100, 40), D, 8)
        for i in range(4): box("Operand", (j * 190 + (i - 1.5) * 16, -60, 222), (9, 8, 24), B if i % 2 else T, 2)
        x = j * 84; bar("Hip", (j * 62, 0, 226), (x, 0, 190), 46)
        hull3("Boot", [(34, 138, 176, -14), (70, 122, 140, -6), (188, 84, 96, 0)], A, 12).matrix_basis @= M.Translation((x, 0, 0)); box("Sole", (x, -14, 18), (142, 184, 36), D, 9)
        for i in range(4): px = x + (i - 1.5) * 20; line("Pipe", [(px, -52, 168), (px, -78, 158), (px, -98, 92)], 8, B); cyl("Pipe end", (px, -101, 82), 9, 12, T, Y, 2)
def adder(grid):
    body82()
    w, h = (74, 58) if grid else (128, 27)
    P4 = [(42, 300), (-42, 300), (42, 372), (-42, 372)] if grid else [(0, 280 + 36 * i) for i in range(4)]     # S1 が下段
    for x, z in P4: box("Sum", (x, -108, z), (w, 12, h), A, 5)
    if grid: path = [(94, 266), (94, 336), (-90, 336), (-90, 408)]
    else: path = [(82, 266), (82, 298), (-82, 298), (-82, 334), (82, 334), (82, 370), (-82, 370), (-82, 406)]
    line("Carry", [(x, -116, z) for x, z in path], 6, B); cyl("Carry in", (path[0][0], -116, path[0][1]), 11, 14, B, Y, 2); cyl("Carry out", (path[-1][0], -116, path[-1][1]), 13, 16, T, Y, 2)
def u283C(): adder(False)
def u283D(): adder(True)

def u191(wheel16):                                  # 193(採用A案)の舟形。送りは一つ、向きは一本のレバー
    box("Bed", (0, 0, 122), (170, 300, 44), D, 10)
    for j in sides:
        hull(j * 128, 58, 116)
        for y in sides: wheel(j * 188, y * 112, 66, 48)
    for i in range(4): box("Rack", (0, -81 + i * 54, 152 + (6 if i % 2 else 0)), (128, 36, 26), A, 6)
    cyl("Clock shaft", (0, -128, 200), 14, 330, P, X, 3)
    box("Head post", (0, 0, 196), (70, 80, 64), D, 8); head(270, 150, 132, 82, 0, 16); ears(270, 150)
    if wheel16:
        cyl("Disc", (0, 128, 262), 118, 34, A, Y, 8); cyl("Disc core", (0, 128, 262), 78, 44, D, Y, 5); box("Disc post", (0, 128, 150), (60, 40, 60), D, 6)
        for i in range(16): a = radians(22.5 * i); [box("Tick", (98 * cos(a), 128 + t * 19, 262 + 98 * sin(a)), (11, 8, 11), T if i == 4 else B, 2) for t in sides]
        bar("Direction", (0, 156, 262), (52, 156, 322), 18, T)
    else:
        cyl("Lever hub", (128, 10, 196), 32, 70, B, X, 5); bar("Lever", (128, 10, 200), (128, 110, 372), 28, A, 34); box("Lever knob", (128, 118, 386), (52, 50, 40), T, 10)
def u191C(): u191(False)
def u191D(): u191(True)
def u245n(two):                                     # 540(採用A案)の床。前後とも同じ口で、向きの楔が通す側を決める
    up = 34 if RUN else 0; tops = (262 + up, 322 + up) if two else (296,)
    for n, top in enumerate(tops):
        box("Bed", (0, 0, top - 28), (460, 210, 30), D, 8)
        for i in range(8):
            x = (i - 3.5) * 56; box("Lane", (x, 0, top), (46, 244, 26), A, 7)
            for t in sides: box("Port", (x, t * 134, top - 2), (38, 34, 22), D, 4); cyl("Port end", (x, t * 154, top - 2), 10, 10, (T if (t < 0) == (n == 0) else B), Y, 2)
    z = tops[-1] + 20
    for j in sides:
        for n, top in enumerate(tops): d = -1 if n == 0 else 1; line("Direction", [(j * 168, -d * 80, top + 17), (j * 168, d * 80, top + 17)], 8, P) if top == tops[-1] else None
    def wedge(x, d): slab("Arrow", [(x - 40, -d * 30), (x + 40, -d * 30), (x, d * 60)], z - 4, z + 16, P, 4)
    [wedge(j * 168, 1 if two else -1) for j in sides]
    cyl("Enable axle", (-244, 0, z - 14), 22, 40, P, X, 5); bar("Enable claw", (-258, 0, z - 14), (-258, -112, z + 34), 32, P, 26)
    cyl("Neck", (0, 30, z + 12), 40, 44); head(z + 72, 160, 138, 84, 22); ears(z + 72, 160, 22)
    box("Hip", (0, 0, 218 + up / 2 if two else 228), (210, 170, 46 + up if two else 64), A, 12)
    for a in (-140, -40, 40, 140): RUN(a) if RUN else qleg(a, 80, 214, 214)
def u245C(): u245n(False)
def u245D(): u245n(True)

# --- 284・285 の再検討。82 の体に 4×4 の部分積の升。284 は重み4以上、285 は重み3以下の升が起きる
def cells(hi, y=-108, s=34, w=28):
    for a in range(4):
        for b in range(4):
            on = (a + b >= 4) == hi; box("Partial product", ((a - 1.5) * s, y - (9 if on else 0), 334 + (b - 1.5) * s), (w, 24 if on else 10, w), T if on else A, 4)
def u28xC(hi):                                      # 四枚の出力板。284 は頭の上の冠、285 は腰まわりの裾
    body82(); cells(hi)
    for i in range(4):
        if hi: box("Out plate", ((i - 1.5) * 50, 14, 574), (40, 96, 58), A, 9); box("P", ((i - 1.5) * 50, -36, 578), (22, 8, 34), T, 3)
        else: x = (i - 1.5) * 62; bar("Out plate", (x, -92, 246), (x * 1.12, -132, 166), 52, A, 22); bar("P", (x * 1.03, -121, 226), (x * 1.09, -139, 188), 24, T, 12)
def u28xD(hi):                                      # 四段の積み板。284 は両肩で上へ広がり、285 は両足で下へ広がる
    body82(); cells(hi)
    for j in sides:
        for i in range(4):
            if hi: w = 78 + 22 * i; x, z = j * (166 + w / 2), 372 + 38 * i; box("Stack", (x, 0, z), (w, 132 + 10 * i, 30), A, 8); box("P", (x, -(71 + 5 * i), z), (w * .4, 10, 14), T, 3)
            else: w = 112 + 22 * i; x, z = j * (92 + 8 * i), 172 - 42 * i; box("Stack", (x, -14, z), (w, 150 + 22 * i, 34), A, 8); box("P", (x, -(94 + 11 * i), z), (w * .4, 10, 15), T, 3)
        if hi: box("Stack post", (j * 200, 0, 420), (40, 60, 130), D, 6)
def u284C(): u28xC(True)
def u285C(): u28xC(False)
def u284D(): u28xD(True)
def u285D(): u28xD(False)

# --- バッファライン型 (A案の床と四脚) に B案の車輪を組み合わせる。進む向きは -Y
KR, WR = 184, 70                                    # 膝の出、膝車輪の半径
def tyre(x, y, z, r, w):
    cyl("Wheel", (x, y, z), r, w, D, X, 9); cyl("Hub", (x + (1 if x > 0 else -1) * (w / 2 + 2), y, z), r * .46, 8, A, X)
def thigh(a): turn(a, lambda: (bar("Thigh", (80, 0, 226), (KR - 4, 0, 220), 52), cyl("Knee", (KR, 0, 216), 34, 92, P, Y, 6)))
def leg_w(a):                                       # 足先そのものが車輪
    thigh(a); x, y = 236 * cos(radians(a)), 236 * sin(radians(a)); kx, ky = KR * cos(radians(a)), KR * sin(radians(a)); j = 1 if x > 0 else -1
    bar("Shin", (kx, ky, 206), (x, y, 112), 74, A, 84); box("Fork", (x, y, 128), (92, 64, 30), D, 7); [box("Fork arm", (x + t * 38, y, 88), (14, 40, 90), D, 5) for t in sides]; tyre(x, y, 62, 62, 54)
def side(x, y): j = 1 if x > 0 else -1; cyl("Drive axle", (j * 205, y, 206), 15, 130, D, X, 3); tyre(j * 280, y, 206, WR, 42)   # 床と縁の外側に置く
def knee(a):                                        # 前膝は縁と垂れ指の後ろへ寄せる
    a = {-140: -158, -40: -22, 40: 48, 140: 132}[a]; x, y = KR * cos(radians(a)), KR * sin(radians(a))
    turn(a, lambda: (bar("Thigh", (80, 0, 226), (KR - 4, 0, 220), 52), cyl("Knee", (KR, 0, 216), 34, 62, P, Y, 6))); side(x, y); return a, x, y
def leg_s(a):                                       # 歩行形: 足で立ち、膝の外側に車輪
    a, x, y = knee(a); turn(a, lambda: (bar("Shin", (KR + 4, 0, 210), (KR + 30, 0, 54), 70, A, 70), box("Foot", (KR + 34, 0, 20), (108, 96, 40), D, 10)))
def leg_d(a):                                       # 走行形: すねを後ろへ水平にたたみ、膝の車輪で走る
    a, x, y = knee(a); bar("Shin", (x, y + 10, 212), (x, y + 136, 212), 66, A, 62); box("Foot", (x, y + 152, 206), (84, 32, 80), D, 9)
def run(leg, make):
    def f():
        global RUN
        RUN = leg
        fn = make
        shift((0, 0, WR - 206), fn) if leg is leg_d else fn()
        RUN = None
    return f
for n, args, kw in ((540, ("curl", False), {}), (541, ("lip", False), {"over": 70}), (240, ("curl", True), {}), (241, ("lip", True), {"claws": (1, -1)}), (244, ("lip", True), {}), (760, ("hook", True), {})):
    for c, leg in (("W", leg_w), ("S", leg_s), ("R", leg_d)): globals()[f"u{n}{c}"] = run(leg, lambda args=args, kw=kw: bus(*args, **kw))

# --- 284・285 の合わせ案。答えの灯りは主役の四枚だけに置き、添える側は無灯で小さくする
def u284E():                                        # 主役=両肩の四段 / 添え=低い四枚の冠
    body82(); cells(True)
    for j in sides:
        box("Stack post", (j * 200, 0, 420), (40, 60, 130), D, 6)
        for i in range(4): w = 76 + 18 * i; x, z = j * (166 + w / 2), 372 + 36 * i; box("Stack", (x, 0, z), (w, 126 + 8 * i, 28), A, 8); box("P", (x, -(68 + 4 * i), z), (w * .4, 10, 13), T, 3)
    box("Crown bed", (0, 14, 552), (176, 84, 14), D, 5)
    for i in range(4): box("Crown", ((i - 1.5) * 42, 14, 572), (32, 74, 40), A, 8)
def u285E():                                        # 主役=腰の四枚の裾 / 添え=足首の低い四段
    body82(); cells(False)
    for i in range(4): x = (i - 1.5) * 62; bar("Out plate", (x, -92, 246), (x * 1.12, -132, 166), 52, A, 22); bar("P", (x * 1.03, -121, 226), (x * 1.09, -139, 188), 24, T, 12)
    for j in sides:
        for i in range(4): box("Stack", (j * (90 + 5 * i), -14, 100 - 25 * i), (124 + 14 * i, 160 + 13 * i, 19), A, 6)
u245S, u245R = run(leg_s, lambda: u245n(True)), run(leg_d, lambda: u245n(True))

# --- 72TS4052 (A案)・72TS4060 (B案) の描き込み。支え、軸受、懸架、継ぎ目を足して力の流れを見せる
def pol(r, a, z): return (r * cos(radians(a)), r * sin(radians(a)), z)
def tier(z, sel=0):                                 # 四つ葉の一段。葉は腕と座で軸受から支える
    cyl("Bearing", (0, 0, z), 70, 34, D, Z, 5)
    for i in range(4):
        a = -90 + 90 * i; x, y, _ = pol(122, a, 0); on = i == sel
        turn(a, lambda: (bar("Leaf arm", (56, 0, z - 14), (122, 0, z - 14), 34, D, 14), cyl("Pivot", (74, 0, z - 14), 11, 46, B, Y, 2)))
        cyl("Leaf", (x, y, z), 64, 22, A, Z, 7); cyl("Leaf bed", (x, y, z + 9), 44, 10, D, Z, 2); ring("Contact", (x, y, z + 15), 24, 5, T if on else B, Z); cyl("Leaf boss", (x, y, z - 18), 30, 16, D, Z, 4)
    a = -90 + 90 * sel; cyl("Wiper ring", (0, 0, z + 23), 82, 12, P, Z, 3)
    turn(a, lambda: (bar("Wiper", (70, 0, z + 25), (122, 0, z + 25), 30, P, 12), cyl("Wiper tip", (122, 0, z + 21), 15, 20, T, Z, 3)))
def u4052E():
    cyl("Chassis", (0, 0, 112), 92, 46, D, Z, 8); cyl("Chassis skirt", (0, 0, 126), 104, 18, A, Z, 6); tier(168, 1)
    cyl("Drum", (0, 0, 254), 86, 88, A, Z, 12); [cyl("Drum band", (0, 0, z), 90, 9, D, Z, 2) for z in (208, 300)]
    box("Plate bed", (0, -84, 254), (92, 16, 60), D, 5); box("Name plate", (0, -91, 254), (78, 10, 46), A, 4)
    tier(334, 1); cyl("Collar", (0, 0, 376), 88, 26, A, Z, 9); cyl("Neck", (0, 0, 398), 46, 30, D, Z, 5); head(452, 162, 138, 88); ears(452, 162)
    for a in (-135, -45):                           # 二本の選択棒が上下の切替を同時に回す
        line("Select", [pol(84, a, 192), pol(103, a, 202), pol(103, a, 346), pol(84, a, 356)], 8, B); [cyl("Rod guide", pol(100, a, z), 14, 14, D, Z, 3) for z in (226, 282)]
    for a in (-90, 0, 90, 180):
        def leg():
            for t in sides: bar("Upper arm", (78, t * 26, 124), (164, t * 26, 96), 15, D, 17); bar("Lower arm", (78, t * 26, 98), (164, t * 26, 62), 15, D, 17)
            box("Knuckle", (160, 0, 80), (30, 74, 58), A, 7); bar("Damper", (98, 0, 142), (152, 0, 86), 20, B); bar("Damper sleeve", (98, 0, 142), (124, 0, 115), 30, D)
            for t in sides: bar("Fork", (160, t * 37, 80), (212, t * 37, 62), 11, D, 32); cyl("Axle cap", (212, t * 43, 62), 16, 10, P, Y, 3)
            cyl("Wheel", (212, 0, 62), 62, 56, D, Y, 9); [cyl("Rim", (212, t * 27, 62), 38, 8, A, Y, 3) for t in sides]
            arc("Fender", 212, 62, 70, 82, 28, 150, -34, 34, A, 5)
        turn(a, leg)
def u4060E():
    cy, cz = 30, 334                                # 渦の中心。前は -Y
    def wheel14():
        spiral(-cy, cz, -58, 58, 78, 6.4, 236, -27.5, 60, 4)
        for i in range(14):
            a, q = 236 - 27.5 * i, 78 + 6.4 * i; arc("Joint", -cy, cz, q + 7, q + 52, a, a - 27.5 - (6 if i < 13 else 0), -50, 50, D, 3, 6)
            for t in sides: arc("Stage rib", -cy, cz, q + 46, q + 57, a - 3, a - 24.5, t * 57 - 5, t * 57 + 5, A, 3, 6)
            if i + 1 in (4, 5, 6, 7, 8, 9, 10, 12, 13, 14): m = radians(a - 11.75); cyl("Q bezel", (-cy + (q + 26) * cos(m), -59, cz + (q + 26) * sin(m)), 17, 8, D, Y, 2); cyl("Q", (-cy + (q + 26) * cos(m), -64, cz + (q + 26) * sin(m)), 11, 8, T if i % 2 else P, Y, 2)
    turn(-90, wheel14)
    cyl("Oscillator", (0, cy, cz), 38, 124, P, X, 6); cyl("Shaft", (0, cy, cz), 17, 186, D, X, 3)
    for k in (30, 150, 270): bar("Spoke", (0, cy, cz), (0, cy + 84 * cos(radians(k)), cz + 84 * sin(radians(k))), 24, D, 60)
    for j in sides:                                 # 左右の三角枠で軸を受け、渦の重さを車体へ渡す
        for y in (-86, 146): bar("A frame", (j * 82, y, 146), (j * 82, cy, cz), 20, D, 30); box("Frame shoe", (j * 82, y, 150), (34, 54, 26), A, 6)
        cyl("Axle housing", (j * 84, cy, cz), 30, 30, A, X, 6); bar("Tie", (j * 82, -46, 206), (j * 82, 106, 206), 14, D)
        def track():
            o = lambda k: [(-172, 30 + k), (-138, 6 + k), (138, 6 + k), (172, 30 + k), (172, 84 - k), (130, 114 - k), (-130, 114 - k), (-172, 84 - k)]
            x0 = j * 134; prism("Track", o(0), x0 - 36, x0 + 36, D, 9); prism("Side frame", [(x * .82, 60 + (z - 60) * .52) for x, z in o(0)], x0 + j * 30 - 8, x0 + j * 30 + 8, A, 5)
            for i in range(11): box("Shoe", (-130 + 26 * i, x0, 7), (15, 78, 14), D, 2)
            for t in sides:
                for z in (44, 70): box("Shoe", (t * 172, x0, z), (12, 78, 14), D, 2)
        turn(-90, track)
        for y, q in ((-116, 27), (-40, 21), (36, 21), (116, 27)): cyl("Road wheel", (j * 176, y, 58), q, 14, D, X, 4); cyl("Wheel cap", (j * 184, y, 58), q * .5, 8, B if y == 116 else A, X, 2)
        box("Fender", (j * 134, 6, 126), (86, 262, 14), A, 5); bar("Fender flap", (j * 134, -122, 126), (j * 134, -176, 104), 84, A, 13); bar("Fender flap", (j * 134, 134, 126), (j * 134, 178, 106), 84, A, 13)
    box("Hull", (0, 14, 100), (196, 260, 62), D, 10); turn(-90, lambda: prism("Bow", [(100, 70), (172, 76), (196, 104), (164, 140), (100, 140)], -92, 92, A, 8)); box("Stern", (0, 146, 112), (176, 40, 58), A, 9)
    for y in (-72, 132): box("Cradle", (0, y, 142), (120, 34, 34), A, 7)
    cyl("Neck base", (0, -158, 142), 44, 16, D, Z, 4); cyl("Neck", (0, -160, 160), 30, 36, D, Z, 5); head(210, 154, 112, 80, -176, 15); ears(210, 154, -176, 54)
    bar("Arm", (104, cy, cz), (104, cy, 252), 13, B); cyl("Arm hub", (102, cy, cz), 17, 14, B, X, 3); cyl("Bob", (104, cy, 246), 20, 18, B, X, 4)

# --- 283 の推敲。82 の丸い頭・樽の胴・太い裾の脚へさらに寄せ、284 と 285 の名残を二枚ずつ残す
def u283(main):
    barrel()
    for j in sides: hull3("Barrel side", [(250, 36, 120, 0), (292, 60, 168, 0), (376, 60, 168, 0), (418, 36, 120, 0)], A, 16).matrix_basis @= M.Translation((j * 128, 0, 0))
    cyl("Neck", (0, 0, 446), 52, 30, D); hull3("Head", [(458, 150, 100, 0), (478, 204, 138, 0), (528, 204, 138, 0), (562, 168, 110, 2), (574, 110, 74, 4)], A, 20)
    box("Visor", (0, -66, 504), (164, 22, 34), D, 8); cyl("Eye", (0, -79, 504), 13, 12, T, Y); box("Number bed", (0, -60, 545), (58, 26, 26), D, 6); ears(504, 204, 0, 62)
    box("Panel", (0, -98, 334), (200, 14, 158), D, 7)
    for i in range(4):
        z = 278 + 37 * i; box("Sum bed", (0, -104, z), (136, 10, 31), D, 5); box("Sum", (0, -109, z), (122, 12, 24), A, 5); cyl("Bit pin", (84 if i % 2 else -84, -108, z), 8, 12, T, Y, 2)
        if i < 3: x = 84 if i % 2 == 0 else -84; line("Carry", [(x * .8, -112, z), (x, -114, z), (x, -114, z + 37 * .62), (x, -114, z + 37), (x * .8, -112, z + 37)], 6, B)
    for j in sides:
        bar("Upper arm", (j * 186, 0, 330), (j * 188, 0, 292), 36); hull3("Forearm", [(236, 52, 66, -4), (262, 70, 88, -4), (300, 56, 70, -4)], A, 12).matrix_basis @= M.Translation((j * 188, 0, 0)); box("Cuff", (j * 190, -8, 218), (82, 106, 44), D, 9)
        for i in range(8): box("Operand", (j * 190 + (i - 3.5) * 8.6, -63, 218), (5, 8, 28), B if i % 2 else T, 1)
        x = j * 84; bar("Hip", (j * 62, 0, 226), (x, 0, 190), 46)
        hull3("Boot", [(34, 138, 176, -14), (70, 122, 140, -6), (188, 84, 96, 0)], A, 12).matrix_basis @= M.Translation((x, 0, 0)); box("Sole", (x, -14, 18), (142, 184, 36), D, 9)
        bar("Pipe bed", (x, -46, 176), (x, -84, 84), 86, D, 16)
        for i in range(4): px = x + (i - 1.5) * 18; line("Pipe", [(px, -56, 172), (px, -76, 158), (px, -100, 92)], 8, B); cyl("Pipe end", (px, -104, 82), 9, 12, T, Y, 2)
    if main:                                        # 284 の肩の積み板、285 の腰の裾
        for j in sides:
            for i in range(2): w = 84 + 20 * i; box("Stack", (j * (150 + w / 2), 0, 444 + 25 * i), (w, 118 + 12 * i, 17), A, 6); box("Stack light", (j * (150 + w / 2), -(61 + 6 * i), 444 + 25 * i), (w * .36, 7, 8), T, 2)
            box("Stack post", (j * 186, 0, 446), (44, 60, 44), D, 5)
            bar("Out plate", (j * 34, -92, 246), (j * 38, -122, 184), 50, A, 20); bar("P", (j * 35.5, -113, 226), (j * 37.5, -129, 200), 22, T, 10)
    else:                                           # 284 の低い冠、285 の足首の段
        box("Crown bed", (0, 6, 574), (100, 62, 14), D, 5); [box("Crown", (j * 23, 6, 588), (34, 54, 28), A, 8) for j in sides]
        for j in sides:
            for i in range(2): box("Stack", (j * (92 + 5 * i), -14, 66 - 24 * i), (138 + 14 * i, 172 + 14 * i, 17), A, 6)
def u283E(): u283(True)
def u283F(): u283(False)

# --- バッファライン型の採用形: 脚の無い車両型。割れない床と二枚床は左右の台車を橋でつなぐ
def bridge(): box("Chassis bridge", (0, 20, 158), (170, 130, 40), D, 8); box("Bridge cover", (0, 20, 184), (150, 150, 16), A, 5)
def u540V(): bus("curl", False, True); bridge()
def u541V(): bus("lip", False, True, over=70); bridge()
u240V, u241V, u244V, u760V = u240B, u241B, u244B, u760B
def u245V():
    global RUN
    RUN = lambda a: None; u245n(True); RUN = None; bridge()
    for j in sides:
        box("Pylon", (j * 132, 20, 218), (120, 150, 74), A, 14); box("Chassis", (j * 132, 20, 158), (108, 250, 50), D, 9); box("Fender", (j * 150, 20, 172), (96, 300, 20), A, 7)
        for y in (-86, 126): wheel(j * 158, y, 74, 60)

# --- 72TS の配色と造形。白・桜色・銀灰を主、赤を副、金を差し色。J=家電寄り、K=乗用車寄り。採用形の機構はそのまま使う
W, K, S = material("TS White", (.86, .85, .82), .05), material("TS Sakura", (.87, .40, .47), .08), material("TS Silver", (.40, .42, .45), .55)
RD, G = material("TS Red", (.60, .012, .02), .12), material("TS Gold", (.80, .47, .10), .75)
N, L = material("TS Rubber and glass", (.030, .032, .038), .1), material("TS Lamp", (1, .80, .50), 0, .7)
def soft(o, b):                                     # 角を大きく丸める
    q = o.modifiers.get("Chamfer")
    if q: q.width = b; q.segments = 6
    for f in o.data.polygons: f.use_smooth = True
    return o
def rr(w, h, q, k=8): return [(sx * (w / 2 - q) + q * cos(radians(a0 + 90 * i / k)), sy * (h / 2 - q) + q * sin(radians(a0 + 90 * i / k))) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(k + 1)]
def pill(label, p, size, m, rv, re):                # 上から見て角丸の箱
    w, d, h = size; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, -h / 2)) for x, y in rr(w, d, rv)]); e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, vec=(0, 0, h), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return soft(solid(bm, label, p, m, re), re)
def plate(label, x, y, z, w, h, t, m, q, b=3): return soft(prism(label, [(x + u, z + v) for u, v in rr(w, h, q)], y - t / 2, y + t / 2, m, b), b)   # 正面の角丸板
def side(label, pts, w, m, b=12, x=0):              # 横から見た形 (y, z) を左右へ押し出す
    turn(-90, lambda: soft(prism(label, [(-y, z) for y, z in pts], x - w / 2, x + w / 2, m, b), b))
def restyle(drop, rule):
    dflt = {A: W, D: S, B: G, P: RD, T: RD}
    for o in list(col.objects):
        lab = o.name[len(str(n)) + 1:].split(".")[0]
        if lab in drop: bpy.data.objects.remove(o)
        else: o.data.materials[0] = rule.get(lab, dflt.get(o.data.materials[0], o.data.materials[0]))
def fit(mm):                                        # DB の身長に合わせて全体を拡大
    bpy.context.view_layer.update(); k = mm / max((o.matrix_basis @ V(c))[2] for o in col.objects for c in o.bound_box)
    for o in col.objects: o.matrix_basis = M.Translation(offset) @ M.Scale(k, 4) @ M.Translation(-offset) @ o.matrix_basis
HEAD = ("Head", "Visor", "Eye", "Ear", "Groove")
def faceJ(z, y=0, w=174):                           # 携帯ラジオや炊飯器に近い、丸い箱の顔
    pill("TS head", (0, y, z), (w, 132, 104), W, 40, 24); pill("TS head base", (0, y, z - 37), (w + 3, 135, 32), K, 41, 11); pill("TS head belt", (0, y, z - 20), (w + 5, 137, 6), S, 42, 2)
    plate("TS bezel", 0, y - 66, z + 9, w * .82, 58, 12, S, 24); plate("TS screen", 0, y - 71, z + 9, w * .76, 48, 10, N, 20)
    for j in sides:
        plate("TS eye", j * 27, y - 77, z + 9, 15, 28, 6, L, 7, 2)
        cyl("TS dial seat", (j * (w / 2 + 3), y, z + 8), 32, 16, S, X, 4); cyl("TS dial", (j * (w / 2 + 13), y, z + 8), 25, 16, RD, X, 5); cyl("TS dial cap", (j * (w / 2 + 22), y, z + 8), 10, 5, G, X, 2)
    line("TS handle", [(-w * .30, y + 14, z + 46), (-w * .28, y + 14, z + 68), (-w * .20, y + 14, z + 76), (w * .20, y + 14, z + 76), (w * .28, y + 14, z + 68), (w * .30, y + 14, z + 46)], 8, S)
    for i in range(5): plate("TS vent", 0, y + 67, z + 26 - 9 * i, 86, 4, 4, N, 2, 1)
def faceK(z, y=0, w=176):                           # 小さな乗用車の前まわりを顔にする
    side("TS cabin", [(y - 58, z + 4), (y - 34, z + 52), (y + 44, z + 52), (y + 64, z + 4)], w - 22, W, 13)
    bar("TS windshield", (0, y - 55, z + 14), (0, y - 41, z + 42), w * .72, N, 8); bar("TS rear glass", (0, y + 62, z + 14), (0, y + 50, z + 40), w * .66, N, 8)
    for j in sides: side("TS side glass", [(y - 38, z + 12), (y - 24, z + 42), (y + 36, z + 42), (y + 48, z + 12)], 6, N, 2, j * (w / 2 - 9))
    side("TS nose", [(y - 80, z - 46), (y - 84, z - 8), (y - 72, z + 8), (y + 70, z + 10), (y + 80, z - 2), (y + 78, z - 46)], w, K, 14)
    pill("TS moulding", (0, y - 2, z - 22), (w + 4, 164, 6), S, 26, 2); pill("TS bumper", (0, y - 2, z - 44), (w + 8, 172, 15), S, 28, 6)
    for j in sides:
        cyl("TS lamp rim", (j * 55, y - 84, z - 8), 25, 14, S, Y, 4); cyl("TS lamp", (j * 55, y - 91, z - 8), 19, 10, L, Y, 4); plate("TS tail lamp", j * 62, y + 80, z - 12, 24, 16, 8, RD, 5)
        line("TS mirror stay", [(j * 70, y - 62, z + 6), (j * 84, y - 66, z + 26)], 3, S); pill("TS mirror", (j * 86, y - 66, z + 32), (24, 12, 16), S, 5, 4)
    for i in range(3): plate("TS grille", 0, y - 85, z - 1 - 9 * i, 54, 4, 8, S, 2, 1)
    cyl("TS stud", (0, y - 90, z - 10), 9, 8, G, Y, 2)
def ts4030(car):
    pill("TS neck", (0, -58, 388), (62, 62, 34), S, 30, 5); (faceK if car else faceJ)(452, -66)
    if car:
        side("TS body", [(-138, 292), (-142, 336), (-124, 356), (124, 358), (142, 340), (138, 292)], 152, K, 16); side("TS roof", [(4, 352), (24, 398), (102, 398), (126, 352)], 128, W, 13)
        for j in sides: side("TS side glass", [(20, 360), (34, 388), (96, 388), (110, 360)], 6, N, 2, j * 63); plate("TS tail lamp", j * 52, 142, 326, 30, 18, 8, RD, 6)
        bar("TS rear glass", (0, 121, 362), (0, 109, 388), 100, N, 8); pill("TS moulding", (0, 0, 318), (157, 284, 7), S, 26, 2); pill("TS bumper", (0, 0, 292), (160, 292, 15), S, 28, 6)
    else:
        pill("TS body", (0, 0, 340), (152, 268, 88), W, 50, 24); pill("TS body base", (0, 0, 304), (155, 271, 32), K, 51, 11); pill("TS belt", (0, 0, 321), (158, 274, 6), S, 52, 2)
        for i in range(6): pill("TS vent", (0, 26 + 13 * i, 384), (70, 5, 5), N, 2, 1)
        plate("TS badge", 0, 137, 346, 62, 26, 6, S, 8); cyl("TS button", (0, 112, 385), 12, 8, RD, Z, 3)
    def leg():                                      # 二本の銀の管が交わる脚。赤い軸と金の留め
        cyl("TS hip", (88, 0, 322), 34, 92, S, Y, 6); [cyl("TS hip cover", (88, t * 47, 322), 27, 12, W, Y, 5) for t in sides]
        line("TS scissor", [(92, -22, 330), (232, -22, 34)], 15, S); line("TS scissor", [(236, 22, 326), (124, 22, 34)], 15, S); line("TS tie", [(92, 22, 326), (236, 22, 326)], 12, S); cyl("TS elbow", (236, 11, 326), 20, 58, S, Y, 5)
        cyl("TS pivot", (172, 0, 184), 27, 82, RD, Y, 7); [cyl("TS pivot cap", (172, t * 43, 184), 12, 8, G, Y, 3) for t in sides]
        line("Input", [(100, -42, 316), (232, -42, 62)], 5, G); line("Input", [(232, 42, 318), (126, 42, 62)], 5, G)
        soft(prism("TS claw", [(228, 318), (250, 344), (290, 276), (262, 290)], -8, 30, RD, 6), 7)
        pill("TS sole", (178, 0, 9), (178, 88, 18), N, 34, 6); pill("TS foot", (178, 0, 33), (170, 80, 40), W if car else K, 34, 14); pill("TS foot belt", (178, 0, 21), (174, 84, 6), S, 35, 2)
    for a in (-128, -52, 52, 128): turn(a, leg)
def ts4052(car):
    u4052E(); restyle(HEAD + ("Fender", "Drum", "Drum band", "Plate bed", "Name plate", "Collar", "Upper arm", "Lower arm"), {"Wheel": N, "Rim": S, "Axle cap": G, "Chassis skirt": K, "Knuckle": S, "Leaf": W, "Leaf bed": S, "Wiper ring": S})
    if car:
        pill("TS drum", (0, 0, 236), (178, 178, 52), K, 88, 10); pill("TS drum top", (0, 0, 282), (170, 170, 44), W, 84, 10); pill("TS moulding", (0, 0, 260), (186, 186, 9), S, 92, 3); plate("TS plate", 0, -90, 234, 62, 28, 8, S, 6)
        for a in (-150, -30, 90): turn(a, lambda: cyl("TS port", (84, 0, 284), 13, 8, N, X, 3))
    else:
        pill("TS drum", (0, 0, 254), (182, 182, 88), K, 90, 20); pill("TS drum belt", (0, 0, 290), (184, 184, 7), S, 91, 2); plate("TS plate", 0, -90, 254, 74, 44, 10, S, 12); plate("TS plate glass", 0, -96, 254, 62, 32, 6, N, 9); [plate("TS mark", x, -100, 254, 7, 14, 4, L, 3, 1) for x in (-18, -6, 6, 18)]
    pill("TS collar", (0, 0, 372), (188, 188, 26), W, 92, 11); (faceK if car else faceJ)(452 if car else 456)
    for a in (-90, 0, 90, 180):
        def leg():
            for t in sides: line("TS arm", [(78, t * 26, 122), (162, t * 26, 94)], 9, S); line("TS arm", [(78, t * 26, 98), (162, t * 26, 64)], 9, S); cyl("TS cap", (212, t * 34, 62), 24, 10, S if car else W, Y, 4)
            soft(arc("TS fender", 212, 62, 69, 84, 4 if car else 22, 176 if car else 158, -38, 38, K if car else W, 7), 7)
            if car: soft(arc("TS fender trim", 212, 62, 66, 74, 2, 178, -41, 41, S, 3), 3)
        turn(a, leg)
def ts4060(car):
    u4060E(); restyle(HEAD + ("Fender", "Fender flap", "Bow", "Stern", "Hull", "Side frame", "Neck base", "Neck", "A frame", "Tie", "Q bezel"), {"Track": N, "Shoe": N, "Road wheel": S, "Wheel cap": G, "Joint": S, "Stage rib": S, "Q": RD, "Spoke": S, "Cradle": S, "Frame shoe": S, "Shaft": S, "Bob": G, "Arm": G, "Arm hub": G})
    for i, o in enumerate(sorted((o for o in col.objects if " Stage" in o.name and "rib" not in o.name), key=lambda o: o.name)): o.data.materials[0] = K if i % 2 else W; soft(o, 8)
    cy, cz = 30, 334
    for j in sides:
        line("TS frame", [(j * 84, -86, 140), (j * 84, cy, cz), (j * 84, 146, 140)], 11, S); line("TS frame", [(j * 84, -40, 206), (j * 84, 100, 206)], 8, S); cyl("TS hub", (j * 104, cy, cz), 34, 12, W, X, 5); cyl("TS hub cap", (j * 112, cy, cz), 13, 6, G, X, 2)
        if car:
            side("TS cover", [(-196, 82), (-192, 122), (-164, 138), (164, 140), (192, 124), (196, 82), (150, 82), (136, 100), (-136, 100), (-150, 82)], 92, K, 8, j * 136); side("TS cover trim", [(-198, 78), (-198, 88), (198, 88), (198, 78)], 96, S, 3, j * 136); plate("TS tail lamp", j * 136, 196, 110, 46, 16, 8, RD, 6)
        else:
            pill("TS cover", (j * 136, 0, 118), (92, 392, 46), W, 40, 17); pill("TS cover base", (j * 136, 0, 95), (95, 395, 12), K, 41, 5)
    pill("TS hull", (0, 0, 108), (196, 340, 74), W if car else K, 40, 20); pill("TS hull belt", (0, 0, 96), (199, 343, 7), S, 41, 2)
    if not car: [plate("TS vent", 0, 171, 118 + 9 * i, 86, 4, 6, N, 2, 1) for i in range(-1, 3)]
    pill("TS neck", (0, -150, 152), (64, 64, 32), S, 30, 5); (faceK if car else faceJ)(212, -168, 160)
def u4030J(): ts4030(0); fit(610)
def u4030K(): ts4030(1); fit(610)
def u4052J(): ts4052(0)
def u4052K(): ts4052(1)
def u4060J(): ts4060(0); fit(600)
def u4060K(): ts4060(1); fit(600)

# 72TS の採用形 (A案): 桜色は淡くし、裾の帯と小物だけに使う
def soften(k, small, rest=W):                       # small に挙げた部品だけ桜色を残し、ほかの桜色は rest へ
    K.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.86, .53, .57, 1)
    for o in col.objects:
        lab = o.name[len(str(n)) + 1:].split(".")[0]
        if lab in small: o.data.materials[0] = K
        elif o.data.materials[0] == K: o.data.materials[0] = k.get(lab, rest)
def u4030L(): ts4030(0); soften({}, ("TS head base", "TS body base", "TS foot belt")); fit(610)
def u4052L(): ts4052(0); pill("TS drum base", (0, 0, 219), (184, 184, 20), K, 91, 7); soften({"Chassis skirt": S}, ("TS head base", "TS drum base"))
def u4060L(): ts4060(0); soften({"TS hull": S}, ("TS head base", "TS cover base", "Stage rib")); fit(600)

# --- DB の身長に合わせる (キーの末尾に H)。全体は s 倍までにとどめ、残りは脚・支柱・首などの z0〜z1 だけを伸ばす。車輪や頭は形を保つ
HS, NECK = 1, ("Head", "Visor", "Eye", "Ear", "Groove")
def tall(mm, s=1, zone=None, down=(), up=(), grow=(), neck=0, hs=1, xy=1):
    bpy.context.view_layer.update(); obs = list(col.objects); T = {}
    for o in obs:
        o.data = o.data.copy() if o.data.users > 1 else o.data; m = M.Translation(-offset) @ o.matrix_basis; o.data.transform(m); o.matrix_basis = M.Translation(offset); T[o] = o.name[len(str(n)) + 1:].split(".")[0]
    pts = lambda o: o.data.vertices if o.type == "MESH" else [p for q in o.data.splines for p in q.points]
    hz = [p.co[2] for o in obs if T[o] in NECK for p in pts(o)]; hb = min(hz)
    top = lambda: max(p.co[2] + (o.data.bevel_depth if o.type == "CURVE" else 0) for o in obs for p in pts(o))
    cx = [p.co for o in obs if T[o] == "Head" for p in pts(o)]; hx, hy = [(min(c[i] for c in cx) + max(c[i] for c in cx)) / 2 for i in (0, 1)]
    if hs != 1:
        for o in obs:
            if T[o] in NECK:
                for p in pts(o): c = p.co; c[0], c[1], c[2] = hx + (c[0] - hx) * hs, hy + (c[1] - hy) * hs, hb + (c[2] - hb) * hs
    add = mm / s - top()                              # 伸ばす合計。neck はそのうち首に回す割合
    if zone:
        z0, z1 = zone
        for o in obs:
            zs = [p.co[2] for p in pts(o)]; mid = (min(zs) + max(zs)) / 2; L_ = T[o]
            for p in pts(o):
                z = p.co[2]; f = 0 if L_ in down else 1 if L_ in up else float(z > mid) if L_ in grow else min(1, max(0, (z - z0) / (z1 - z0)))
                e = 1 if L_ in NECK or (L_ in ("Neck", "Head post", "Head yoke") and z > mid) else 0
                p.co[2] = z + add * ((1 - neck) * f + neck * e)
    for o in obs:
        if o.type == "CURVE": o.data.bevel_depth *= s
        for p in pts(o): c = p.co; c[0] *= s * xy; c[1] *= s * xy; c[2] *= s
        q = o.modifiers.get("Chamfer")
        if q: q.width *= s
    print("tall", n, "add", round(add * s))
def struts():                                         # 後輪の軸から車体を持ち上げる支柱
    for o in [o for o in col.objects if " Hub" in o.name]:
        x, y, z = o.matrix_basis.translation - offset
        if z > 80: bar("Strut", (x * .72, y, z), (x * .72, y, 200), 34, D, 56); bar("Strut cover", (x * .72, y, 150), (x * .72, y, 200), 44, A, 66)
FL = dict(zone=(45, 125)); BUS = dict(s=1.1, zone=(184, 193), down=("Bridge cover",), up=("Finger tip", "Finger", "Dent"))
WAG = dict(s=1.12, zone=(120, 138), down=("Wheel", "Hub", "Fender", "Fork arm"), neck=.25, hs=1.12)
H = {"04B": (700, dict(s=1.1, zone=(110, 190))), "109B": (620, dict(s=1.1, zone=(60, 180)))}
H.update({k: (630, dict(s=1.1, **FL)) for k in "138C 139C 154A 156A 238C".split()})
H.update({k: (580, BUS) for k in "240V 241V 244V 245V 540V 541V 760V".split()})
H.update({k: (600, WAG) for k in "151B 153A 157A 257A".split()})
H["161A"] = (610, dict(s=1.1, zone=(150, 156), down=("Fender",), up=("Window bar", "Window bed", "Value"), neck=.3, hs=1.15))
H["193A"] = (610, dict(s=1.1, zone=(216, 226), neck=.2, hs=1.1)); H["191D"] = (610, dict(s=1.1, zone=(216, 226), up=("Disc", "Tick", "Disc core"), grow=("Disc post",), hs=1.1))
H.update({k: (h, {}) for k, h in {"10A": 730, "74A": 620, "132A": 510, "221B": 620, "283E": 620, "284E": 620, "285E": 620, "374B": 640, "393C": 610, "521A": 600, "573B": 640, "574B": 640}.items()})
def _mk(k):
    def f():
        globals()["u" + k]()
        mm, a = H[k]
        if k in "151B 153A 157A 257A" and a: struts()
        tall(mm, **a) if a else fit(mm)
    globals()["u" + k + "H"] = f
H.update({"161A": (360, {}), "193A": (360, {}), "191D": (440, {}), **{k: (410, {}) for k in "151B 153A 157A 257A".split()}})   # 低い車体は形を変えずに拡大
H.update({**{k: (520, {}) for k in "138C 139C 154A 156A 238C 32A".split()}, **{k: (490, {}) for k in "240V 241V 244V 540V 541V 760V".split()}, "245V": (560, {}), "4052L": (600, {})})
H["109B"] = (620, dict(s=1.27, zone=(60, 180))); H["04B"] = (560, dict(s=1.51, zone=(110, 190), xy=.8))   # 109 は112と同じ62cm、04 は低い姿のゲート32と同じ56cm
H["32A"] = (560, {})
# 脚の高さ（床の下面）をセレクティスト系の 202mm にそろえる。leg() は今の拡大率のまま、床から上をまとめて下げる
LEG = 202
def leg(mm, floor, z0, z1, up=()):                   # mm: 拡大後の全高、floor: そのときの床の下面、z0〜z1: 縮める範囲
    bpy.context.view_layer.update(); k = mm / max((o.matrix_basis @ V(c))[2] for o in col.objects for c in o.bound_box)
    tall(mm - (floor - LEG), s=k, zone=(z0 / k, z1 / k), up=up)
HANG = ("Curl", "Inverted out", "Enable claw", "Finger", "Finger tip", "Dent", "Bed", "Hip")
LG = {**{k: (520, 218, 45, 145, ("Open finger",)) for k in "138C 139C 154A 156A 238C".split()}, **{k: (502, 294, 214, 299, HANG) for k in "240V 241V 244V 540V 541V 760V".split()}, "245V": (560, 289, 209, 292, HANG)}
for _k in H: _mk(_k)
def tuck(names, f):                                   # 前へ垂れた部品を、付け根を残して縮め、前輪から離す
    for o in col.objects:
        if o.name[len(str(n)) + 1:].split(".")[0] in names:
            for v in (o.data.vertices if o.type == "MESH" else [p for q in o.data.splines for p in q.points]): v.co[1] = -78 + (v.co[1] + 78) * f; v.co[2] = 283 + (v.co[2] - 283) * f
    for o in col.objects:                             # 縮めた部品へ突き抜ける泥よけの前だけ引っ込める
        if " Fender" in o.name:
            for v in o.data.vertices: v.co[1] = max(v.co[1], -70)
TK = {"240V": .74, "540V": .74, "760V": .48}
def _ml(k): globals()["u" + k + "H"] = lambda: (globals()["u" + k](), leg(*LG[k]), k in TK and tuck(("Curl", "Inverted out", "Finger", "Finger tip", "Dent"), TK[k]))
for _k in LG: _ml(_k)
u4030LH, u4060LH = u4030L, u4060L          # DBの身長と同じ
def _mu(k): globals()["u" + k + "U"] = lambda: (globals()["u" + k](), fit(H[k][0]))   # 比較用。形を変えずに拡大
for _k in "151B 161A 191D 193A".split(): _mu(_k); globals()["u" + _k + "W"] = globals()["u" + _k]

for i, k in enumerate(sys.argv[sys.argv.index("--") + 1:]):
    n = k; offset = V((i * 1600, 0, 0)); g = col = group("IS" + k); globals()["u" + k]()
    bpy.context.view_layer.update(); zs = [(o.matrix_basis @ V(c))[2] for o in col.objects for c in o.bound_box]; print(k, "parts", len(col.objects), "z", round(min(zs)), round(max(zs)))
    for q in list(sc.collection.children): q.hide_render = q.name.startswith("IS") and q != g
    r.resolution_x, r.resolution_y = 1000, 900; big = k[-1] in "HUW"; cam.data.ortho_scale = 1180 if k[-1] in "UW" else 980 if big else 860
    for view, yaw, pitch in (("stand", 30, 12), ("front", 0, 0), ("back", 205, 14)):
        yaw, pitch = radians(yaw), radians(pitch); look = V((-sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch)))
        q = look.to_track_quat("Z", "Y"); cam.rotation_euler = q.to_euler(); cam.location = offset + V((0, 0, 340 if big else 290)) + look * 2600
        r.filepath = str(HERE / f"{k}-{view}.png"); bpy.ops.render.render(write_still=True)
