import math
"""blender -b --factory-startup -P armed.py -- 241A 153B   武装姿の立体ラフ。部品は rough.py の前半。mm、正面 -Y、高さはDBの武装時"""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
exec((HERE / "rough.py").read_text("utf8").split("\nfor i, k in enumerate(sys.argv")[0])
_solid = solid; RB = material("Rubber", (.009, .014, .022), 0); OX = material("Oxide", (.027, .032, .039), 0); ML = material("Milled", (.335, .305, .265), .58)
def solid(bm, label, p, m, b=0): return _solid(bm, label, p, m, b if label in ("Head", "True head", "Helmet", "Crown", "Chin", "Face plate", "True helm") else min(b, 5))   # 7274 の面取りは 5mm まで。丸いのは頭だけ
def cyl(label, p, rad, length, m=D, axis=Z, b=3):   # 小さな丸は面の数を減らす
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10 if rad < 10 else 16 if rad < 20 else 28 if rad < 60 else 40, radius1=rad, radius2=rad, depth=length); o = solid(bm, label, p, m, 0 if rad < 10 else min(b, length * .32)); o.rotation_euler = V(axis).to_track_quat("Z", "Y").to_euler(); return o
C = material("Core", (.62, .60, .55)); G = material("Steel", (.20, .25, .31), .45)
def side(label, pts, x0, x1, m=A, b=12):             # YZ の多角形を X 方向へ押し出す
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x0, y, z)) for y, z in pts]); e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, vec=(x1 - x0, 0, 0), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, label, (0, 0, 0), m, b)
def ball(p, rad=175):                                # 格納したコア。直径 350
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=rad); o = solid(bm, "Core", p, C); [setattr(f, "use_smooth", True) for f in o.data.polygons]
    ring("Core seam", p, rad + 1, 5, D, Z); cyl("Core eye", (p[0], p[1] + rad - 4, p[2]), 26, 14, T, Y)
CY = None                                            # 武装の動作の位相 0→1。None は静止
pulse = lambda c, w=.09: 0 if CY is None else max(0, 1 - abs(((CY - c + .5) % 1) - .5) / w) ** 2 * (3 - 2 * max(0, 1 - abs(((CY - c + .5) % 1) - .5) / w))
CORE = 0
def bay(y, z):                                       # 背中から入れるコアの部屋。床・側板・屋根
    ball((0, y + CORE, z)); [box("Bay wall", (j * 212, y, z), (48, 380, 400), A, 12) for j in sides]; box("Bay roof", (0, y - 10, z + 205), (470, 400, 44), A, 14); box("Bay floor", (0, y, z - 196), (470, 400, 40), D, 8); box("Bay front", (0, y - 206, z), (440, 36, 380), D, 6)
def ahead(z, y, w=340, h=180, crest=0):
    d = w * .8; box("Head", (0, y, z), (w, d, h), A, h * .2); box("Visor", (0, y - d / 2, z - 4), (w * .84, 30, h * .36), D, 10); cyl("Eye", (0, y - d / 2 - 17, z - 4), 24, 16, T, Y)
    for j in sides: box("Ear", (j * (w / 2 + 10), y, z), (26, d * .55, h * .66), A, 8); [box("Groove", (j * (w / 2 + 24), y + t * 28, z), (6, 14, h * .42), D, 1) for t in sides]
    if crest: box("Crest", (0, y + 20, z + h / 2 + crest / 2 - 6), (w * .5, d * .55, crest + 10), A, 10)
def track(x, y0, y1, rad, w):                        # 左右の履帯。y0〜y1 は前後の輪の中心
    end = lambda y, a0: [(y + rad * cos(radians(a0 + a)), rad + rad * sin(radians(a0 + a))) for a in range(0, 181, 15)]
    side("Track", end(y0, 90) + end(y1, -90), x - w / 2, x + w / 2, D, 6); s = 1 if x > 0 else -1
    L = y1 - y0; n_ = int(L // 62)
    for i in range(n_ + 1): [box("Shoe", (x, y0 + L * i / n_, z), (w + 10, 36, 18), D, 3) for z in (9, 2 * rad - 2)]
    for y, s_ in ((y0, -1), (y1, 1)):
        for a in range(-75, 76, 25): o = box("Shoe", (x, y + s_ * (rad - 8) * cos(radians(a)), rad + (rad - 8) * sin(radians(a))), (w + 10, 18, 36), D, 3); o.rotation_euler = (radians(a) * s_, 0, 0)
    for i in range(4): y = y0 + L * i / 3; cyl("Road wheel", (x + s * w / 2, y, rad), rad * .62, 26, G, X, 6); cyl("Cap", (x + s * (w / 2 + 15), y, rad), rad * .26, 14, B, X)
def gun(x, z, y0, y1, rad, m=G):                     # 前へ向く砲身
    cyl("Barrel", (x, (y0 + y1) / 2, z), rad, y0 - y1, m, Y, 4); cyl("Muzzle", (x, y1 + 34, z), rad * 1.28, 90, A, Y, 8); cyl("Bore", (x, y1 - 12, z), rad * .74, 8, D, Y); ring("Out", (x, y1 - 12, z), rad * .98, 7, T)
    ring("Band", (x, y0 - (y0 - y1) * .42, z), rad * 1.02, 8, B)
def blade(x, z, y0, y1, h, up=1, t=44):              # 峰から刃先へ薄くなる刃。YZ 面に立つ
    bm = bmesh.new(); P_ = [(y0, 0), (y1 + h * 1.1, 0), (y1, h * .5), (y1 + h * .5, h), (y0, h)]
    v = lambda dx, y, q: bm.verts.new((x + dx, y, z + up * q)); L = [v(-t / 2, y, 0) if q == 0 else v(-2 if q == h else -t / 4, y, q) for y, q in P_]; R_ = [v(t / 2, y, 0) if q == 0 else v(2 if q == h else t / 4, y, q) for y, q in P_]
    bm.faces.new(L); bm.faces.new(R_[::-1]); [bm.faces.new((L[i], L[(i + 1) % 5], R_[(i + 1) % 5], R_[i])) for i in range(5)]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); solid(bm, "Blade", (0, 0, 0), G)
    box("Spine", (x, (y0 + y1 + h) / 2, z - up * 8), (t + 16, abs(y0 - y1 - h), 26), A, 6); line("Heat", [(x - t / 2 - 3, y0 - 30, z + up * h * .3), (x - t / 2 + 2, y1 + h * 1.2, z + up * h * .3)], 6, B); line("Heat", [(x + t / 2 + 3, y0 - 30, z + up * h * .3), (x + t / 2 - 2, y1 + h * 1.2, z + up * h * .3)], 6, B)
XS = (150, 285, 420, 555)
def claw(j, up, y, z):
    k = 1 if up > 0 else 1.3                              # 許可の爪は、撃つときに開く盾を兼ねる
    cyl("Enable axle", (j * 650, y, z), 60, 90, P, X, 8); bar("Enable arm", (j * 672, y, z), (j * 672, y - 190, z + up * 120), 60, D, 60)
    side("Enable shield", [(y - 90, z + up * k * 70), (y - 330, z + up * k * 40), (y - 400, z + up * k * 190), (y - 250, z + up * k * 330), (y - 120, z + up * k * 250)], j * 672 - 26, j * 672 + 26, A, 10); line("Enable mark", [(j * 702, y - 320, z + up * 90), (j * 702, y - 200, z + up * 270)], 9, P)
def bus8(kind):                                      # 左右の台車と二枚の床はそのまま。四路ずつの装備を載せる
    if kind == "gun": [track(j * 440, -430, 430, 160, 230) for j in sides]; top = 350
    else:
        for j in sides:
            for y in (-450, -150, 150, 450): cyl("Wheel", (j * 440, y, 142), 142, 190, D, X, 18); cyl("Hub", (j * 540, y, 142), 66, 22, A, X, 5); cyl("Cap", (j * 552, y, 142), 24, 14, B, X)
        top = 330
    for j in sides:
        box("Fender", (j * 440, 0, top), (270, 1180 if kind == "gun" else 1240, 40), A, 12); box("Pylon", (j * 395, 40, top + 70), (290, 560, 130), D, 14); box("Deck", (j * 442, -40, top + 160), (380, 820, 80), A, 16); box("Deck", (j * 170, -180, top + 160), (200, 540, 80), A, 16)
        for x in XS:
            if kind == "gun": box("Breech", (j * x, -70, top + 252), (118, 320, 122), A, 14); gun(j * x, top + 252, -200, -820, 40)
            else: box("Breech", (j * x, -50, top + 246), (116, 280, 110), A, 14); box("Root", (j * x, -230, top + 240), (80, 120, 96), D, 8); box("Guard", (j * x, -290, top + 248), (112, 44, 150), A, 12); blade(j * x, top + 215, -260, -930, 130)
            line("Input", [(j * x, 70, top + 318 if kind == "gun" else top + 306), (j * x, -180, top + 318 if kind == "gun" else top + 306)], 9, B)
        claw(j, 1 if j < 0 else -1, 40, top + 190)
    box("Hull", (0, -180, 300), (430, 530, 170), D, 16); box("Core sill", (0, 290, 236), (380, 420, 56), D, 10); box("Glacis", (0, -430, 330), (400, 60, 190), A, 14); bay(300, 480)
    cyl("Neck", (0, 40, 735), 84, 120); ahead(870 if kind == "gun" else 880, 20, 340, 190, 57 if kind == "gun" else 55)
def u241P(): bus8("gun")
def u241Q(): bus8("blade")
def outed(): return 1
def raised(): return 1                                # 輪の後ろの扉。静止画では上へ逃がす。骨組みでは OPEN に従う
def chute(): pass
def u153(kind):                                      # 後ろ二輪・前二輪の低い車体。四本ずつが左右の一つへ絞られる
    for j in sides:
        cyl("Wheel", (j * 520, 330, 260), 260, 180, D, X, 26); cyl("Hub", (j * 616, 330, 260), 118, 24, A, X, 6); cyl("Cap", (j * 630, 330, 260), 44, 16, B, X); box("Fender", (j * 520, 330, 545), (220, 480, 44), A, 14)
        cyl("Steer", (j * 300, -390, 330), 58, 150, P); cyl("Wheel", (j * 300, -390, 150), 150, 120, D, X, 16); [box("Fork arm", (j * 300 + t * 82, -390, 210), (34, 120, 190), A, 10) for t in sides]
    side("Floor", [(520, 400), (-500, 400), (-560, 450), (-520, 500), (520, 520)], -430, 430, A, 16); box("Belly", (0, 0, 375), (700, 900, 60), D, 10); bay(290, 720)
    for j in sides:
        for i in range(4):
            a, b = (j * (290 + 92 * i), 430, 600 + 26 * i), (j * (265 + 24 * i), -130, 600 + 12 * i); bar("Feed", a, b, 62, A, 74); line("Input", [V(a) + V((0, 0, 42)), V(b) + V((0, 0, 42))], 8, B)
        if kind == "gun": box("Merge", (j * 300, -190, 610), (230, 210, 210), A, 22); gun(j * 300, 610, -290, -960, 72); box("Output lock", (j * 300, -330, 730), (90, 150, 40), P, 8)
        else:                                        # 後ろの桁から頭越しに振り下ろす腕刃
            box("Merge", (j * 300, -170, 600), (220, 180, 180), A, 20); cyl("Shoulder", (j * 430, 190, 900), 92, 150, D, X, 8); bar("Arm post", (j * 430, 190, 560), (j * 430, 190, 900), 100, D, 120)
            chop(j, j * 430, lambda: (bar("Upper arm", (j * 430, 190, 900), (j * 430, -270, 1165), 110, A, 130), cyl("Elbow", (j * 430, -270, 1165), 94, 170, D, X, 8)), lambda: (bar("Fore arm", (j * 430, -270, 1165), (j * 430, -500, 960), 90, D, 100), moved(lambda: blade(j * 430, 0, 0, -620, 170, 1), M.Translation(V((0, -480, 990))) @ M.Rotation(radians(62), 4, "X"))))
    box("Shared select", (0, -60, 790 if kind == "gun" else 760), (1010, 90, 76), P, 12); [(box("Select post", (j * 470, -60, 635), (70, 80, 270), D, 8), box("Post seat", (j * 455, -60, 470), (130, 170, 70), D, 10)) for j in sides]
    if kind == "gun": box("Mount", (0, 210, 990), (380, 360, 100), D, 14); ahead(1120, 170, 350, 190, 50)
    else: ahead(1035, 150, 330, 180, 0)
def u153P(): u153("gun")
def u153Q():
    u153("arm"); [(cyl("Enable latch", (j * 535, 190, 900), 62, 60, P, X, 8), bar("Enable latch", (j * 535, 190, 900), (j * 535, -40, 1030), 44, P, 60)) for j in sides]
def u138(kind):                                      # 三脚と八枚の輪。前の一枚だけが選ばれる
    def leg(q=0):
        cyl("Hip", (300, 0, 490), 86, 170, D, Y, 8); bar("Thigh", (290, 0, 490), (590, 0, 600 - q), 130, A, 170); cyl("Knee", (600, 0, 600 - q), 92, 200, P, Y, 8); bar("Shin", (610, 0, 570 - q), (690, 0, 130), 150, A, 190); bar("Rod", (440, 0, 500), (640, 0, 260), 40, G)
        box("Foot", (710, 0, 48), (300, 260, 96), D, 18); box("Toe", (720, 0, 110), (190, 200, 50), A, 12)
    for d in (-150, -30, 90): turn(d, lambda: leg(100))
    cyl("Lower ring", (0, 0, 530), 350, 110, D, Z, 12); ball((0, CORE, 780)); chute(); cyl("Bay floor", (0, 0, 590), 330, 10, D); cyl("Roof", (0, 0, 1000), 430, 70, A, Z, 22)
    for d in (22.5, 56, 124, 157.5, 202.5, 247.5, 292.5, 337.5): turn(d, lambda: box("Rib", (392, 0, 780), (60, 44, 380), D, 6))
    for d in range(0, 360, 45):
        sel, back = d == 270, d == 90
        def panel():
            z = 780 + 412 * raised() if back else 780                # 後ろの一枚はコアの出入り口。上へ逃がした姿で描く
            if kind == "blade":
                box("Shield", (470, 0, z), (90, 330, 370), A, 18); box("Slot", (518, 0, z - 40), (10, 190, 210), D, 3); line("Heat", [(526, 0, z + 60), (526, 0, z - 150)], 9, B)
                dz = -215 if sel else 0
                prism_r(480, z - (105 if back else 185) + dz, 250, 300 if sel else 90, G); sel and [box("Slide", (470, t * 100, 490), (40, 34, 300), D, 5) for t in sides]
                if sel: box("Selected", (524, 0, z + 120), (16, 200, 60), T, 5)
            else:
                box("Pod", (480, 0, z), (150, 290, 300), A, 20); L_ = 60 if back else 520 if sel else 130
                shot = lambda: (cyl("Barrel", (550 + L_ / 2, 0, z), 78 if sel else 66, L_, G, X, 5), cyl("Muzzle", (550 + L_, 0, z), 96 if sel else 80, 70, A, X, 8), cyl("Bore", (588 + L_, 0, z), 58, 8, D, X), ring("Out", (590 + L_, 0, z), 74, 8, T if sel else B, X)); fire(0, 1, shot, (-46, 0, 0)) if sel else shot()
                if sel: box("Selected", (480, 0, z + 162), (120, 200, 34), T, 6)
        if back: turn(d, lambda: [box("Hatch rail", (429, t * 120, 1120), (36, 30, 330), D, 5) for t in sides])
        turn(d, lambda: moved(panel, M.Translation(V((36 * outed() * back, 0, 0)))))
    for x in (-110, 0, 110): line("Address", [(x, 60, 1044), (x, -290, 1044), (x, -400, 1005)], 12, B)
    cyl("Neck", (0, 0, 1060), 86, 90); ahead(1200, -20, 370, 200, 50)
def prism_r(x, z, w, h, m):                          # 下向きの刃。先が尖る
    bm = bmesh.new(); q = [(-w / 2, 0), (w / 2, 0), (w / 2, -h * .55), (0, -h), (-w / 2, -h * .55)]; f = [[bm.verts.new((x + s * (26 if z_ == 0 else 5), y, z + z_)) for y, z_ in q] for s in sides]
    bm.faces.new(f[0]); bm.faces.new(f[1][::-1]); [bm.faces.new((f[0][i], f[0][(i + 1) % 5], f[1][(i + 1) % 5], f[1][i])) for i in range(5)]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); solid(bm, "Edge blade", (0, 0, 0), m)
def u138P(): u138("blade")
def u138Q(): u138("gun")

def hook(x, z, y=0, rad=44, L=240, m=G):             # 引けても押し返せない口。下へ巻いた鉤（+X 向き）
    cyl("Barrel", (x + L / 2, y, z), rad, L, m, X, 5); cyl("Collar", (x + L * .8, y, z), rad * 1.35, 60, A, X, 8); ring("Out", (x + L * .8 + 32, y, z), rad * 1.1, 7, T, X)
    arc("Hook", x + L, z - 95, 70, 118, 95, -95, y - 26, y + 26, G, 6); arc("Hook edge", x + L, z - 95, 62, 72, 60, -100, y - 9, y + 9, B, 2)
def chop(j, x, upper, fore): upper(); fore()          # 静止。肩と肘の振りは fleet.py が差し替える
FLEET = False                                        # 骨組みを作るとき真。開いた扉の絵を省く
def tick(fn, n_=1, h=26): fn()                              # 送りの棒。撃つ前に上がり、落ちて合図になる
def dial(p, fn): fn()
def spin3(p, fn): fn()
def slash(i, p, fn): fn()                             # 刃を持ち上げて振り下ろす
def flop(i, fn): fn()                                 # 記憶の窓。クロックで上下へ入れ替わる
def gape(i, p, fn): fn()                              # 上顎を大きく開けて撃つ
def remain(i, L, fn): fn()                            # 残り時間の摺動棒
def flip(i, p, ax, fn): fn()                          # 長い軸のまわりに半回転
def grip(i, q, p, fn): fn()                           # 爪を一本ずつ開き、三本そろって閉じる
def pile(i, L, fn): fn()                              # 引いて打ち出す杭
def swing(j, p, fn): fn()                             # 肘の縦軸で、両の拳を左右へ開く
def bolt(fn): fn()
LIFT = lambda i: 0                                    # 昇降台の下がり具合 0〜1
EXT = lambda q: q == 0                                # 選ばれた番号の刃だけ、上下の段でそろって伸びる
def knob(fn): fn()
def pend(x, p, fn): fn()
def ballm(name, p, r): bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r); o = solid(bm, name, p, GO); [setattr(f, "use_smooth", True) for f in o.data.polygons]
def fire(i, n_, fn, d=(0, 46, 0)): fn()               # 静止。動きは fleet.py が差し替える
def bus(inv=False, whole=False, ups=(1, -1), hooks=False):   # 241 の骨格。仲間は口・床のつながり・爪だけを変える
    [track(j * 440, -430, 430, 160, 230) for j in sides]; top = 350; z = top + 252
    for j in sides:
        box("Fender", (j * 440, 0, top), (270, 1180, 40), A, 12); box("Pylon", (j * 395, 40, top + 70), (290, 560, 130), D, 14); box("Deck", (j * 442, -40, top + 160), (380, 820, 80), A, 16)
        if not whole: box("Deck", (j * 170, -180, top + 160), (200, 540, 80), A, 16)
        for i, x in enumerate(XS):
            go = lambda fn, i=i: fire(4 + i if j > 0 else 3 - i, 8, fn)   # 八門は左端から一門ずつ撃つ
            box("Breech", (j * x, -70, z), (118, 320, 122), A, 14); line("Input", [(j * x, 70, z + 66), (j * x, -180, z + 66)], 9, B)
            if hooks: go(lambda: turn(-90, lambda: hook(220, z, j * x)))
            else: go(lambda: gun(j * x, z, -200, -820, 40))
            if inv:                                  # 反転：砲口に輪を足し、上から巻く覆いをかぶせる
                a = [radians(t) for t in range(90, 156, 11)]; pt = lambda q: [(-690 + q * 1.9 * cos(t), z - 25 + q * sin(t)) for t in a]
                go(lambda: (side("Curl", [(-430, z + 95)] + pt(120) + pt(88)[::-1] + [(-430, z + 63)], j * x - 56, j * x + 56, A, 8), ring("Inverted out", (j * x, -880, z), 60, 9, T)))
        claw(j, ups[j > 0], 40, top + 190)
    if whole: box("Deck", (0, -180, top + 160), (560, 540, 80), A, 16); box("Fore deck", (0, -535, top + 160), (1240, 190, 80), A, 16); box("Joint beam", (0, -620, top + 160), (1240, 50, 110), A, 14)
    box("Hull", (0, -180, 300), (430, 530, 170), D, 16); box("Core sill", (0, 290, 236), (380, 420, 56), D, 10); box("Glacis", (0, -430, 330), (400, 60, 190), A, 14); bay(300, 480)
    cyl("Neck", (0, 40, 735), 84, 120); ahead(870, 20, 340, 190, 66)
def u241P(): bus()
def u240P(): bus(inv=True, ups=(1, 1))
def u244P(): bus(ups=(1, 1))
def u540P(): bus(inv=True, whole=True, ups=(1, 1))
def u541P(): bus(whole=True, ups=(1, 1))
def u760P(): bus(ups=(1, 1), hooks=True)
def u245P():                                         # 二段。上の八門は前、下の八門は後ろ。向きの切替で片方だけが撃つ
    [track(j * 440, -430, 430, 160, 230) for j in sides]; top = 350
    for j in sides:
        box("Fender", (j * 440, 0, top), (270, 1180, 40), A, 12); box("Pylon", (j * 395, 0, top + 60), (290, 560, 100), D, 14); box("Deck", (j * 440, 0, top + 130), (380, 800, 60), A, 14)
        for i in range(4):
            x = j * (296 + 96 * i); box("Breech", (x, 60, top + 214), (86, 300, 100), A, 12); fire((3 - i if j < 0 else 4 + i) + 8, 16, lambda: turn(180, lambda: gun(-x, top + 214, -200, -640, 30)), (0, -40, 0))
        box("Upper pylon", (j * 442, -60, top + 295), (200, 420, 60), D, 10); box("Deck", (j * 452, -80, top + 345), (360, 760, 50), A, 14); box("Deck", (j * 190, -200, top + 345), (170, 520, 50), A, 14)
        for i, x in enumerate(XS): box("Breech", (j * x, -120, top + 420), (112, 300, 104), A, 14); fire(4 + i if j > 0 else 3 - i, 16, lambda: gun(j * x, top + 420, -250, -820, 38)); line("Input", [(j * x, 10, top + 476), (j * x, -230, top + 476)], 8, B)
        claw(j, 1, 60, top + 250)
    box("Enable link", (0, -470, top + 250), (1380, 44, 44), P, 10); [box("Enable link", (j * 672, -205, top + 250), (40, 560, 40), P, 10) for j in sides]
    bar("Direction", (0, -330, 700), (0, -330, 840), 60, P, 60); box("Direction arrow", (0, -350, 850), (420, 50, 44), P, 10)
    box("Hull", (0, -180, 300), (430, 530, 170), D, 16); box("Core sill", (0, 290, 236), (380, 420, 56), D, 10); box("Glacis", (0, -430, 330), (400, 60, 190), A, 14); bay(300, 480)
    cyl("Neck", (0, 40, 785), 84, 200); ahead(960, 20, 340, 190, 58)
def sel(outs, beam="one", front=2, ringed=(0, 0), split=False):   # 153 の骨格。outs は片腕の刃の枚数
    for j in sides: cyl("Wheel", (j * 520, 330, 260), 260, 180, D, X, 26); cyl("Hub", (j * 616, 330, 260), 118, 24, A, X, 6); cyl("Cap", (j * 630, 330, 260), 44, 16, B, X); box("Fender", (j * 520, 330, 545), (220, 480, 44), A, 14)
    for x in ((-300, 300) if front == 2 else (0,)):
        w = 120 if front == 2 else 170; cyl("Steer", (x, -390, 330), 58, 150, P); cyl("Wheel", (x, -390, 150), 150, w, D, X, 16); [box("Fork arm", (x + t * (w / 2 + 22), -390, 210), (34, 120, 190), A, 10) for t in sides]
    if split:
        for j in sides: side("Floor", [(60, 400), (-500, 400), (-560, 450), (-520, 500), (60, 510)], *sorted((j * 150, j * 430)), A, 16); box("Belly", (j * 290, -200, 375), (250, 560, 60), D, 10)
        side("Floor", [(520, 400), (50, 400), (50, 510), (520, 520)], -430, 430, A, 16); box("Belly", (0, 280, 375), (700, 440, 60), D, 10)
    elif front == 1: prism_top([(-430, 520), (430, 520), (430, -60), (130, -560), (-130, -560), (-430, -60)], 400, 510); box("Belly", (0, 100, 375), (600, 760, 60), D, 10); box("Belly", (0, -390, 375), (220, 260, 60), D, 10)
    else: side("Floor", [(520, 400), (-500, 400), (-560, 450), (-520, 500), (520, 520)], -430, 430, A, 16); box("Belly", (0, 0, 375), (700, 900, 60), D, 10)
    bay(290, 720)
    for j in sides:
        for i in range(4):
            to = j * (30 + 30 * i) if front == 1 else j * ((225 if i < 2 else 330) + 26 * (i % 2)) if outs == 2 else j * (265 + 24 * i)
            pts = [V((j * (290 + 92 * i), 430, 600 + 26 * i)), V((j * (275 + 46 * i), 60, 600 + 18 * i)), V((to, -150, 590 + 12 * i))]
            for a, b in zip(pts, pts[1:]): bar("Feed", a, b, 52, A, 66); line("Input", [a + V((0, 0, 38)), b + V((0, 0, 38))], 8, B)
        if front == 2: [box("Merge", (j * x, -200, 595), (100 if outs == 2 else 220, 170, 170), A, 18) for x in ((235, 350) if outs == 2 else (300,))]
        wide = 40 if split else 0; q = j * (430 + wide)
        cyl("Shoulder", (q, 190, 900), 92, 150, D, X, 8); bar("Arm post", (j * 430, 190, 560), (q, 190, 900), 100, D, 120)
        def fore():
            bar("Fore arm", (q, -270, 1165), (q, -500, 960), 90, D, 100)
            if outs == 2: box("Twin yoke", (q, -490, 965), (210, 90, 80), A, 12)
            for t in ((-72, 72) if outs == 2 else (0,)): moved(lambda: blade(q + t, 0, 0, -620, 170 if outs == 1 else 140, 1), M.Translation(V((0, -480, 990))) @ M.Rotation(radians(62), 4, "X"))
            if ringed[j > 0]: ring("Inverted out", (q, -495, 975), 88, 13, T, (0, .47, .88))
        chop(j, q, lambda: (bar("Upper arm", (q, 190, 900), (q, -270, 1165), 110, A, 130), cyl("Elbow", (q, -270, 1165), 94, 170, D, X, 8)), fore)
    if front == 1: box("Merge", (0, -210, 600), (330, 190, 190), A, 22); [bar("Out link", (j * 150, -230, 600), (j * 400, -60, 640), 40, T, 40) for j in sides]
    if beam == "one": box("Shared select", (0, -60, 760), (1010, 90, 76), P, 12)
    else: [box("Select half", (j * 385, -60, 760), (260, 90, 76), P, 12) for j in sides]
    [(box("Select post", (j * 470, -60, 635), (70, 80, 270), D, 8), box("Post seat", (j * 455, -60, 470), (130, 170, 70), D, 10)) for j in sides]; ahead(1035, 150, 330, 180, 0)
def prism_top(pts, z0, z1, m=A, b=16):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts]); e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]; bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, "Floor", (0, 0, 0), m, b)
def u151P(): sel(1, front=1, ringed=(1, 0))
def u157P(): sel(2)
def u257P(): sel(2, split=True)
def legs(ds):
    def leg(): cyl("Hip", (300, 0, 490), 86, 170, D, Y, 8); bar("Thigh", (290, 0, 490), (590, 0, 500), 130, A, 170); cyl("Knee", (600, 0, 500), 92, 200, P, Y, 8); bar("Shin", (610, 0, 470), (690, 0, 130), 150, A, 190); bar("Rod", (440, 0, 470), (640, 0, 260), 40, G); box("Foot", (710, 0, 48), (300, 260, 96), D, 18); box("Toe", (720, 0, 110), (190, 200, 50), A, 12)
    [turn(d, leg) for d in ds]
def pod(R_, w, z, rad, L, seld, dep=150, hk=False, no=(0, 1)):  # 砲の箱。+X 向き
    box("Pod", (R_, 0, z), (dep, w, 300), A, 18); x = R_ + dep / 2 - 5
    shot = (lambda: hook(x, z + (-20 if seld else 45), 0, rad * .8, 300 if seld else 90)) if hk else (lambda: (cyl("Barrel", (x + L / 2, 0, z), rad, L, G, X, 5), cyl("Muzzle", (x + L, 0, z), rad * 1.22, 70, A, X, 8), cyl("Bore", (x + L + 38, 0, z), rad * .74, 8, D, X), ring("Out", (x + L + 40, 0, z), rad * .95, 8, T if seld else B, X)))
    fire(*no, shot, (-46, 0, 0)) if seld else shot()
    if seld: box("Selected", (R_, 0, z + 162), (dep * .8, w * .66, 34), T, 6)
def deck_ring():
    cyl("Lower ring", (0, 0, 530), 350, 110, D, Z, 12); ball((0, CORE, 780)); chute(); cyl("Bay floor", (0, 0, 590), 330, 10, D); cyl("Roof", (0, 0, 1000), 430, 70, A, Z, 22); [turn(d, lambda: box("Rib", (392, 0, 780), (60, 44, 380), D, 6)) for d in (22.5, 56, 124, 157.5, 202.5, 247.5, 292.5, 337.5)]
    [turn(90, lambda t=t: box("Hatch rail", (429, t * 120, 1120), (36, 30, 330), D, 5)) for t in sides]
def crown(k_):
    for i in range(k_): x = (i - (k_ - 1) / 2) * 90; line("Address", [(x, 60, 1044), (x, -290, 1044), (x, -400, 1005)], 11, B)
    cyl("Neck", (0, 0, 1060), 86, 90); ahead(1200, -20, 370, 200, 50)
def risen(): return 1                                 # 238 の選んだ一門。骨組みでは起きてから撃つ
def u238P():                                         # 138 と対。選んだ一門は輪の縁より上へ起きる
    legs((-150, -30, 90)); deck_ring()
    for d in range(0, 360, 45):
        s_, b_ = d == 270, d == 90
        if s_: turn(d, lambda: [box("Lift rail", (450, t * 90, 800), (34, 34, 420), D, 5) for t in sides])
        turn(d, lambda: pod(530 if s_ else 480 + 36 * outed() * b_, 290, 780 + 185 * risen() if s_ else 780 + 412 * raised() if b_ else 780, 78 if s_ else 66, 520 if s_ else 60 if b_ else 130, s_))
    crown(3)
def u154P():                                         # 十六門。四門ずつの四区画
    legs((-135, -45, 45, 135)); deck_ring()
    for i in range(16):
        d = 11.25 + 22.5 * i; s_, b_ = i == 11, i in (2, 3, 4, 5); turn(d, lambda: pod(490 + 24 * outed() * b_, 168, 780 + 375 * raised() if b_ else 780, 52 if s_ else 42, 520 if s_ else 50 if b_ else 110, s_, 120))
    [turn(d, lambda: box("Quarter post", (520, 0, 790), (150, 26, 370), P, 6)) for d in (45, 135, 225, 315)]; crown(4)
def twin(hk):                                        # 四門の輪を左右に二つ。中央の部屋へ背中からコアを入れる
    legs((-150, -30, 30, 150)); box("Lower deck", (0, 0, 520), (1000, 480, 110), D, 20); bay(40, 780); box("Yoke roof", (0, 0, 1000), (900, 360, 40), A, 14)
    for j in sides:
        old = set(col.objects); cyl("Drum", (0, 0, 780), 150, 400, D, Z, 10); cyl("Drum roof", (0, 0, 1000), 230, 60, A, Z, 18)
        for i, d in enumerate((-90, -30, 30, 90)): turn(d if j > 0 else 180 - d, lambda: pod(235, 178, 780, 60 if i == 0 else 50, 480 if i == 0 else 110, i == 0, 130, hk, (int(j > 0), 2)))
        for o in set(col.objects) - old: o.matrix_basis = M.Translation((j * 430, 0, 0)) @ o.matrix_basis
        if hk: box("Data gate", (j * 275, -205, 1050 if j > 0 else 930), (60, 60, 120), P, 10)
        else: [line("Address", [(j * 430 + t * 45, 150, 1036), (j * 430 + t * 45, -170, 1036)], 11, B) for t in sides]
    if hk: [line("Address", [(-560, y, 1036), (560, y, 1036)], 11, B) for y in (-115, -155)]
    cyl("Neck", (0, 0, 1060), 86, 90); ahead(1200, -20, 370, 200, 50)
def u139P(): twin(False)
def u156P(): twin(True)

# --- 第2組：カウンタとレジスタ
def moved(fn, m):                                    # fn で作った部品だけに変換 m をかける（原点まわり）
    old = set(col.objects); fn()
    for o in set(col.objects) - old: o.matrix_basis = M.Translation(offset) @ m @ M.Translation(-offset) @ o.matrix_basis
def axles(ys, w, z=200, x=250):                       # 車輪を車体へつなぐ車軸と吊り腕
    for y in ys: cyl("Axle", (0, y, z), 34, w, D, X, 4); [(bar("Hanger", (j * x, y, z), (j * x, y, 390), 80, D, 130), box("Axle box", (j * x, y, z), (100, 130, 110), A, 14)) for j in sides]
def u161(kind):                                      # 四輪の低床。四つを一本の軸で同時に送る
    side("Floor", [(520, 400), (-500, 400), (-560, 450), (-520, 500), (520, 520)], -410, 410, A, 16); box("Belly", (0, 0, 375), (700, 900, 60), D, 10)
    for j in sides:
        for y in (-340, 340): cyl("Wheel", (j * 520, y, 200), 200, 170, D, X, 24); cyl("Hub", (j * 612, y, 200), 96, 22, A, X, 6); cyl("Cap", (j * 624, y, 200), 36, 14, B, X); box("Fender", (j * 520, y, 440), (200, 440, 40), A, 14)
    bay(290, 720); box("Chest plate", (0, 54, 830), (330, 30, 170), A, 12); axles((-340, 340), 920); cyl("Neck", (0, 150, 945), 90, 40); XF = (-330, -110, 110, 330) if kind == "gun" else (-315, -105, 105, 315)
    if kind == "gun":
        for i, x in enumerate(XF): box("Breech", (x, -120, 640), (180, 300, 200), A, 20); fire(i, 4, lambda: gun(x, 640, -260, -860, 62)); box("Window", (x, -274, 716), (110, 14, 34), T, 4); box("Load port", (x, -40, 760), (90, 90, 60), B, 8)
        tick(lambda: box("Clock beam", (0, -170, 780), (1010, 80, 80), P, 12), 4); [(box("Clock post", (j * 470, -170, 620), (60, 90, 300), D, 8), box("Post seat", (j * 440, -170, 475), (130, 170, 60), D, 10)) for j in sides]
    else:
        box("Bench", (0, -120, 580), (800, 280, 140), A, 20)
        for j in sides: box("Gate post", (j * 490, -700, 690), (90, 120, 420), D, 12); box("Gate foot", (j * 445, -610, 455), (110, 300, 80), D, 10); box("Gate foot", (j * 450, -700, 500), (150, 120, 80), D, 10)
        box("Clock beam", (0, -700, 890), (1080, 130, 100), P, 14)
        for x in XF:
            box("Slide", (x, -700, 800), (140, 150, 90), A, 12); box("Load port", (x, -700, 960), (100, 90, 50), B, 8)
            moved(lambda: blade(0, 0, 0, -500, 210, 1), M.Translation((x, -660, 780)) @ M.Rotation(radians(90), 4, "X"))
    ahead(1040, 150, 340, 180, 86)
def u161P(): u161("gun")
def u161Q(): u161("blade")
def boat():                                          # 前後の反った舟形。左右の縁は端まで通る
    for j in sides:
        side("Rail", [(-650, 690), (-590, 470), (-450, 380), (450, 380), (590, 470), (650, 690), (560, 700), (500, 560), (400, 500), (-400, 500), (-500, 560), (-560, 700)], *sorted((j * 330, j * 460)), A, 16)
        for y in (-330, 330): cyl("Wheel", (j * 560, y, 200), 200, 160, D, X, 24); cyl("Hub", (j * 646, y, 200), 96, 22, A, X, 6); cyl("Cap", (j * 658, y, 200), 36, 14, B, X)
    box("Floor", (0, 0, 450), (680, 900, 110), D, 16); box("Hood", (0, -290, 545), (560, 290, 90), A, 24); box("Chest plate", (0, -36, 740), (330, 30, 260), A, 12); bay(200, 720); axles((-330, 330), 1000); cyl("Neck", (0, 60, 945), 90, 40); ahead(1040, 60, 340, 180, 86)
def u193(kind):
    boat()
    for j in sides:
        if kind == "ram":                            # 前は足す側、後ろは引く側。四本のくさび
            for a, m in ((0, T), (180, B)): turn(a, lambda: (box("Ram root", (j * 395, -690, 640), (190, 200, 270), A, 24), blade(j * 395, 530, -780, -1160, 250, 1, 84), box("Pawl", (j * 395, -650, 800), (110, 230, 50), m, 10), cyl("Pawl axle", (j * 395, -560, 780), 44, 150, P, X, 6)))
        else:                                        # 左の砲は前、右の砲は後ろ。送りの入口が二つに分かれる
            turn(0 if j < 0 else 180, lambda: (box("Breech", (-430, 130, 830), (230, 420, 230), A, 24), fire(int(j > 0), 2, lambda: gun(-430, 830, -80, -980, 80)), box("Pawl", (-430, 130, 965), (120, 260, 50), T if j < 0 else B, 10), cyl("Pawl axle", (-430, 280, 960), 50, 190, P, X, 6)))
            box("Gun seat", (j * 400, 0, 610), (160, 420, 230), D, 14)
def u193P(): u193("ram")
def u193Q(): u193("gun")
def u393(kind):                                      # 93 と同じ三脚。四段ずつの列を左右に
    legs((-150, -30, 90)); cyl("Lower ring", (0, 0, 530), 350, 110, D, Z, 12); bay(20, 790)
    box("Chest", (0, -205, 800), (420, 60, 330), A, 18); [box("Stage", (j * 100, -240, 690 + 62 * i), (130, 14, 36), T if i == 0 else A, 5) for j in sides for i in range(4)]
    cyl("Neck", (0, 20, 1070), 110, 120); ahead(1220, 10, 380, 180, 0); side("Helmet", [(210, 1290), (-190, 1290), (-250, 1340), (-130, 1460), (150, 1460), (240, 1380)], -240, 240, A, 22)
    for j in sides:
        if kind == "gun":
            box("Trunnion", (j * 300, 40, 900), (170, 220, 170), D, 16); box("Gun case", (j * 440, 160, 930), (270, 420, 270), A, 30)
            for q in range(4): r_ = 116 - 15 * q; cyl("Barrel", (j * 440, -150 - 210 * q, 930), r_, 220, G, Y, 6); ring("Stage ring", (j * 440, -70 - 210 * q, 930), r_ + 8, 13, B, Y)
            cyl("Muzzle", (j * 440, -900, 930), 84, 80, A, Y, 8); cyl("Bore", (j * 440, -942, 930), 54, 8, D, Y); ring("Out", (j * 440, -944, 930), 70, 8, T, Y)
        else:
            cyl("Wing root", (j * 300, 150, 900), 120, 130, D, X, 12)
            for q, (a, L) in enumerate(((49, 620), (29, 640), (6, 600), (-17, 520))):
                moved(lambda: blade(0, 0, -60, -L, 130, 1), M.Translation((j * 340, 150 + 34 * q, 900 - 25 * q)) @ M.Rotation(radians(-a * j), 4, "Y") @ M.Rotation(radians(90 * j), 4, "Z")); c_, s_ = cos(radians(a)), sin(radians(a)); bar("Wing arm", (j * 320, 150 + 34 * q, 900 - 25 * q), (j * (340 + 130 * c_), 150 + 34 * q, 900 - 25 * q + 130 * s_), 60, A, 40)
            box("Fore arm", (j * 310, -170, 760), (190, 260, 170), A, 20); gun(j * 330, 760, -290, -560, 54)
    if kind == "gun": box("Bridge plug", (-440, -780, 1010), (70, 70, 60), B, 10); box("Bridge plug", (440, -110, 1060), (70, 70, 60), B, 10); line("Ripple bridge", [(-440, -780, 1000), (-440, -780, 1080), (-440, -110, 1080), (440, -110, 1080), (440, -110, 1040)], 16, B)
    else: line("Ripple bridge", [(-300, 230, 1030), (-200, 235, 1055), (200, 235, 1055), (300, 230, 1030)], 16, B)
def u393P(): u393("gun")
def u393Q(): u393("blade")
def wlegs():                                         # 273 と同じ、先が双輪の四脚
    for x in sides:
        for y in sides: bar("Thigh", (x * 210, y * 150, 580), (x * 430, y * 340, 610), 120, D, 140); cyl("Knee", (x * 440, y * 350, 600), 88, 190, D, X, 8); cyl("Knee cap", (x * 545, y * 350, 600), 52, 20, A, X, 5); box("Shin", (x * 450, y * 370, 430), (150, 160, 260), A, 20); box("Bogie", (x * 450, y * 370, 295), (290, 240, 28), A, 10); [(cyl("Wheel", (x * 450 + t * 78, y * 370, 140), 140, 96, D, X, 18), cyl("Cap", (x * 450 + t * 130, y * 370, 140), 44, 14, B, X)) for t in sides]
def u574(kind):                                      # 入口と出口がまっすぐ並ぶ八つ。一枚の刃で同時に取り込む
    wlegs(); box("Pelvis", (0, 40, 545), (520, 420, 70), D, 14); bay(60, 775); [box("Side armor", (j * 285, 60, 780), (100, 400, 330), A, 24) for j in sides]
    if kind == "gun":
        cyl("Neck", (0, -180, 790), 80, 60, D, Y); ahead(790, -330, 380, 200, 0); box("Output shutter", (0, -330, 1238), (1130, 36, 46), T, 6); box("Pylon", (0, 60, 1050), (560, 360, 110), D, 16); box("Rack", (0, 40, 1160), (1200, 620, 110), A, 20)
        for i in range(8): x = (i - 3.5) * 144; box("Breech", (x, 150, 1300), (124, 420, 170), A, 16); gun(x, 1300, -60, -600, 48); line("Input", [(x, 370, 1300), (x, 330, 1392), (x, -40, 1392)], 9, B)
        [box("Rack end", (j * 610, -60, 1300), (50, 560, 330), A, 16) for j in sides]; box("Clock blade", (0, -110, 1470), (1270, 60, 140), P, 12)
    else:
        box("Chest", (0, 10, 1090), (640, 420, 190), A, 28); [box("Bit", ((i - 3.5) * 66, -206, 1100), (34, 14, 100), T, 4) for i in range(8)]; cyl("Neck", (0, 0, 1220), 90, 90); ahead(1360, -10, 390, 210, 80)
        box("Clock blade", (0, -215, 1010), (600, 40, 40), P, 6); box("Chest plate", (0, -176, 800), (360, 30, 260), A, 14)
        for j in sides:
            cyl("Shoulder", (j * 420, 10, 1110), 120, 200, D, X, 12); box("Pauldron", (j * 450, 10, 1230), (260, 300, 60), A, 18); bar("Upper arm", (j * 520, 10, 1090), (j * 620, 40, 840), 110, A, 130); cyl("Elbow", (j * 620, 40, 830), 84, 160, D, X, 8); box("Fore arm", (j * 620, -190, 830), (330, 330, 150), A, 24)
            for i in range(4): blade(j * 620 + (i - 1.5) * 80, 780, -330, -820, 120, 1)
def u574P(): u574("gun")
def u574Q(): u574("blade")

# --- 推敲：393 は 93 の武装姿、574 は A案の砲棚＋B案の人型から
def face(name, pts, y0, y1, m=A, b=16):              # XZ の多角形を Y 方向へ押し出した板
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y0, z)) for x, z in pts]); e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]; bmesh.ops.translate(bm, vec=(0, y1 - y0, 0), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return solid(bm, name, (0, 0, 0), m, b)
def legs93():                                        # 膝が腰より下がる、踏ん張った三脚
    def leg():
        cyl("Hip", (270, 0, 500), 88, 190, D, Y, 8); cyl("Hip cap", (270, -100, 500), 50, 14, B, Y); bar("Thigh", (270, 0, 500), (520, 0, 370), 130, D, 150); [bar("Rod", (330, t * 62, 545), (520, t * 62, 445), 34, G) for t in sides]; [bar("Rod sleeve", (330, t * 62, 545), (400, t * 62, 508), 50, A) for t in sides]
        cyl("Knee", (525, 0, 365), 100, 230, D, Y, 10); [(cyl("Knee disc", (525, t * 122, 365), 74, 18, G, Y, 5), cyl("Knee cap", (525, t * 133, 365), 28, 14, B, Y)) for t in sides]
        side_leg = [(470, 350), (600, 380), (720, 130), (600, 110)]; face("Shin", side_leg, -95, 95, A, 18); cyl("Ankle", (670, 0, 130), 60, 220, D, Y, 8); [cyl("Ankle cap", (670, t * 114, 130), 26, 12, B, Y) for t in sides]
        face("Foot", [(560, 60), (570, 120), (700, 150), (850, 100), (860, 60)], -140, 140, A, 14); box("Sole", (710, 0, 32), (320, 300, 64), D, 14)
    [turn(d, leg) for d in (-150, -30, 90)]
def body93():                                        # 八角の胴に、首を挟まず兜を載せる
    legs93(); cyl("Turntable", (0, 20, 535), 330, 90, D, Z, 12); ring("Turntable ring", (0, 20, 535), 334, 14, B, Z); bay(20, 795)
    face("Front plate", [(-230, 575), (230, 575), (320, 670), (320, 940), (250, 1030), (-250, 1030), (-320, 940), (-320, 670)], -285, -200, A, 14)
    for j in sides: box("Side armor", (j * 278, 20, 800), (90, 400, 400), A, 18); [box("Vent", (j * 326, 60 + 50 * t, 700), (8, 24, 120), D, 2) for t in (0, 1, 2)]
    side("Chin", [(-270, 1025), (-250, 1090), (230, 1090), (230, 1025)], -260, 260, D, 12)
    side("Helmet", [(-310, 1195), (-320, 1250), (-270, 1290), (260, 1290), (280, 1240), (280, 1080), (-150, 1080), (-150, 1195)], -300, 300, A, 20)
    face("Crown", [(-255, 1285), (255, 1285), (225, 1400), (150, 1460), (-150, 1460), (-225, 1400)], -215, 235, A, 26); box("Crown seam", (0, 10, 1288), (520, 470, 14), D, 3); [box("Crown fin", (j * 236, 20, 1340), (20, 220, 60), G, 5) for j in sides]
    box("Visor bed", (0, -190, 1140), (500, 90, 110), D, 10); [bar("V window", (j * 215, -240, 1170), (j * 45, -240, 1115), 30, T, 14) for j in sides]
    FLEET or [(box("Door", (j * 262, 325, 795), (36, 210, 350), A, 10), box("Door latch", (j * 240, 390, 795), (12, 40, 60), B, 4)) for j in sides]
    [box("Helmet vent", (j * 130, 282, 1190), (150, 12, 50), D, 3) for j in sides]
def u393R():                                         # 93 の「大砲1＋回転砲3」を左右に一組ずつ
    body93()
    for j in sides:
        cyl("Trunnion", (j * 300, 40, 1010), 120, 90, D, X, 12); cyl("Gun case", (j * 470, 130, 1030), 158, 400, A, Y, 26); cyl("Case back", (j * 470, 334, 1030), 110, 12, D, Y); [box("Case slit", (j * 470, 344, 980 + 34 * t), (130, 8, 14), G, 2) for t in range(4)]
        cyl("Case ring", (j * 470, -86, 1030), 146, 40, P, Y, 6); ring("Case trim", (j * 470, -112, 1030), 122, 10, B, Y)
        fire(int(j > 0), 2, lambda: (cyl("Barrel", (j * 470, -375, 1030), 104, 590, G, Y, 6), [box("Barrel rib", (j * 470 + 104 * cos(radians(a)), -380, 1030 + 104 * sin(radians(a))), (26, 440, 26), D, 5) for a in range(30, 390, 60)], cyl("Muzzle", (j * 470, -680, 1030), 134, 100, A, Y, 14), cyl("Bore", (j * 470, -732, 1030), 92, 8, D, Y), ring("Out", (j * 470, -735, 1030), 98, 10, T, Y)))
        def turret():
            cyl("Turret disc", (j * 150, -300, 790), 132, 50, D, Y, 8); ring("Turret trim", (j * 150, -326, 790), 122, 8, B, Y)
            for q in range(3): a = radians(90 + 120 * q); x, z = j * 150 + 66 * cos(a), 790 + 66 * sin(a); cyl("Barrel", (x, -400, z), 38, 170, G, Y, 5); cyl("Muzzle", (x, -490, z), 50, 46, A, Y, 7); cyl("Bore", (x, -514, z), 33, 6, D, Y); ring("Small ring", (x, -440, z), 41, 5, B, Y)
        spin3((j * 150, 0, 790), turret)
    box("Bridge", (0, -292, 960), (130, 16, 22), B, 4)
def u393S():                                         # 四段に細くなる長砲を、93 と同じ肩の筒から左右に
    body93()
    for j in sides:
        cyl("Trunnion", (j * 330, 40, 1010), 120, 150, D, X, 12); cyl("Gun case", (j * 470, 150, 1030), 158, 360, A, Y, 26); cyl("Case back", (j * 470, 334, 1030), 110, 12, D, Y); [box("Case slit", (j * 470, 344, 980 + 34 * t), (130, 8, 14), G, 2) for t in range(4)]
        for q in range(4): r_ = 130 - 18 * q; y = -30 - 200 * q; cyl("Stage collar", (j * 470, y - 20, 1030), r_ + 16, 50, P if q == 0 else A, Y, 8); ring("Stage ring", (j * 470, y - 48, 1030), r_ + 4, 9, B, Y); cyl("Barrel", (j * 470, y - 110, 1030), r_ - 8, 190, G, Y, 6)
        cyl("Muzzle", (j * 470, -870, 1030), 92, 80, A, Y, 12); cyl("Bore", (j * 470, -912, 1030), 60, 8, D, Y); ring("Out", (j * 470, -914, 1030), 68, 8, T, Y)
        for q in range(4): box("Stage", (j * 150, -292, 690 + 66 * q), (170, 14, 40), T if q == 0 else D, 6)
    box("Bridge", (0, -292, 960), (130, 16, 22), B, 4)
def wlegs2():                                        # 273 の双輪の四脚を、太く短く踏ん張らせる
    for x in sides:
        for y in sides:
            bar("Thigh", (x * 200, y * 150 + 30, 560), (x * 420, y * 330 + 30, 520), 140, D, 160); cyl("Knee", (x * 430, y * 345 + 30, 510), 96, 210, D, X, 10); cyl("Knee disc", (x * 542, y * 345 + 30, 510), 66, 20, A, X, 5); cyl("Knee cap", (x * 555, y * 345 + 30, 510), 26, 14, B, X)
            bar("Shin", (x * 440, y * 365 + 30, 500), (x * 460, y * 415 + 30, 300), 170, A, 190); bar("Rod", (x * 330, y * 330 + 30, 470), (x * 372, y * 405 + 30, 310), 34, G); box("Bogie", (x * 460, y * 415 + 30, 290), (290, 250, 32), A, 10); box("Fork", (x * 460, y * 415 + 30, 210), (74, 130, 150), D, 10); cyl("Axle", (x * 460, y * 415 + 30, 134), 30, 250, D, X, 3)
            [(cyl("Wheel", (x * 460 + t * 80, y * 415 + 30, 134), 134, 100, D, X, 18), cyl("Hub", (x * 460 + t * 131, y * 415 + 30, 134), 74, 14, G, X, 4), cyl("Cap", (x * 460 + t * 140, y * 415 + 30, 134), 30, 12, B, X)) for t in sides]
def trunk(kind="574"):                                         # 腰→コアの胴。上ほど広がる
    box("Pelvis", (0, 30, 545), (480, 420, 90), D, 16); bay(50, 785)
    face("Front plate", [(-170, 590), (170, 590), (235, 700), (255, 985), (-255, 985), (-235, 700)], -225, -165, A, 14)
    for j in sides: face("Side armor", [(j * 236, 600), (j * 290, 640), (j * 325, 800), (j * 325, 985), (j * 236, 985)], -140, 240, A, 16); [box("Bit", (j * (52 + 44 * i), -232, 880), (24, 12, 120), (T if j > 0 else B) if kind == "574" else (T if i in (0, 3) else B) if kind == "374" else T, 4) for i in range(4)]
    if kind == "573": box("Latch level", (0, -236, 955), (380, 24, 22), P, 5)
    else: box("Clock edge", (0, -236, 830), (26, 24, 300), P, 5)
def pack(x, z, y1=-640, w=92, g=40, no=0):                             # 一路ぶんの砲
    box("Breech", (x, 130, z), (w, 380, 150), A, 14); fire(no, 8, lambda: gun(x, z, -50, y1, g)); line("Input", [(x, 326, z), (x, 326, z + 84), (x, -50, z + 84)], 9, B)
def u574R(kind="574"):                                         # 砲棚を四門ずつ両肩に分け、頭と胸を中央に立てる
    wlegs2(); trunk(kind); face("Chest", [(-255, 985), (255, 985), (300, 1060), (270, 1190), (-270, 1190), (-300, 1060)], -210, 240, A, 22)
    cyl("Neck", (0, -10, 1230), 96, 90); ahead(1370, -20, 390, 210, 70)
    for j in sides:
        cyl("Shoulder", (j * 330, 40, 1075), 110, 130, D, X, 12); box("Rack", (j * 522, 40, 1010), (400, 600, 70), A, 18); box("Rack keel", (j * 470, 60, 940), (200, 360, 90), D, 14); bar("Rack brace", (j * 490, 60, 920), (j * 300, 60, 600), 70, D, 110); bar("Brace rod", (j * 520, -40, 900), (j * 330, -40, 600), 30, G)
        for i in range(4):
            x = j * (372 + 96 * i); hi = kind == "374" and i in (1, 2); pack(x, 1210 if hi else 1118, -640, 86, 35, 4 + i if j > 0 else 3 - i)
            if kind == "374":                            # 入口も前。Q D D Q の端子の並びを、段違いの砲と取り込み口で表す
                z = 1118 if hi else 1210; cyl("Intake", (x, -120, z), 34, 150, G, Y, 4); ring("Intake lip", (x, -196, z), 33, 8, B, Y); cyl("Intake bore", (x, -196, z), 27, 6, D, Y)
                box("Gun riser" if hi else "Intake riser", (x, 60, z), (70, 230, 100), D, 8)
            if kind == "573": box("Latch slat", (x + j * 48, -135, 1135), (14, 130, 180), A, 3)   # 開いた羽板。閉じると砲列をふさぐ
        side("Rack end", [(-300, 975), (330, 975), (330, 1130), (250, 1225), (-200, 1225), (-300, 1130)], *sorted((j * 708, j * 748)), A, 12); box("Output shutter", (j * 516, -290, 1060), (370, 34, 36), T, 6)
    if kind == "573": tick(lambda: box("Latch shaft", (0, -135, 1236), (1500, 30, 26), P, 6), 1, 9)                     # 高さで効くので、刃ではなく横棒
    else: tick(lambda: box("Clock blade", (0, 190, 1350 if kind == "374" else 1265), (1500, 44, 90), P, 10))
def u374R(): u574R("374")
def u573R(): u574R("573")
def u574S():                                         # 八門の砲棚を一枚の肩にして、その上に頭を立てる
    wlegs2(); trunk(); box("Rack keel", (0, 50, 1020), (560, 420, 80), D, 16); box("Rack", (0, 40, 1085), (1230, 620, 70), A, 18)
    for i in range(8): pack((i - 3.5) * 140, 1194)
    for j in sides: side("Rack end", [(-310, 1040), (360, 1040), (360, 1200), (270, 1320), (-190, 1320), (-310, 1200)], *sorted((j * 595, j * 650)), A, 14)
    box("Output shutter", (0, -300, 1138), (1150, 34, 36), T, 6); box("Clock blade", (0, -60, 1310), (1190, 50, 50), P, 10)
    box("Head deck", (0, 110, 1312), (460, 260, 44), D, 10); ahead(1430, 90, 400, 190, 20)
def u191P():                                         # 193B と同じ舟形と前後の砲。送りは一本の軸、向きは一本の針
    u193("gun"); tick(lambda: (box("Clock shaft", (0, 219, 975), (980, 22, 46), P, 5), box("Clock arm", (430, 95, 985), (60, 250, 46), P, 8)), 2)
    box("Dial stand", (0, 252, 965), (110, 44, 60), D, 8); cyl("Direction dial", (0, 252, 1135), 155, 44, A, Y, 8); cyl("Dial face", (0, 278, 1135), 116, 10, D, Y); [cyl("Tick", (136 * cos(radians(22.5 * q)), 277, 1135 + 136 * sin(radians(22.5 * q))), 9, 12, B if q % 4 else T, Y) for q in range(16)]; dial((0, 286, 1135), lambda: bar("Direction needle", (0, 286, 1135), (-68, 286, 1203), 24, T, 10))

# --- 284・285：同じ部品のまま、上下に合体する
PAIR = {}
def about(p, a, fn): moved(fn, M.Translation(V(p)) @ M.Rotation(radians(a), 4, "X") @ M.Translation(-V(p)))   # 点 p を通る左右の軸で a 度まわす
def up(dz, fn): moved(fn, M.Translation(V((0, 0, dz))))
def mtorso(z, hi):                                   # 82 の樽の胴。4×4 の升は、上位か下位の桁だけ起きる
    bay(40, z); box("Deck", (0, 20, z + 238), (560, 420, 26), D, 8)
    face("Front plate", [(-200, z - 205), (200, z - 205), (240, z - 120), (240, z + 215), (-240, z + 215), (-240, z - 120)], -235, -185, A, 14); box("Cell bed", (0, -238, z + 30), (290, 12, 290), D, 6)
    for a in range(4):
        for b in range(4): on = a + b > 3 if hi else a + b < 4; box("Cell", ((a - 1.5) * 66, -252 - 8 * on, z + 30 + (b - 1.5) * 66), (54, 24 + 16 * on, 54), T if on else A, 5)
    for j in sides: box("Side armor", (j * 262, 40, z + 10), (52, 370, 400), A, 16); box("Door", (j * 262, 325, z), (36, 200, 350), A, 10); [box("Vent", (j * 291, 40 + 50 * t, z - 110), (8, 24, 100), D, 2) for t in (0, 1, 2)]
def u284(dock=None):                                 # 上。肩の四段が主役。両腕は二連の砲、靴底は合体したときの砲口
    box("Pelvis", (0, 30, 645), (560, 360, 78), D, 14); mtorso(900, True)
    cyl("Neck", (0, 0, 1165), 90, 60); ahead(1300, -10, 330, 240, 0); box("Crown bed", (0, 0, 1427), (250, 170, 18), D, 5); [box("Crown", ((q - 1.5) * 62, 0, 1487), (46, 130 , 106), A, 10) for q in range(4)]
    for j in sides:
        cyl("Shoulder", (j * 330, 20, 1030), 80, 100, D, X, 10); box("Upper arm", (j * 420, 20, 1000), (130, 190, 230), A, 24); cyl("Elbow", (j * 420, 20, 855), 62, 150, D, X, 8)
        box("Breech", (j * 420, -90, 850), (150, 270, 190), A, 18); [gun(j * 420, z, -225, -430, 34) for z in (805, 895)]
        box("Stack post", (j * 370, 20, 1230), (50, 80, 250), D, 6)
        for q in range(4): w = 170 + 62 * q; box("Stack", (j * (300 + w / 2), 20, 1150 + 62 * q), (w, 240 + 14 * q, 40), A, 12); box("Product high", (j * (300 + w / 2), -102 - 7 * q, 1150 + 62 * q), (w * .5, 10, 18), T, 3)
        def leg(j=j):
            cyl("Hip", (j * 305, 30, 640), 74, 180, D, X, 8); box("Thigh", (j * 309, 30, 490), (184, 170, 240), A, 24); [bar("Bus", (j * 305 + (q - 1.5) * 28, -62, 590), (j * 305 + (q - 1.5) * 28, -62, 400), 14, B if j > 0 else P) for q in range(4)]
            cyl("Knee", (j * 305, 30, 330), 84, 210, D, X, 10); [cyl("Knee cap", (j * 305 + t * 108, 30, 330), 44, 10, B, X, 3) for t in sides]
            def shin():
                box("Shin", (j * 309, 30, 195), (222, 180, 210), A, 26); box("Boot", (j * 313, -10, 62), (232, 330, 76), A, 18); box("Sole", (j * 315, -10, 17), (238, 342, 34), D, 8)
                for y in (-85, 65):              # 合体のときだけ、靴底から砲身を 110 送り出す
                    if dock: cyl("Leg barrel", (j * 305, y, -45), 58, 130, G, Z, 4); cyl("Leg muzzle", (j * 305, y, -92), 74, 60, A, Z, 8); cyl("Bore", (j * 305, y, -124), 50, 8, D, Z); ring("Out", (j * 305, y, -124), 60, 7, T, Z)
                    else: cyl("Bore", (j * 305, y, 4), 60, 8, G, Z)
            about((0, 30, 330), -90, shin) if dock == "A" else shin()
        about((0, 30, 640), -90, leg) if dock == "B" else leg()
def u285(dock=None):                                 # 下。腰の四枚の裾が主役。両腕は刃、足首の四段は合体時に床へ広がる
    low = 200 if dock else 0
    def top():
        box("Pelvis", (0, 30, 735), (500, 340, 78), D, 14); mtorso(990, False)
        def hd(): ahead(1415, -10, 300, 232, 0)
        if dock == "B":
            up(-305, lambda: moved(hd, M.Translation(V((0, -390, 0))))); [bar("Head arm", (j * 172, -60, 1190), (j * 172, -330, 1130), 34, D) for j in sides]
            cyl("Turntable", (0, 30, 1291), 215, 90, D, Z, 8); ring("Turntable ring", (0, 30, 1290), 216, 13, B, Z)
        else: hd(); cyl("Neck", (0, 0, 1270), 90, 60)
        for j in sides:
            cyl("Shoulder", (j * 330, 20, 1110), 80, 100, D, X, 10); box("Upper arm", (j * 425, 20, 1085), (130, 200, 270), A, 24); cyl("Elbow", (j * 425, 20, 920), 62, 150, D, X, 8)
            box("Forearm", (j * 425, -100, 910), (140, 280, 170), A, 18); box("Blade root", (j * 425, -245, 900), (76, 50, 150), D, 6); blade(j * 425, 975, -250, -720, 170, -1, 44); bar("Heat line", (j * 425 + j * 24, -260, 945), (j * 425 + j * 24, -480, 945), 12, B)
            if dock != "B": box("Cradle", (j * 305, 30, 1252), (190, 190, 30), D, 6)
            if not dock: box("Lock cheek", (j * 345, 30, 1278), (150, 140, 20), D, 5); cyl("Lock pin", (j * 345, 30, 1290), 32, 14, B, Z, 4)   # 留め板は、単独では肩の上に伏せる
            if dock == "A":                              # 膝の受け。後ろの当て板と、外から差す留め軸
                side("Cradle jaw", [(118, 1262), (152, 1262), (152, 1400), (124, 1400)], j * 305 - 95, j * 305 + 95, D, 6); side("Lock cheek", [(-40, 1262), (100, 1262), (80, 1410), (-20, 1410)], *sorted((j * 424, j * 446)), D, 6); box("Cheek foot", (j * 405, 30, 1255), (90, 140, 22), D, 5); cyl("Lock pin", (j * 427, 30, 1361), 30, 60, B, X, 4); box("Knee seat", (j * 305, 55, 1271), (170, 80, 12), G, 2)
        for q in range(4): x = (q - 1.5) * 118; cyl("Skirt hinge", (x, -205, z - 250), 22, 90, D, X, 4); bar("Skirt", (x, -225, z - 255), (x * 1.12, -300, z - 520), 106, A, 34); bar("Product low", (x * 1.03, -262, z - 320), (x * 1.09, -300, z - 460), 36, T, 14)
    up(-low, top)
    for j in sides:
        hx, hz = j * 165, 700 - low; kx, kz, ax = (j * 389, 450, j * 504) if dock else (j * 175, 470, j * 185)   # 腿 230・脛 340 は同じ長さのまま、膝を外へ開く
        cyl("Hip", (hx, 30, hz), 78, 170, D, Y, 8); bar("Thigh", (hx, 30, hz), (kx, 30, kz), 170, G, 180); cyl("Knee", (kx, 30, kz), 88, 210, D, Y, 8); [cyl("Knee cap", (kx, 30 + t * 108, kz), 46, 10, B, Y, 3) for t in sides]
        bar("Shin", (kx + (ax - kx) * .1, 30, kz - 34), (ax, 30, 130), 210, A, 230); box("Boot", (ax, 0, 90), (250, 360, 100), A, 20); box("Sole", (ax, 0, 20), (260, 370, 40), D, 8)
        if dock: [box("Ankle step", (ax + j * (140 + 44 * q), 0, 90 - 26 * q), (110, 380 + 50 * q, 24), A, 6) for q in range(4)]
        else: [box("Ankle step", (ax, 0, 190 - 32 * q), (250 + 16 * q, 280 + 34 * q, 20), A, 6) for q in range(4)]
def pair(dock, dz, lift=0):
    old = set(col.objects); u285(dock); lo = set(col.objects) - old; up(dz - 200 + lift, lambda: u284(dock)); PAIR[col.name] = (lo, set(col.objects) - lo - old)
def u284P(): u284()
def u285P(): u285()
def u28XA(): pair("A", 1031)
def u28XB(): pair("B", 730)
def u28XC(): pair("A", 1031, 400)
def u28XD(): pair("B", 730, 400)

# --- 第3組：74・109・221・283
# --- 284・285 の融合型の合体（User 案 12:21）。284＝上半身と腰枠、285＝背負い物と脚。胸の升は段々に割れて噛み合う
# どの部品も同じ物を連続して動かす。値は 0=単独 1=合体
pi_ = radians(180)
from math import atan2 as atan2_
mix = lambda a, b, t: a + (b - a) * t
sm = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0), 1))
def aby(p, a, fn): moved(fn, M.Translation(V(p)) @ M.Rotation(radians(a), 4, "Y") @ M.Translation(-V(p)))
def stair(hi, z, y, dz=0):                           # 色の付いた升だけを、段々の下敷きごと動かす
    c = [(a, b) for a in range(4) for b in range(4) if (a + b > 3) == hi]
    for a in range(1 if hi else 0, 4): bs = [b for q, b in c if q == a]; lo, up_ = min(bs), max(bs); box("Stair bed", ((a - 1.5) * 66, y + 26, z + dz + ((lo + up_) / 2 - 1.5) * 66), (65, 12, 66 * len(bs) - 1), D, 2)
    box("Rail shoe", ((152 if hi else -152), y + 32, z + dz + (33 if hi else 0)), (40, 12, 190 if hi else 256), D, 2)   # 外の列は左右のレールをつかむ
    for a, b in c: box("Cell", ((a - 1.5) * 66, y, z + dz + (b - 1.5) * 66), (54, 40, 54), T, 5)
def tele(label, a, d, L, n_, ln, w0, dw, m, h0, dh):       # 長さを変えない n_ 段の筒。a から d の向きへ全長 L まで送り出す
    for q in range(n_): o_ = q * (L - ln) / (n_ - 1); bar(label, tuple(a + d * o_), tuple(a + d * (o_ + ln)), w0 - dw * q, m, h0 - dh * q)
def ftorso(z, hi, fw, sl, sh, open_):                # fw 升が前へ出る / sl 上下に滑る / sh 雨戸が下からせり上がる
    [tele("Tray rail", V((j * 96, -120, z - 188)), V((0, 1, 0)), 330 + CORE, 3, 330, 22, 4, G, 16, 3) for j in sides]; box("Core tray", (0, 40 + CORE, z - 182), (236, 300, 9), D, 3)   # 三段の台がコアを後ろへ送る
    bay(40, z); box("Deck", (0, 20, z + 238), (560, 420, 26), D, 8); box("Chest top", (0, -208, z + 191), (292, 53, 48), A, 8); box("Chest low", (0, -208, z - 156), (292, 53, 98), A, 8)   # 升の窓を抜いた胸
    for j in sides: face("Chest strip", [(j * 147, z - 205), (j * 200, z - 205), (j * 240, z - 120), (j * 240, z + 215), (j * 147, z + 215)][::j], -235, -182, A, 10)
    for j in sides:
        box("Side armor", (j * 262, 40, z + 10), (52, 370, 400), A, 16); [box("Vent", (j * 291, 40 + 50 * t, z - 110), (8, 24, 100), D, 2) for t in (0, 1, 2)]
        H_ = V((j * 218, 267, 0)); moved(lambda: box("Door", (j * 107, 250, z), (210, 34, 350), A, 10), M.Translation(H_) @ M.Rotation(radians(-j * 100 * open_), 4, "Z") @ M.Translation(-H_))   # 外の縦軸で開く
    box("Cell bed", (0, -189, z + 30), (290, 8, 270), D, 2)   # 白い升は軸ごと奥へ沈み、胸下の箱に重ねた三枚の雨戸が、別々の溝をまっすぐ上がる
    for a in range(4):
        for b in range(4):
            if (a + b > 3) != hi: y_ = -250 + 24.5 * min(sh * 4, 1); box("Blank cell", ((a - 1.5) * 66, y_, z + 30 + (b - 1.5) * 66), (54, 20, 54), A, 5); box("Cell stem", ((a - 1.5) * 66, y_ + 25, z + 30 + (b - 1.5) * 66), (22, 32, 22), G, 2)
    box("Shutter case", (0, -265.5, z - 154), (304, 7, 96), A, 3); box("Case foot", (0, -248, z - 199), (304, 28, 6), D, 1); [box("Case side", (j * 149, -248, z - 154), (6, 28, 96), D, 1) for j in sides]
    for q in range(3): u = min(max((sh - .25) / .75 * 3 - (2 - q), 0), 1); box("Shutter", (0, -257 + 9 * q, z + mix(-152, 30 + (q - 1) * 90, u)), (288, 8, 88), A, 2)
    if hi: [box("Chest rail", (j * mix(188, 170, max(fw - .8, 0) / .2), -258, z + 47.5), (22, 24, 235), G, 4) for j in sides]   # 284 側の受け渡しのレール。下端は 285 のレールの上端へ続く
    stair(hi, z + 30, mix(-272, -308, min(fw / .8, 1)), (-272.5 if hi else 272.5) * sl)
def f284(z=900, leg=0, arm=0, fw=0, sl=0, sh=0, lid=0, fc=0, hd=0, open_=0, lock=0):
    ftorso(z, True, fw, sl, sh, open_); box("Pelvis", (0, 30, z - 255), (560, 360, 78), D, 14); cyl("Neck", (0, 0, z + 265), 90, 60); st = lambda v, a, b: min(max((v - a) / (b - a), 0), 1); hr = 1 - (1 - st(hd, 0, .6)) ** 2; h0_ = z + 400; hz = h0_ - 30 * hr; s_ = 122 * leg; ld = 100 * leg
    box("Shell back", (0, 107, hz), (330, 30, 236), A, 12); box("Shell floor", (0, 0, hz - 110), (270, 180, 16), D, 4)
    def fplate(): box("Face plate", (0, -125, h0_), (326, 34, 236), A, 16); box("Visor", (0, -143, h0_ - 4), (277, 26, 65), D, 10); cyl("Eye", (0, -157, h0_ - 4), 24, 12, T, Y); [bar("Face hinge", (j * 138, -140, h0_ - 96), (j * 138, -212, z + 275), 18, G) for j in sides]
    about((0, -212, z + 275), 180 * fc, fplate)      # 顔の板が胸へ倒れる
    hx = hz + 2 + 100 * hr                           # 奥から合体後の頭がせり上がる。殻の内のり 270×205 に収まる大きさ
    box("True head", (0, 8, hx - 8), (232, 156, 168), D, 12); side("True helm", [(y, hx + q) for y, q in ((-104, 40), (-104, 66), (-58, 109), (66, 109), (88, 62), (88, 40))], -122, 122, A, 12)   # 前下がりの厚い庇の奥に、目を沈める
    box("True visor", (0, -72, hx + 20), (200, 20, 40), D, 4); cyl("True ring", (0, -86, hx + 19), 26, 12, B, Y, 3); cyl("True eye", (0, -92, hx + 19), 19, 12, T, Y, 3)
    for j in sides: side("True cheek", [(y, hx + q) for y, q in ((-84, -58), (-84, -2), (-72, 38), (46, 38), (46, -94), (-46, -94))], *sorted((j * 90, j * 128)), A, 5)
    face("True jaw", [(-58, hx - 94), (58, hx - 94), (87, hx - 56), (87, hx - 4), (-87, hx - 4), (-87, hx - 56)], -84, -60, A, 5); box("True grille", (0, -81.5, hx - 34), (112, 6, 44), D, 2); [box("True rib", (q * 22, -82.5, hx - 34), (9, 5, 44), G, 1) for q in (-2, -1, 0, 1, 2)]
    ky = hx + 46 * st(hd, .62, 1); side("True keel", [(y, ky + q) for y, q in ((-98, 30), (-90, 58), (-40, 106), (62, 106), (80, 62), (80, 30))], -13, 13, G, 4)   # 兜の中央の峰が最後に立つ
    box("True neck", (0, 6, hx - 90 - 32 * hr), (170, 120, 70), D, 12); box("Neck sleeve", (0, 6, hz - 88 + 16 * hr), (150, 100, 70), G, 8)   # 首は二段で伸び、殻の底から離れない
    face("Gorget", [(-128, hz - 100), (128, hz - 100), (128, hz - 30), (60, hz - 14), (-60, hz - 14), (-128, hz - 30)], -104.5, -86.5, A, 5)   # 顔の板の裏に隠れた喉当て。頭が上がると首の前をふさぐ
    for j in sides:
        box("Shell side", (j * 150, -4, hz), (30, 206, 236), A, 12); box("Ear", (j * 175, -10, hz), (22, 145, 120), A, 8); [box("Groove", (j * 187, -10 + t * 28, hz), (6, 14, 76), D, 1) for t in sides]
        dx = 130 * lid                               # 屋根が左右へ割れて滑り、外へ10度下がる。冠は芯から伸びて、頭の両脇に段違いの塔として並ぶ
        def top():
            box("Lid", (j * (82 + dx), -10, hz + 126), (162, 236, 18), A, 6); box("Crown bed", (j * (64 + dx), 0, hz + 138), (122, 150, 14), D, 4)
            for x, up_, u in ((31, 80, sm(st(hd, .30, .80))), (93, 26, sm(st(hd, .42, .92)))): box("Crown core", (j * (x + dx), 0, hz + 190), (34, 112, 90), G, 4); box("Crown", (j * (x + dx), 0, hz + 192 + up_ * u), (46, 130, 100), A, 10)
        aby((j * 199, 0, hz + 117), j * 10 * lid, top)
        tele("Crown rail", V((j * 20, 104, hz + 113)), V((j, 0, 0)), 140 + dx, 2, 140, 16, 5, G, 8, 2); box("Ear bracket", (j * 182, -10, hz + 88), (34, 110, 56), G, 5)
        cw = sm(st(arm, .3, .7)); [(box("Collar wing", (j * (233 + 80 * q * cw), -35, z + 243 + 17 * q), (88, 300, 15), A, 5), box("Collar lip", (j * (233 + 80 * q * cw), -201, z + 236 + 13 * q), (88, 16, 34 + 8 * q), A, 5)) for q in (1, 2)]   # 襟の板が二段で外へ滑り、肩の軸の上を覆う
        ax, A9, dn, gd = mix(420, 612, st(arm, 0, .3)), st(arm, .3, .7), 385 * st(arm, .7, 1), st(arm, 0, .3)   # 肩の軸を外へ送り、四段の板を腕の方へ90度回してから、梯子のように下へ滑らせる
        cyl("Shoulder", (j * 330, 20, z + 130), 80, 100, D, X, 10)
        tele("Arm link", V((j * 330, 20, z + 130)), V((j, 0, 0)), ax - 330, 3, 115, 96, 14, G, 120, 16)
        cyl("Shoulder out", (j * ax, 20, z + 130), 84, 150, D, X, 10); [cyl("Arm rod", (j * ax + t * 34, 20, z + 40 - dn), 20, 180, G, Z, 3) for t in sides]; uz = z + mix(100, 30, arm); el = z - 45 - dn; box("Arm sleeve", (j * ax, 20, z + mix(100, -140, dn / 385)), (104, 160, 200), G, 10); box("Arm sleeve", (j * ax, 20, z + mix(100, -300, dn / 385)), (84, 130, 200), D, 8)
        box("Upper arm", (j * ax, 20, uz), (130, 190, 230), A, 24); cyl("Elbow", (j * ax, 20, el), 62, 150, D, X, 8); box("Breech", (j * ax, -90, el - 5), (150, 270, 190), A, 18)
        for t in sides:
            cyl("Sleeve", (j * ax, mix(-110, -335, arm), el - 5 + t * 45), 42, 230, G, Y, 4)
            rc = 46 * pulse((.55, .65, .75, .85)[(j > 0) * 2 + (t > 0)], .06); gun(j * ax, el - 5 + t * 45, mix(-200, -410, arm) + rc, mix(-430, -640, arm) + rc, 34)   # 四門が順に撃って下がる
        face("Pauldron", [(j * ax + a, z + 130 + b) for a, b in ((-82, -56), (-60, -66), (60, -66), (82, -56), (82, 46), (48, 82), (-48, 82), (-82, 46))], -120, -94, A, 5); box("Pauldron arm", (j * (ax - 83), -46, z + 199), (13, 104, 14), G, 3)   # 肩の軸の前に立つ盾。番号・型番・ロゴは、単体でも合体でもここで正面を向く
        def guard(): box("Fold guard", (j * (ax + 94), 20, el + 130), (34, 210, 250), A, 12); box("Fold guard in", (j * (ax + 124), 20, el + 130 + 170 * gd), (24, 190, 230), A, 10)
        about((0, 20, el), 90 * gd, guard); [cyl("Fold hinge", (j * (ax + 104 + 65 * q * dn / 385), 20, el), 40 - 5 * q, 84, D, X, 4) for q in range(3)]   # 上腕の外板が肘から前へ倒れ、前腕の盾になる
        def stack():
            box("Stack post", (j * (ax - 50), 20, z + 317 - 19 * A9 + 45 * sin(pi_ * A9)), (50, 80, 205), D, 6)
            for q in range(4): w = 170 + 62 * q; x_, zz = j * (ax - 120 + w / 2 + (0, 60, 160, 300)[q] * dn / 385), z + 130 + mix(120 + 62 * q, 118 + 46 * q, A9) + 45 * sin(pi_ * A9) + 14 * (1 - A9) * sum(pulse(.1 + .1 * i) for i in range(q + 1)); box("Stack", (x_, 20, zz), (w, 240 + 14 * q, 40), A, 12); box("Product high", (x_, -102 - 7 * q, zz), (w * .5, 10, 18), T, 3); q and [box("Stack key", (x_ - j * (w / 2 - 58), 20 + t * 80, zz - 22.8), (100, 22, 5.6), G, 1) for t in sides]   # 内どなりの板に掛かる案内
        aby((j * ax, 20, z + 130), j * 90 * A9, stack)
        x0 = j * (305 + s_)                          # 脚。合体では外へ寄せ、285 の胴を両側から挟む腰枠になる
        tele("Hip slide", V((j * 180, 30, z - 255)), V((j, 0, 0)), abs(x0) - 180, 2, 150, 62, 12, G, 62, 12)
        cyl("Hip", (x0, 30, z - 260), 74, 180, D, X, 8); box("Thigh", (x0 + j * 4, 30, z - 410), (184, 170, 240), A, 24); [bar("Bus", (x0 + (q - 1.5) * 28, -62, z - 310), (x0 + (q - 1.5) * 28, -62, z - 500), 14, B if j > 0 else P) for q in range(4)]
        [bar("Thigh rod", (x0 + t * 44, 30, z - 360 - ld), (x0 + t * 44, 30, z - 560 - ld), 40, G, 60) for t in sides]; zl = z - ld   # 脛から下が伸び、足裏が 285 の膝の棚に載る
        cyl("Knee", (x0, 30, zl - 570), 84, 200, D, X, 10); [cyl("Knee cap", (x0 + t * 104, 30, zl - 570), 44, 8, B, X, 3) for t in sides]
        box("Shin", (x0 + j * 4, 30, zl - 705), (222, 180, 210), A, 26); box("Boot", (x0 + j * 8, -10, zl - 838), (232, 330, 76), A, 18); box("Sole", (x0 + j * 10, -10, zl - 883), (238, 342, 34), D, 8)
        box("Lock bearing", (x0 - j * 63, 148, zl - 700), (68, 56, 72), D, 6); cyl("Waist lock", (x0 - j * mix(6, 101, lock), 148, zl - 700), 18, 170, B, X, 4)   # 脛の裏の軸受から、285 の腰の受け穴へ入る
        aby((j * mix(352, 299.5, fw), 30, zl - 780), -20.6 * j * fw, lambda: box("Thigh clamp", (j * mix(352, 299.5, fw), 30, zl - 780), (60, 150, 90), G, 8))   # 脛の内側から出て 285 の腿を外から押さえる
def f285(leg=0, sft=0, fold=0, bk=0, fw=0, sl=0, sh=0, open_=False, tilt=0, rw=0):
    z = mix(990, 1166, leg)
    ftorso(z, False, fw, sl, sh, open_); box("Pelvis", (0, 30, z - 255), (500, 340, 78), D, 14); dy = 450 * bk
    def pack():                                      # 頭と背の覆いは一つの塊のまま、屋根のレールを後ろへ滑る
        ahead(z + 425, -10 + dy, 300, 232, 0); cyl("Neck", (0, dy, z + 281), 90, 58); box("Pack cover", (0, 142 + dy, z + 410), (330, 44, 262), A, 20); box("Pack inset", (0, 166 + dy, z + 430), (230, 10, 130), D, 6); [box("Pack vent", (0, 172 + dy, z + 392 + 26 * q), (190, 10, 10), A, 2) for q in range(4)]; [cyl("Pack bolt", (j * 130, 166 + dy, z + 312), 16, 14, B, Y, 3) for j in sides]; box("Pack sole", (0, 40 + dy, z + 268.2), (260, 120, 12), D, 3); [box("Pack arm", (j * 50, dy - 105, z + 266), (24, 106, 14), G, 3) for j in sides]
    [box("Pack skid", (j * 110, dy - 50, z + 256.6), (40, 220, 10.8), G, 3) for j in sides]; cyl("Pack hinge", (0, dy - 150, z + 266), 8, 256, B, X, 2); [box("Pack foot", (j * 110, dy - 20, z + 246), (16, 90, 12), G, 2) for j in sides]   # レールに乗る台。後ろへ倒す蝶番は台の前端
    about((0, 300, z + 266), -90 * tilt, pack)
    [tele("Pack rail", V((j * 110, 0, z + 238)), V((0, 1, 0)), 200 + 330 * bk, 3, 225, 22, 5, G, 22, 5) for j in sides]
    [box("Slide rail", (j * mix(188, 170, max(fw - .8, 0) / .2), -258, z + 274 * min(fw / .8, 1)), (22, 24, 400), G, 4) for j in sides]
    for j in sides:
        S_, E_ = (0, 20 + 275 * sft, z + 120), None; al = radians(90 * fold); E_ = V((0, S_[1] + 190 * sin(al), S_[2] - 190 * cos(al)))
        def upper(): cyl("Shoulder", (j * 330, 20, z + 120), 80, 100, D, X, 10); box("Upper arm", (j * 425, 20, z + 95), (130, 200, 270), A, 24); cyl("Elbow", (j * 425, 20, z - 70), 62, 150, D, X, 8)
        def fore(): box("Forearm", (j * 425, -100, z - 80), (140, 280, 170), A, 18); box("Blade root", (j * 425, -245, z - 90), (76, 50, 150), D, 6); blade(j * 425, z - 15, -250, -720, 170, -1, 44); bar("Heat line", (j * 449, -260, z - 45), (j * 449, -480, z - 45), 12, B)
        moved(lambda: about((0, 20, z + 120), 90 * fold, upper), M.Translation(V((0, 275 * sft, 0)))); moved(lambda: about((0, 20, z - 70), 270 * fold + 52 * (1 - fold) * pulse(.62 if j > 0 else .82, .1), fore), M.Translation(E_ - V((0, 20, z - 70))))
        arm_ = M.Translation(V((0, 275 * sft, 0))) @ M.Translation(V((0, 20, z + 120))) @ M.Rotation(radians(90 * fold), 4, "X") @ M.Translation(-V((0, 20, z + 120)))   # 上腕の外板と骨が後ろ腰へ回り、帯と裾板になる
        w = lambda a, b: min(max((rw - a) / (b - a), 0), 1); rot = lambda p, a, x: M.Translation(p) @ M.Rotation(a, 4, x) @ M.Translation(-p); X_ = V((1, 0, 0))
        # 節1 上腕の軸で骨が下へ振れて伸びる → 節2 帯が内へ折れる → 節3 裾板が蝶番で返り、帯に沿って滑って下がる
        A0 = V((j * 499, 0, z - 30)); m1 = rot(arm_ @ A0, radians(67.7) * w(0, .25), X_) @ arm_; s1 = (m1.to_3x3() @ V((0, 0, 1))).normalized(); m2 = M.Translation(s1 * 100 * w(.15, .3)) @ m1
        moved(lambda: (box("Arm strut", (j * 499, 0, z + 100), (18, 36, 280), G, 4), cyl("Strut pin", (j * 499, 0, z - 30), 24, 26, D, X, 3)), m1); moved(lambda: (box("Strut rod", (j * 499, 0, z + 115), (10, 22, 250), D, 2), cyl("Strut pin", (j * 518, -20, z + 230), 16, 76, G, Y, 2), box("Strut head", (j * 508, 0, z + 230), (32, 34, 34), D, 3)), m2)
        B0 = m2 @ V((j * 518, -50, z + 230)); m3 = rot(B0, radians(90) * w(.5, .75), (-s1).cross(V((-j, 0, 0))).normalized()) @ m2; go = w(.75, 1); d2, u2_ = m2.to_3x3() @ V((0, 0, -1)), m2.to_3x3() @ V((0, 1, 0)); sg = 1 if d2.cross(u2_).x * j > 0 else -1; d3 = (m3.to_3x3() @ V((0, 0, -1))).normalized()
        moved(lambda: box("Arm spine", (j * 518, -50, z + 97), (20, 56, 266), D, 5), m3); moved(lambda: box("Spine rod", (j * 518, -50, z + 97), (12, 34, 250), G, 2), M.Translation(d3 * 160 * go) @ m3)
        v0 = (m3.to_3x3() @ V((0, 1, 0))).normalized(); tg = V((0, sin(radians(12)), -cos(radians(12)))); fa = atan2_(d3.dot(v0.cross(tg)), v0.dot(tg)); fa = min((fa + 2 * pi_ * n_ for n_ in (-1, 0, 1)), key=lambda q: abs(q - sg * pi_)); ph = mix(sg * pi_ * w(.27, .5), fa, go)
        hp = m3 @ V((j * 534, -84, z + 95))          # 二枚は一つの束のまま返り、帯に沿って分かれる
        for q, dl in enumerate((391, 207)): moved(lambda: (box("Arm leaf", (j * (537 + 18 * q), 22, z + 95), (12, 210, 176), A, 4), [box("Leaf line", (j * (537 + 18 * q + 7 * t), 40, z + 95), (3, 130, 40), T, 1) for t in sides if not (q and t > 0)], cyl("Leaf hinge", (j * 534, -84, z + 95 + (44 if q else -44)), 9, 84, G, Z, 2)), M.Translation(d3 * (dl - 135) * go) @ rot(hp, ph, d3) @ m3)
        box("Shoulder rail", (j * 291, mix(80, 210, sft), z + 120), (16, 330, 60), G, 4)
    ly = mix(130, 295, min(max(rw * 3.3 - 2.3, 0), 1)); box("Girdle latch", (0, ly, z - 261), (199, 110, 50), B, 6); box("Latch slide", (0, ly - 85, z - 261), (120, 110, 38), G, 4)   # 骨盤の中から送り出す受け
    for q in range(4): x = (q - 1.5) * 118; cyl("Skirt hinge", (x, -205, z - 250), 22, 90, D, X, 4); about((0, -205, z - 250), -16 * pulse(.1 + .1 * q), lambda: (bar("Skirt", (x, -225, z - 255), (x * 1.12, -300, z - 520), 106, A, 34), bar("Product low", (x * 1.03, -262, z - 320), (x * 1.09, -300, z - 460), 36, T, 14)))
    for j in sides:                                  # 腿と脛の中から内筒が出て伸びる。外の支柱と段、前後の踏ん張りが開く
        h, k, f = V((j * 165, 30, z - 290)), V((j * mix(175, 272, leg), 30, mix(470, z - 575, leg))), V((j * mix(185, 372, leg), 30, 130)); u1, u2 = (k - h).normalized(), (f - k).normalized(); O = lambda p, dy_: tuple(p + V((0, dy_, 0)))
        cyl("Hip", tuple(h), 78, 170, D, Y, 8); cyl("Knee", tuple(k), 88, 210, D, Y, 8); [cyl("Knee cap", O(k, t * 108), 46, 10, B, Y, 3) for t in sides]
        bar("Thigh", tuple(h), tuple(h + u1 * 190), 160, G, 180); [bar("Thigh rod", O(k - u1 * 186, t * 52), O(k, t * 52), 50, G, 50) for t in sides]
        bar("Shin", tuple(f - u2 * 300), tuple(f), 210, A, 230); [bar("Shin rod", O(k, t * 58), O(k + u2 * 262, t * 58), 56, G, 56) for t in sides]; bar("Shin guard", O(f - u2 * mix(305, 370, leg), -132), O(f - u2 * mix(65, 130, leg), -132), 206, A, 36)
        ax = f.x; p0, p1 = V((k.x + j * 100, 30, k.z - 10)), V((ax + j * mix(124, 190, leg), 30, mix(236, 104, leg))); tele("Brace", p0, (p1 - p0).normalized(), (p1 - p0).length, 3, 225, 40, 10, A, 210, 24)
        cyl("Brace pin", (ax + j * mix(124, 190, leg), 30, mix(236, 104, leg)), 34, 90, B, Y, 4)
        hs = V((k.x + j * mix(130, 60, leg), 30, k.z + mix(-20, 104, leg))); top_ = hs + V((j * 70 * leg, 0, -8)); bar("Shelf post", tuple(top_), tuple(top_ + (V((k.x + j * 118, 30, k.z - 70)) - top_).normalized() * 178), 44, G, 150)   # 膝の棚。284 の足裏を受け、外の支えへ力を流す
        aby(tuple(hs), j * 90 * (1 - leg), lambda: [box("Knee shelf", (hs.x + j * (62 + q * mix(4, 119, sm(leg / .8))), 30, hs.z + 9.9 - q * 13 * (1 - sm((leg - .8) / .2))), (118, 300 - 30 * q, 12), (A, G)[q], 3) for q in (0, 1)] + [box("Shelf link", (hs.x + j * (40 + mix(4, 119, sm(leg / .8))), 30 + t * 108, hs.z - .3 - 13 * (1 - sm((leg - .8) / .2))), (126, 36, 8), D, 2) for t in sides])
        box("Brace foot", (ax + j * mix(40, 196, leg), 30, 50), (80, 140, 98), D, 8)   # 外の支えを床まで通す
        [box("Heel", (ax, 30 + t * mix(70, 235, leg), 40), (150, 150, 56), A, 14) for t in sides]
        for q in range(4):
            w, dd = 125 + 8 * q, 280 + 34 * q; box("Ankle step", (ax - j * w / 2, 0, 190 - 32 * q), (w, dd, 20), A, 6)
            [box("Ankle step", (ax + j * mix(w / 2, 140 + 44 * q, leg), t * mix(dd / 4, 95 + 25 * q + (190 + 25 * q - dd / 2) / 2, leg), mix(190 - 32 * q, 90 - 26 * q, leg)), (110, dd / 2, 22), A, 6) for t in sides]
        box("Boot", (ax, 0, 90), (250, 360, 100), A, 20); box("Sole", (ax, 0, 20), (260, 370, 40), D, 8)
exec((HERE / "dress.py").read_text("utf8"))
def dressed(fn):
    global UP
    old = set(col.objects); fn(); new = [o for o in col.objects if o not in old]; UP = PAIR[col.name][1] if col.name in PAIR else set(new) if "284" in col.name else set(); t_ = dress(new)
def solo(fn, op, core):
    global CORE
    CORE = core; fn(open_=op); CORE = 0
def u284S(): dressed(lambda: f284())
def u285S(): dressed(lambda: f285())
def u284O(): dressed(lambda: solo(f284, 1, 0))
def u285O(): dressed(lambda: solo(f285, 1, 0))
def u28XS(): dressed(lambda: timeline(1))
def u28XT(): dressed(lambda: timeline(.545))
def timeline(t, o5=0, c5=0, tl=0, o4=0, c4=0, cy=None):
    global CORE, CY; CY = cy                                     # t 0→1。変形 → 降下 → 留める → 升が滑る → 頭が出る
    e = lambda a, b: (lambda x: x * x * (3 - 2 * x))(min(max((t - a) / (b - a), 0), 1)); fw, sl, sh = e(.56, .60), e(.60, .70), e(.70, .77)
    old = set(col.objects); CORE = c5; f285(e(.17, .29), e(0, .06), e(.06, .17), e(.10, .22), fw, sl, sh, rw=e(.18, .33), open_=o5, tilt=tl); lo = set(col.objects) - old; CORE = c4
    f284(1711 + 660 * (1 - e(.31, .54)), e(.20, .30), e(.08, .26), fw, sl, sh, e(.77, .82), e(.82, .89), e(.88, .98), open_=o4, lock=e(.545, .57)); CORE = 0; CY = None; PAIR[col.name] = (lo, set(col.objects) - lo - old)
def u284R(): f284()
def u285R(): f285()
def u28XE(): timeline(1)
def u28XG(): timeline(.43)
def u28XH(): timeline(.545)
def u28XF():
    old = set(col.objects); f285(1, 1, 1, 1, 1, 1, 1, True, 1, 1); lo = set(col.objects) - old; f284(1711, 1, 1, 1, 1, 1, 1, 1, 1, True, 1); PAIR[col.name] = (lo, set(col.objects) - lo - old)
NF = 60
for q in range(NF + 1): globals()[f"uT{q:02d}"] = lambda q=q: timeline(q / NF)
def shell(z):                                        # 装飾の無い胴。前の板だけ付ける
    bay(40, z); box("Deck", (0, 20, z + 238), (560, 420, 26), D, 8); box("Pelvis", (0, 30, z - 254), (460, 330, 76), D, 14)
    face("Front plate", [(-200, z - 205), (200, z - 205), (240, z - 120), (240, z + 215), (-240, z + 215), (-240, z - 120)], -235, -182, A, 14)
    for j in sides: box("Side armor", (j * 262, 40, z + 10), (52, 370, 400), A, 16); FLEET or box("Door", (j * 262, 325, z), (36, 200, 350), A, 10); [box("Vent", (j * 291, 40 + 50 * t, z - 110), (8, 24, 100), D, 2) for t in (0, 1, 2)]
def rider():                                         # 二輪脚。前後に輪を並べて倒れないようにする
    for j in sides:
        cyl("Hip", (j * 190, 30, 610), 84, 190, D, Y, 8); bar("Thigh", (j * 190, 30, 610), (j * 235, 30, 430), 170, A, 190); cyl("Knee", (j * 240, 30, 410), 80, 230, D, X, 8); [cyl("Knee cap", (j * 240 + t * 118, 30, 410), 40, 10, B, X, 3) for t in sides]
        box("Fork", (j * 240, 30, 300), (190, 230, 150), A, 24); box("Bogie", (j * 240, 30, 200), (90, 520, 90), D, 16)
        for y in (-200, 260): cyl("Axle", (j * 240, y, 140), 30, 270, G, X, 3); [(cyl("Wheel", (j * 240 + t * 88, y, 140), 140, 84, D, X, 18), cyl("Hub", (j * 240 + t * 133, y, 140), 78, 12, G, X, 4), cyl("Cap", (j * 240 + t * 141, y, 140), 30, 10, B, X)) for t in sides]; side("Hanger", [(y - 45, 125), (y + 45, 125), (y + 30, 220), (y - 30, 220)], j * 240 - 40, j * 240 + 40, D, 6)
def u74(kind):                                       # 二本の独立した角柱。表と裏の窓は、いつも反対の値
    rider(); shell(900); cyl("Neck", (0, 0, 1202), 92, 128); ahead(1390, -10, 360, 260, 91); [box("Clock slot", (j * 95, -240, 930), (36, 16, 210), P, 5) for j in sides]
    for j in sides:
        on = j > 0; X0 = j * 570
        cyl("Shoulder", (j * 370, 40, 1040), 96, 180, D, X, 10); ring("Shoulder ring", (j * 430, 40, 1040), 98, 10, P, X)
        lo_, hi_ = (640, 1810) if kind == "blade" else (900, 1810); zc = (lo_ + hi_) / 2; box("Column", (X0, 40, zc), (250, 330, hi_ - lo_), A, 24); box("Column cap", (X0, 40, hi_ - 24), (262, 342, 36), D, 8)
        w0 = 1400 if kind == "blade" else 1130
        for y, lit in ((-128, on), (208, not on)): t = -1 if y < 0 else 1; box("Window bed", (X0, y, w0), (170, 14, 380), D, 6); flop(int(j > 0) * 2 + (0 if lit else 1), lambda: box("Window", (X0, y + t * 10, w0 + (90 if lit else -90)), (130, 14, 160), T if lit else P, 6))
        for z, up_ in ((hi_ - 110, 1), (lo_ + 110, -1)): side("Set claw", [(-120, z - 40), (-120, z + 40), (-235, z + up_ * 70), (-215, z + up_ * 5)], X0 + j * 40, X0 + j * 80, B, 5)
        if kind == "blade":
            box("Blade root", (X0, -160, 800), (100, 90, 210), D, 10); slash(int(j > 0), (0, -160, 800), lambda: blade(X0, 895, -200, -800, 200, -1, 56)); box("Column foot", (X0, 40, 620), (200, 270, 60), D, 12)
        else:
            cyl("Collar", (X0, -140, 1600), 112, 70, D, Y, 8); gun(X0, 1600, -170, -640, 78); cyl("Breech cap", (X0, 212, 1600), 90, 24, D, Y); cyl("Elbow", (X0, 20, 870), 74, 170, D, X, 8); box("Forearm", (X0, -80, 790), (150, 330, 130), A, 20); [side("Grip", [(-240, 790 + t * 20), (-240, 790 + t * 60), (-370, 790 + t * 70), (-400, 790 + t * 18)], X0 - 34, X0 + 34, G, 6) for t in sides]
def u74P(): u74("blade")
def u74Q(): u74("gun")
def u109(kind):                                      # 112 と同じ四脚。左右に、大小の顎を一組ずつ
    for x in sides:
        for y in sides: cyl("Hip", (x * 270, 40 + y * 130, 590), 80, 170, D, Y, 8); bar("Thigh", (x * 270, 40 + y * 150, 590), (x * 440, 40 + y * 290, 560), 130, D, 150); cyl("Knee", (x * 450, 40 + y * 300, 555), 92, 190, D, Y, 10); [cyl("Knee cap", (x * 450, 40 + y * 300 + t * 98, 555), 42, 10, G, Y, 3) for t in sides]; bar("Shin", (x * 455, 40 + y * 305, 540), (x * 525, 40 + y * 345, 90), 170, A, 200); box("Sole", (x * 532, 36 + y * 350, 35), (200, 260, 70), D, 12); line("J mark" if y < 0 else "K mark", [(x * 474, 40 + y * 414, 430), (x * 512, 40 + y * 440, 170)], 9, B if y < 0 else P)
    bay(40, 800); box("Deck", (0, 30, 1040), (520, 420, 28), G, 8); box("Pelvis", (0, 30, 570), (460, 380, 70), D, 14); face("Front plate", [(-230, 610), (230, 610), (250, 1010), (-250, 1010)], -235, -185, A, 14)
    cyl("Neck", (0, -290, 790), 80, 120, D, Y, 8); ahead(790, -455, 350, 220, 0)
    for j in sides:
        X0 = j * 430; box("Shoulder box", (j * 345, 60, 900), (210, 360, 240), A, 26); box("Shoulder mount", (j * 285, 60, 930), (70, 300, 200), D, 8); FLEET or [box("Vent", (j * 452, 60, 860 + 40 * t), (8, 180, 14), D, 2) for t in range(3)]
        if kind == "arch":
            X0 = j * 480; cyl("Arm base", (j * 440, 130, 960), 96, 200, D, X, 8); bar("Post", (X0, 130, 960), (X0, 230, 1500), 150, D, 170); cyl("Elbow", (X0, 230, 1505), 105, 220, D, X, 10); cyl("Elbow cap", (X0 + j * 114, 230, 1505), 60, 12, G, X, 3); bar("Upper", (X0, 180, 1500), (X0, -230, 1380), 160, A, 170); cyl("Wrist", (X0, -270, 1365), 105, 230, D, X, 10); ring("Clock ring", (X0, -270, 1365), 107, 9, P, X); [bar("Rod", (X0 + t * 98, 150, 1090), (X0 + t * 98, 20, 1420), 34, G) for t in sides]
            side("Upper jaw", [(-290, 1460), (-300, 1350), (-620, 1250), (-900, 1130), (-880, 1200), (-640, 1380)], X0 - 80, X0 + 80, A, 16); side("Lower jaw", [(-290, 1270), (-220, 1200), (-560, 960), (-640, 1000), (-560, 1080)], X0 - 60, X0 + 60, G, 12)
            [side("Tooth", [(-560 - 85 * q, 1262 - 32 * q), (-620 - 85 * q, 1238 - 32 * q), (-585 - 85 * q, 1170 - 32 * q)], X0 - 22, X0 + 22, D, 2) for q in range(3)]; line("J line", [(X0 + j * 82, -320, 1420), (X0 + j * 82, -640, 1325), (X0 + j * 82, -850, 1185)], 10, B); ring("Invert ring", (X0, -620, 955), 42, 15, T, X)
        elif kind == "jaw":
            X0 = j * 555; cyl("Jaw axle", (j * 520, 20, 960), 110, 250, D, X, 10); ring("Clock ring", (j * 648, 20, 960), 80, 10, P, X)
            side("Upper jaw", [(60, 1060), (-90, 1095), (-330, 1290), (-500, 1590), (-430, 1610), (-150, 1420)], X0 - 85, X0 + 85, A, 16); side("Lower jaw", [(40, 860), (-110, 900), (-480, 850), (-830, 880), (-800, 800), (-420, 720), (-60, 760)], X0 - 70, X0 + 70, G, 12)
            [side("Tooth", [(-190 - 62 * q, 1127 + 72 * q), (-228 - 62 * q, 1171 + 72 * q), (-262 - 62 * q, 1112 + 72 * q)], X0 - 22, X0 + 22, D, 2) for q in range(3)]; line("J line", [(X0 + j * 87, 20, 1100), (X0 + j * 87, -170, 1330), (X0 + j * 87, -440, 1590)], 10, B); ring("Invert ring", (X0, -850, 850), 42, 15, T, X); cyl("Collar", (X0, -120, 1000), 76, 90, D, Y, 6); gun(X0, 1000, -150, -540, 50)
def u109R():                                         # A案の高い腕の先を、奥から砲を撃つワニの口にする
    u109("croc")
    for j in sides:
        X0, y, z = j * 480, -270, 1330; cyl("Arm base", (j * 440, 130, 960), 96, 200, D, X, 8); bar("Post", (X0, 130, 960), (X0, 230, 1500), 150, D, 170); cyl("Elbow", (X0, 230, 1505), 105, 220, D, X, 10); cyl("Elbow cap", (X0 + j * 114, 230, 1505), 60, 12, G, X, 3)
        bar("Upper", (X0, 180, 1500), (X0, -230, 1350), 160, A, 170); [bar("Rod", (X0 + t * 98, 150, 1090), (X0 + t * 98, 20, 1390), 34, G) for t in sides]
        cyl("Jaw axle", (X0, y, z), 112, 236, D, X, 10); [cyl("Jaw axle cap", (X0 + t * 122, y, z), 66, 12, G, X, 3) for t in sides]; ring("Clock ring", (X0 + j * 130, y, z), 84, 10, P, X)
        jw = lambda fn: gape(int(j > 0), (0, y, z), fn); up_, lo_ = 160, 202                          # 上顎は20度、下顎は22度開く。砲はその間から出る
        jw(lambda: spin(X0, y, z, up_, [(-30, -128), (190, -124), (420, -84), (545, -96), (625, -62), (640, -8), (560, 10), (190, 10), (120, -62), (-30, -62)], -86, 86, A, 12))
        spin(X0, y, z, lo_, [(-30, 62), (120, 62), (190, -4), (590, -4), (612, 40), (560, 62), (240, 100), (-30, 112)], -74, 74, G, 10)
        for u in (370, 432, 494, 556):
            for t in sides: jw(lambda: spin(X0 + t * 62, y, z, up_, [(u - 25, 6), (u, 62), (u + 25, 6)], -9, 9, D, 2)); spin(X0 + t * 50, y, z, lo_, [(u - 9, -2), (u + 16, -54), (u + 41, -2)], -9, 9, D, 2)
        [jw(lambda: spin(X0, y, z, up_, [(u - 34, -112), (u + 6, -160 + 8 * q), (u + 34, -112)], -26, 26, D, 4)) for q, u in enumerate((150, 235, 320))]   # 背の鱗板
        P2 = lambda a, u, v: (y + u * cos(radians(a)) - v * sin(radians(a)), z + u * sin(radians(a)) + v * cos(radians(a)))
        jw(lambda: line("J line", [(X0 + j * 90, *P2(up_, u, v)) for u, v in ((150, -60), (420, -36), (590, -40))], 10, B)); ring("Invert ring", (X0, *P2(lo_, 628, 30)), 40, 14, T, X)
        [bar("Jaw piston", (X0 + t * 100, -120, 1300), (X0 + t * 88, *P2(lo_, 215, 74)), 30, G) for t in sides]
        fire(int(j > 0), 2, lambda: gun(X0, z, y - 60, y - 345, 50))
def u109P(): u109("arch")
def u109Q(): u109("jaw")
def tube(x, z, y0, y1, w, slide):                    # 角筒。上の溝の摺動棒が、残り時間を示す
    box("Tube", (x, (y0 + y1) / 2, z), (w, y0 - y1, w), A, 20); box("Tube cap", (x, y0 + 12, z), (w * .86, 34, w * .86), D, 8); box("Tube collar", (x, y1 + 20, z), (w + 22, 60, w + 22), D, 10); box("Slot", (x, (y0 + y1) / 2, z + w / 2), (40, (y0 - y1) * .72, 12), D, 3); remain(int(x > 0), (y0 - y1) * .72 - 90, lambda: box("Slider", (x, slide, z + w / 2 + 1), (62, 60, 16), T, 4))
    fire(int(x > 0), 2, lambda: (cyl("Bolt", (x, y1 - 70, z), w * .27, 160, G, Y, 5), cyl("Muzzle", (x, y1 - 150, z), w * .36, 70, A, Y, 8), cyl("Bore", (x, y1 - 187, z), w * .24, 8, D, Y), ring("Out", (x, y1 - 188, z), w * .29, 7, P, Y)))
def u221(kind):                                      # 平足の二脚。背の砲台に、長短二つの筒
    for j in sides: cyl("Hip", (j * 170, 30, 610), 82, 180, D, Y, 8); bar("Thigh", (j * 170, 30, 610), (j * 215, 30, 420), 160, D, 180); cyl("Knee", (j * 218, 30, 405), 84, 220, D, X, 8); [cyl("Knee cap", (j * 218 + t * 113, 30, 405), 42, 10, B, X, 3) for t in sides]; box("Shin", (j * 222, 30, 260), (230, 250, 260), A, 28); box("Boot", (j * 232, -20, 95), (300, 460, 90), A, 20); box("Sole", (j * 232, -20, 28), (312, 474, 56), D, 10)
    shell(900); cyl("Neck", (0, -20, 1205), 92, 130); ahead(1390, -30, 350, 250, 96); box("Pulse bed", (0, -240, 930), (260, 14, 190), D, 6); line("Pulse", [(-100, -252, 880), (-45, -252, 880), (-45, -252, 985), (45, -252, 985), (45, -252, 880), (100, -252, 880)], 10, T)
    if kind == "side":
        for j, z, y0, y1, w, sl in ((1, 1684, 420, -420, 230, 250), (-1, 1420, 330, -150, 230, -40)):
            X0 = j * 430; cyl("Shoulder", (j * 345, 40, 1040), 96, 130, D, X, 8); box("Turret base", (X0, 40, 1060), (170, 280, 220), A, 22); bar("Mast", (X0, 40, 1150), (X0, 40, z - 110), 130, D, 190); cyl("Swivel", (X0, 40, 1182), 105, 34, B, Z, 5); tube(X0, z, y0, y1, w, sl)
            cyl("Time coil", (X0 + j * 134, 90, z), 62, 46, P, X, 6); cyl("Time cap", (X0 + j * 160, 90, z), 34, 12, B, X); line("Trigger", [(X0 - 60, -108, 1080), (X0 - 60, -112, 1000), (X0 + 60, -112, 1000), (X0 + 60, -108, 1080)], 9, B)
    else:
        for j in sides: box("Turret base", (j * 345, 90, 1060), (120, 260, 220), A, 20); bar("Mast", (j * 345, 110, 1150), (j * 250, 330, 1560), 90, D, 140); box("Shoulder guard", (j * 440, 30, 1070), (90, 330, 260), A, 22); line("Trigger", [(j * 488, -80, 1160), (j * 488, -80, 1000), (j * 488, 60, 1000)], 9, B)
        cyl("Swivel", (0, 330, 1597), 190, 28, D, Z, 5); ring("Swivel ring", (0, 330, 1597), 192, 9, B, Z); box("Turret beam", (0, 330, 1565), (560, 170, 50), D, 10)
        tube(150, 1699, 480, -560, 200, 300); tube(-120, 1699, 420, -120, 200, 300 if FLEET else -20); [(cyl("Time coil", (x, 330, 1700), 62, 46, P, X, 6), cyl("Time cap", (x + t * 26, 330, 1700), 34, 12, B, X)) for x, t in ((272, 1), (-243, -1))]
def u221P(): u221("side")
def u221Q(): u221("top")
def u283(kind):                                      # 82 の二脚と太い裾。胸の四窓は下から上へ桁上げ
    for j in sides: cyl("Hip", (j * 150, 30, 620), 80, 170, D, Y, 8); face("Leg", [(j * 60, 560), (j * 235, 560), (j * 330, 110), (j * 40, 110)][::j], -110, 170, A, 20); cyl("Leg ring", (j * 150, 30, 575), 110, 26, B, Z, 4); box("Sole", (j * 185, 10, 55), (310, 380, 110), D, 16); [line("Input", [(j * (110 + 28 * q), -118, 500), (j * (110 + 28 * q) + j * 18 * (q + 1), -118, 170)], 9, B if j > 0 else P) for q in range(4)]
    shell(900); cyl("Neck", (0, 0, 1190), 95, 100); ahead(1382, -10, 390, 296, 11); box("Sum bed", (0, -240, 930), (300, 14, 300), D, 6)
    for q in range(4): box("Sum", (0, -252, 822 + 72 * q), (200, 22, 44), T if q in (0, 3) else A, 6)
    box("Carry in", (0, -252, 768), (60, 22, 26), B, 5)
    for q in range(3): t = 1 if q % 2 else -1; line("Carry", [(t * 104, -262, 822 + 72 * q), (t * 134, -262, 822 + 72 * q), (t * 134, -262, 894 + 72 * q), (t * 104, -262, 894 + 72 * q)], 8, B)
    for j in sides:
        cyl("Shoulder", (j * 335, 20, 1040), 84, 110, D, X, 10); box("Upper arm", (j * 430, 20, 1052), (150, 210, 186), A, 28); cyl("Elbow", (j * 430, 20, 850), 68, 170, D, X, 8); box("Skirt", (j * 90, -190, 590), (120, 40, 150), A, 12); cyl("Skirt hinge", (j * 90, -152, 640), 26, 110, D, X, 4); box("Skirt light", (j * 90, -213, 590), (40, 10, 90), T, 4)
        for q in range(2): box("Stack", (j * (420 + 34 * q), 20, 1165 + 62 * q), (220 + 68 * q, 250, 40), A, 12); box("Stack post", (j * 400, 20, 1175), (60, 80, 80), D, 6)
        if kind == "blade": box("Forearm", (j * 430, -90, 840), (160, 300, 170), A, 20); box("Blade root", (j * 545, -110, 850), (70, 200, 150), D, 8); blade(j * 550, 925, -190, -820, 180, -1, 50); [bar("Finger", (j * 430 + t * 44, -235, 830), (j * 430 + t * 30, -330, 820), 44, D) for t in sides]
        else:
            box("Forearm", (j * 440, -90, 840), (230, 320, 230), A, 22); [fire(((a > 0) + 2 * (b > 0)) * 2 + (j > 0), 9, lambda: gun(j * 440 + a * 52, 840 + b * 52, -245, -480, 33)) for a in sides for b in sides]; ring("Sum ring", (j * 440, -254, 840), 104, 8, B if j > 0 else P, Y)
    if kind == "gun": box("Carry mount", (400, 60, 1290), (110, 200, 110), D, 10); box("Carry breech", (400, 90, 1400), (190, 380, 170), A, 18); fire(8, 9, lambda: gun(400, 1400, -92, -560, 60)); line("Carry out", [(300, 120, 1130), (300, 200, 1130), (300, 200, 1400)], 10, B)
def u283P(): u283("blade")
def u283Q(): u283("gun")

# --- 第4組：04・10・32・132・521
def limb(h, k, f, w=130, r_=84, m=A):                # 股 h・膝 k・足首 f を結ぶ脚
    dx, dy = k[0] - h[0], k[1] - h[1]; L = max((dx * dx + dy * dy) ** .5, 1); ax = V((-dy / L, dx / L, 0))
    cyl("Hip", h, r_, w + 50, D, tuple(ax), 8); bar("Thigh", h, k, w, D, w + 20); cyl("Knee", k, r_, w + 60, D, tuple(ax), 9); [cyl("Knee cap", tuple(V(k) + ax * t * (w / 2 + 34)), r_ * .5, 12, B, tuple(ax), 3) for t in sides]; bar("Shin", (k[0], k[1], k[2] - 20), f, w + 10, m, w + 30)
def spin(x, y, z, a, pts, x0, x1, m=G, b=5):         # YZ の形を (y, z) を軸に a 度まわして置く
    c, q = cos(radians(a)), sin(radians(a)); side("Hook blade", [(y + u * c - v * q, z + u * q + v * c) for u, v in pts], x + x0, x + x1, m, b)
FANG = [(0, -46), (0, 46), (190, 92), (350, 62), (470, -20), (540, -150), (420, -62), (300, -14), (150, -22)]
def u04(kind):                                       # 六脚。前後は斜め、中だけ真横
    shell(720); face("Fore", [(-200, 520), (200, 520), (230, 900), (-230, 900)], -330, -230, A, 16); cyl("Neck", (0, -350, 720), 80, 80, D, Y, 8); ahead(700, -480, 350, 210, 0)
    for j in sides:
        for q, (hy, ky, fy, kx, fx) in enumerate(((-200, -400, -560, 470, 560), (40, 40, 40, 560, 680), (270, 470, 640, 470, 560))):
            h, k, f = (j * 300, hy, 560), (j * kx, ky, 640), (j * fx, fy, 120); limb(h, k, f, 100, 70); cyl("Ankle", (f[0], f[1], 105), 62, 60, D, Z, 6); ring("Bubble", (f[0], f[1], 105), 84, 14, T, Z); box("Sole", (f[0], f[1], 38), (200, 220, 76), D, 12)
            if kind == "blade":                      # 刃は膝の外の独立した軸で半回転する
                X0 = j * (kx + 240); cyl("Flip axle", (X0 - j * 80, ky, 690), 60, 210, D, X, 6); ring("Flip ring", (X0 + j * 30, ky, 690), 62, 10, T, X); a = (118, 90, 62)[q]
                spin(X0, ky, 690, a, [(30, -70), (30, 70), (430, 92), (620, 0), (430, -40)], -14, 14); line("Heat", [(X0 + j * 16, ky + 90 * cos(radians(a)), 690 + 90 * sin(radians(a))), (X0 + j * 16, ky + 520 * cos(radians(a)), 690 + 520 * sin(radians(a)))], 9, B)
    if kind == "gun":                                # 三門が前、三門が後ろ。一門ずつ独立して向きを返す
        box("Gun spine", (0, 40, 1010), (980, 200, 90), D, 16)
        for q in range(6):
            x = -450 + 180 * q; t = -1 if q % 2 else 1; cyl("Flip axle", (x, 40, 1080), 74, 60, D, Z, 5); box("Breech", (x, 40 + t * 20, 1190), (140, 330, 170), A, 18)
            gun(x, 1190, -100, -560, 50) if t > 0 else moved(lambda: gun(-x, 1190, -180, -640, 50), M.Rotation(radians(180), 4, "Z")); ring("Bubble", (x, 40 - t * 168 + t * 20, 1190), 48, 12, T, Y); box("Flip mark", (x, 40, 1290), (50, 180, 40), P if t > 0 else B, 5)
def u04P(): u04("blade")
def u04Q(): u04("gun")
def u10(kind):                                       # 巻き戻る三本の筋の三脚。肩二つと頭越しの一つで三組
    def leg():
        P_ = [(385 + 300 * cos(radians(a)), 335 + 300 * sin(radians(a))) for a in range(115, -81, -15)] + [(385 + 175 * cos(radians(a)), 335 + 175 * sin(radians(a))) for a in range(-80, 116, 15)]
        cyl("Hip", (270, 0, 560), 92, 210, D, Y, 8); face("Curl leg", P_, -85, 85, A, 16); box("Sole", (440, 0, 35), (270, 230, 70), D, 14)
        [line("Input", [(385 + 306 * cos(radians(a)), t * 50, 335 + 306 * sin(radians(a))) for a in range(95, -61, -15)], 10, B) for t in (-1, 0, 1)]
    [turn(d, leg) for d in (-150, -30, 90)]; shell(845)
    for j in sides: face("V wing", [(j * 215, 640), (j * 290, 640), (j * 480, 1040), (j * 400, 1120), (j * 215, 1060)][::j], -190, 210, A, 20)
    face("V notch", [(-46, 1010), (46, 1010), (0, 800)], -250, -236, D, 4); cyl("Neck", (0, -10, 1125), 90, 90); ahead(1280, -20, 340, 220, 41) if kind == "hook" else ahead(1192, -20, 340, 190, 0)
    for x, y, z in ((-560, 0, 1090), (560, 0, 1090), (0, 250, 1200)):
        if x: s_ = 1 if x > 0 else -1; cyl("Shoulder", (s_ * 460, y, z), 92, 100, D, X, 8)
        else: [bar("Mast", (t * 170, 180, 1080), (t * 120, 250, 1200), 80, D, 110) for t in sides]
        cyl("Flip axle", (x, y, z), 80, 220, D, X, 6); [ring("Bubble", (x + t * 112, y, z), 60, 12, T, X) for t in sides]
        if kind == "hook":
            for q in range(3): spin(x, y, z, (168 if x else 60) + 22 * (q - 1), [(u * .78, v * .9) for u, v in FANG] if x else [(u * .42, v * .8) for u, v in FANG], -16 + 62 * (q - 1), 16 + 62 * (q - 1))
        else:
            zz = z + (0 if x else 152); box("Breech", (x, y + 10, zz), (250, 280, 230 if x else 150), A, 24); r0 = 58 if x else 0
            for q in range(3): a = radians(90 + 120 * q); gx, gz = (x + r0 * cos(a), zz + r0 * sin(a)) if x else (x + 84 * (q - 1), zz); gun(gx, gz, y - 130, y - (560 if x else 470), 38 if x else 30)
            ring("One output", (x, y - 330, zz), 104, 9, T, Y) if x else box("One output", (x, y - 330, zz + 40), (250, 26, 16), T, 4)
def u10P(): u10("hook")
def u10Q(): u10("gun")
def petal(sx, sy, z0, z1):                           # 外へ反る盾。四隅で同じ形
    def one():
        for a, b, c, d in ((430, 560, 0, .42), (560, 640, .42, .78), (640, 640, .78, 1)): bar("Petal", (a, 0, z0 + (z1 - z0) * c), (b + 1, 0, z0 + (z1 - z0) * d), 34, A, 420 - 130 * d)
        [line("Input", [(452 + 0, t * 90, z0 + 10), (584, t * 60, z0 + (z1 - z0) * .42), (664, 0, z0 + (z1 - z0) * .76)], 12, B) for t in sides]; box("Or edge", (642, 0, z1 - 10), (44, 270, 30), T, 6)
    turn(degrees(atan2(sy * 400, sx * 480)), one)
def u32(kind):                                       # 弓の肩が四輪を覆う。二つの筋が合わさって一つになる
    shell(690); [box("Cross beam", (0, y, 446), (900, 120, 90), D, 14) for y in (-300, 330)]; box("Beam mount", (0, -238, 470), (320, 36, 70), D, 6)
    for x in sides:
        for y in (-300, 330):
            cyl("Axle", (x * 520, y, 180), 40, 190, D, X, 4); cyl("Wheel", (x * 530, y, 180), 180, 150, D, X, 24); cyl("Hub", (x * 609, y, 180), 100, 14, G, X, 4); cyl("Cap", (x * 618, y, 180), 38, 12, B, X); bar("Fork", (x * 420, y, 470), (x * 420, y, 180), 70, D, 130)
            P_ = [(x * (250 + 400 * sin(radians(a))), 330 + 400 * cos(radians(a))) for a in range(0, 91, 15)] + [(x * (250 + 340 * sin(radians(a))), 330 + 330 * cos(radians(a))) for a in range(90, -1, -15)]; face("Arch", P_, y - 110, y + 110, A, 14)
            [line("Input", [(x * (250 + 404 * sin(radians(a))), y + t * (70 - a * .7), 330 + 404 * cos(radians(a))) for a in range(5, 86, 10)], 11, B) for t in sides]
    if kind == "petal":
        cyl("Neck", (0, -20, 985), 90, 100); ahead(1130, -30, 370, 220, 0); [petal(x, y, 700, 1444) for x in sides for y in sides]
        for x in sides:
            for y in sides: bar("Petal arm", (x * 300, y * 180 + 30, 720), (x * 350, y * 290, 760), 100, D, 120)
    else:
        cyl("Neck", (0, -20, 1000), 90, 130); ahead(1190, -30, 370, 260, 0)
        for x in sides:
            for y, z in ((-220, 1030), (260, 1372)):
                X0 = x * 480; box("Mount", (X0, y, 700), (170, 170, 200), D, 16); bar("Mast", (X0, y, 760), (X0, y, z), 110, D, 130); box("Merge", (X0, y - 60, z), (200, 170, 150), A, 24); fire((x > 0) + 2 * (y > 0), 4, lambda: gun(X0, z, y - 130, y - 520, 62))
                [(cyl("Feed", (X0 + t * 78, y + 90, z), 58, 210, A, Y, 12), ring("Feed lip", (X0 + t * 78, y + 196, z), 46, 10, B, Y), cyl("Feed bore", (X0 + t * 78, y + 196, z), 40, 8, D, Y)) for t in sides]
def u32P(): u32("petal")
def u32Q(): u32("gun")
def pile_tip(x, dy, z): moved(lambda: solid(cone_bm(), "Pile tip", (0, 0, 0), G, 2), M.Translation(V((x, -604 + dy, z))) @ M.Rotation(radians(90), 4, "X"))
def cone_bm(): bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=44, radius2=2, depth=170); return bm
def u132(kind):                                      # 低い四脚。膝が二段で、戻りの段が違う
    shell(690); cyl("Neck", (0, -300, 700), 80, 130, D, Y, 8); ahead(700, -470, 370, 210, 0)
    for x in sides:
        for y in sides:
            h, k = (x * 290, 40 + y * 200, 560), (x * 500, 40 + y * 370, 600); limb(h, k, (x * 520, 40 + y * 390, 330), 130, 84); cyl("Low knee", (x * 520, 40 + y * 390, 320), 76, 210, D, X, 8); bar("Low shin", (x * 520, 40 + y * 390, 310), (x * 520, 40 + y * 400, 90), 130, D, 150); face("Sole", [(x * 420, 0), (x * 620, 0), (x * 580, 120), (x * 460, 120)][::x], 40 + y * 400 - 130, 40 + y * 400 + 130, D, 14)
            box("High step", (x * 588, 40 + y * 385, 520), (34, 90, 40), B, 5); box("Low step", (x * 588, 40 + y * 385, 400), (34, 90, 40), P, 5)
    if kind == "shield":
        for x in sides:
            for y in sides:
                Y0 = 40 + y * 290; cyl("Fold axle", (x * 430, Y0, 850), 66, 420, D, Y, 6); bar("Fold arm", (x * 250, 40 + y * 120, 800), (x * 430, Y0 - y * 60, 850), 90, D, 110)
                bar("Low plate", (x * 440, Y0, 860), (x * 640, Y0, 1080), 46, A, 390); cyl("Fold hinge", (x * 645, Y0, 1085), 44, 400, D, Y, 5); bar("High plate", (x * 645, Y0, 1090), (x * 560, Y0, 1300), 46, A, 390)
                [line("Input", [(x * 470, Y0 + t * 90, 836), (x * 672, Y0 + t * 90, 1062)], 11, B) for t in sides]; ring("Bubble", (x * 648, Y0 + y * 206, 1085), 34, 10, T, Y); box("Step cam", (x * 560, Y0, 940), (60, 90, 60), P, 6)
    else:
        for x in sides:
            box("Rack beam", (x * 316, 60, 830), (90, 220, 130), D, 10); box("Rack post", (x * 410, 60, 1040), (130, 300, 540), D, 16)
            for z, dy in ((900, 0), (1225, 150)):
                X0 = x * 560; box("Breech", (X0, 150 + dy, z), (190, 420, 190), A, 24); box("Rack arm", (x * 440, 60 + dy * .5, z), (60, 200, 110), D, 10)
                N_ = (x > 0) + 2 * (z > 1000); pile(N_, 80, lambda: (cyl("Pile one", (X0, -170 + dy, z), 66, 240, D, Y, 6), ring("High step", (X0, -285 + dy, z), 68, 10, B, Y)))
                pile(N_, 180, lambda: (cyl("Pile two", (X0, -400 + dy, z), 46, 240, G, Y, 5), ring("Low step", (X0, -515 + dy, z), 48, 10, P, Y), pile_tip(X0, dy, z))); ring("Bubble", (X0, 366 + dy, z), 46, 12, T, Y)
def u132P(): u132("shield")
def u132Q(): u132("pile")
def u521(kind):                                      # 八歯ずつの両腕が噛み合えば、中央の閂が動く
    for j in sides: cyl("Hip", (j * 170, 30, 540), 82, 180, D, Y, 8); bar("Thigh", (j * 170, 30, 540), (j * 225, 30, 370), 160, D, 180); cyl("Knee", (j * 228, 30, 360), 82, 220, D, X, 8); [cyl("Knee cap", (j * 228 + t * 113, 30, 360), 40, 10, B, X, 3) for t in sides]; box("Shin", (j * 235, 30, 230), (240, 260, 230), A, 28); box("Boot", (j * 245, -10, 90), (300, 430, 80), A, 18); box("Sole", (j * 245, -10, 28), (312, 444, 56), D, 10)
    shell(830)
    if kind == "jaw":
        cyl("Neck", (0, 0, 1110), 92, 90); ahead(1290, -10, 380, 270, 16); box("Bolt", (0, -260, 830), (60, 56, 380), T, 6); box("Enable", (0, -266, 1030), (120, 40, 30), P, 5); [box("Bolt guide", (0, -262, z), (150, 30, 40), D, 5) for z in (690, 970)]
        for j in sides:
            cyl("Shoulder", (j * 340, 20, 970), 90, 110, D, X, 10); box("Upper arm", (j * 450, 20, 940), (170, 230, 280), A, 28); cyl("Elbow", (j * 450, -20, 780), 76, 190, D, X, 8); bar("Forearm", (j * 450, -30, 780), (j * 450, -420, 780), 150, A, 190)
            box("Comb back", (j * 365, -690, 800), (120, 620, 330), A, 22); box("Comb rail", (j * 292, -690, 800), (30, 590, 270), D, 6)
            for q in range(8): y = -435 - 68 * q - (0 if j > 0 else 34); face("Comb tooth", [(j * 280, 690), (j * 280, 910), (j * 150, 860), (j * 95, 800), (j * 150, 740)][::j], y - 13, y + 13, G, 3); box("Bit", (j * 430, y, 940), (16, 40, 40), B if j > 0 else P, 3)
    else:
        cyl("Neck", (0, -30, 1088), 90, 30); ahead(1180, -40, 340, 164, 0)
        for j in sides:
            cyl("Shoulder", (j * 340, 20, 970), 90, 110, D, X, 10); box("Upper arm", (j * 450, 20, 940), (170, 230, 280), A, 28); cyl("Elbow", (j * 450, -20, 780), 76, 190, D, X, 8); bar("Forearm", (j * 450, -30, 780), (j * 420, -290, 780), 140, A, 170); box("Wrist", (j * 330, -330, 780), (320, 80, 190), A, 16)
            for q in range(8): z = 706 + 21 * q; box("Gear tooth", (j * (62 if (q % 2 == 0) == (j > 0) else 130), -330, z), (190, 60, 14), B if j > 0 else P, 2)
            bar("Mast", (j * 330, 150, 1040), (j * 200, 170, 1330), 100, D, 130); box("Vent fin", (j * 178, 260, 1350), (30, 260, 130), D, 5)
        box("Breech", (0, 190, 1356), (320, 480, 168), A, 28); gun(0, 1356, -30, -640, 66); box("Bolt", (0, -262, 1000), (60, 40, 180), T, 6); line("Match line", [(0, -262, 1080), (0, -190, 1090), (170, -190, 1110), (190, 0, 1240)], 12, T)
def u521P(): u521("jaw")
def u521Q(): u521("gun")

# --- 第4組の推敲（12:28）：04 は 05、10 は 11 の体つきへ寄せ、521 は腕を組んで噛み合わせる
def feather(root, a, L, j):                          # 05 と同じ木の葉形の刃。XZ 面に立ち、中央が厚く縁へ薄くなる。長い軸まわりに裏返る
    out = [(0, -34), (90, -84), (L * .66, -78), (L, 0), (L * .66, 78), (90, 84), (0, 34)]; inn = [(30, -18), (100, -54), (L * .64, -48), (L * .84, 0), (L * .64, 48), (100, 54), (30, 18)]
    c, q = cos(radians(a)), sin(radians(a)); W_ = lambda u, v: (root[0] + j * (u * c - v * q), root[2] + u * q + v * c); bm = bmesh.new(); N_ = len(out)
    r4 = [[bm.verts.new((*W_(u, v)[:1], root[1] + y, W_(u, v)[1])) for u, v in p] for p, y in ((inn, -17), (out, -3), (out, 3), (inn, 17))]
    bm.faces.new(r4[0]); bm.faces.new(r4[3][::-1]); [bm.faces.new((r4[k][i_], r4[k][(i_ + 1) % N_], r4[k + 1][(i_ + 1) % N_], r4[k + 1][i_])) for k in range(3) for i_ in range(N_)]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); solid(bm, "Blade", (0, 0, 0), G)
    sm = lambda f: [W_(L * .42 + (u - L * .42) * f, v * f) for u, v in inn]
    face("Blade face", sm(.94), root[1] - 24, root[1] - 14, A, 2); face("Blade back face", sm(.94), root[1] + 14, root[1] + 24, D, 2)   # 表は白、裏は紺。返ると色が入れ替わる
    line("Heat", [(W_(u, v)[0], root[1] - 27, W_(u, v)[1]) for u, v in ((120, -26), (L * .6, -24), (L * .74, 0), (L * .6, 24), (120, 26))], 7, B); line("Heat", [(W_(u, v)[0], root[1] + 27, W_(u, v)[1]) for u, v in ((120, -26), (L * .6, -24), (L * .74, 0), (L * .6, 24), (120, 26))], 7, P)
    ax = V((j * c, 0, q)); p_ = V(root); cyl("Flip axle", tuple(p_ - ax * 14), 40, 80, D, tuple(ax), 5); ring("Bubble", tuple(p_ + ax * 20), 44, 11, T, tuple(ax))
def u04R():                                          # 六脚はそのまま。胴・頭・刃の束を 05 に寄せる
    shell(720); box("Spine", (0, 50, 1002), (330, 470, 62), D, 22); [box("Spine rib", (0, -110 + 80 * q, 1036), (250, 26, 14), G, 4) for q in range(5)]
    box("Fore", (0, -290, 720), (420, 130, 330), G, 14); side("Head", [(-340, 560), (-340, 905), (-520, 890), (-640, 830), (-650, 700), (-600, 565)], -215, 215, A, 20); box("Visor", (0, -640, 775), (356, 36, 74), D, 10); cyl("Eye", (0, -662, 775), 26, 16, T, Y)
    side("Snout", [(-600, 575), (-600, 705), (-735, 672), (-752, 590)], -105, 105, A, 12); side("Brow", [(-360, 890), (-360, 925), (-540, 912), (-672, 846), (-672, 818), (-530, 880)], -226, 226, A, 8)
    for j in sides:
        box("Ear", (j * 228, -460, 745), (34, 170, 190), A, 12); [box("Groove", (j * 246, -460, 712 + 34 * q), (8, 110, 12), D, 2) for q in range(3)]; line("Antenna", [(j * 110, -430, 910), (j * 120, -430, 985), (j * 190, -400, 1010)], 9, G)
        for hy, ky, fy, kx, fx in ((-200, -400, -560, 470, 560), (40, 40, 40, 560, 680), (270, 470, 640, 470, 560)):
            h, k, f = (j * 300, hy, 560), (j * kx, ky, 640), (j * fx, fy, 120); limb(h, k, f, 100, 70); cyl("Ankle", (f[0], f[1], 105), 62, 60, D, Z, 6); ring("Bubble", (f[0], f[1], 105), 84, 14, T, Z); box("Sole", (f[0], f[1], 38), (200, 220, 76), D, 12)
        box("Fan mount", (j * 312, 235, 850), (70, 130, 250), D, 14); box("Fan hub", (j * 356, 235, 868), (56, 100, 350), G, 14)
        for q, (z, a, L) in enumerate(((1000, 41, 472), (872, 8, 500), (736, -29, 470))): flip(q + 3 * (j > 0), (j * 396, 235, z), (j * cos(radians(a)), 0, sin(radians(a))), lambda: feather((j * 396, 235, z), a, L, j))
TURN10 = [0]
def claw3(z, d0):                                    # +X へ向く三本爪の束。11 の三連砲と同じ場所・同じ大きさ
    cyl("Pod mount", (d0 - 130, 0, z), 84, 170, D, X, 8); cyl("Pod", (d0, 0, z), 138, 170, A, X, 22); cyl("Pod ring", (d0 + 92, 0, z), 128, 30, D, X, 6); ring("Bubble", (d0 + 112, 0, z), 84, 14, T, X); cyl("Pod eye", (d0 + 116, 0, z), 34, 30, G, X, 4); box("Pod sight", (d0 - 10, 0, z + 152), (110, 90, 52), D, 10); cyl("Eye", (d0 + 48, 0, z + 152), 15, 10, T, X)
    def one():
        cyl("Claw knuckle", (d0 + 112, 0, z + 96), 34, 78, D, Y, 5); x0 = d0 + 112
        pts, mid = [(x0, z + 66), (x0 - 6, z + 124), (x0 + 130, z + 164), (x0 + 250, z + 128), (x0 + 318, z + 30), (x0 + 226, z + 78), (x0 + 120, z + 96)], None
        face("Claw", pts, -19, 19, G, 9); line("Heat", [(x0 + 30, -21, z + 118), (x0 + 128, -21, z + 142), (x0 + 236, -21, z + 112)], 7, B); line("Heat", [(x0 + 30, 21, z + 118), (x0 + 128, 21, z + 142), (x0 + 236, 21, z + 112)], 7, B)
    for q in range(3): about((0, 0, z), 120 * q, lambda: grip(TURN10[0], q, (d0 + 112, 0, z + 96), one))
def u10R():                                          # 巻き脚の三脚はそのまま。兜の頭、旋回する腰、三方の武装を 11 に寄せる
    def leg():
        P_ = [(385 + 300 * cos(radians(a)), 300 + 265 * sin(radians(a))) for a in range(115, -81, -15)] + [(385 + 175 * cos(radians(a)), 300 + 150 * sin(radians(a))) for a in range(-80, 116, 15)]
        cyl("Hip", (270, 0, 500), 88, 210, D, Y, 8); face("Curl leg", P_, -85, 85, A, 16); box("Sole", (440, 0, 35), (270, 230, 70), D, 14)
        [line("Input", [(385 + 306 * cos(radians(a)), t * 50, 300 + 271 * sin(radians(a))) for a in range(95, -61, -15)], 10, B) for t in (-1, 0, 1)]
    [turn(d, leg) for d in (-150, -30, 90)]; z = 820
    bay(40, z); box("Deck", (0, 20, z + 238), (500, 420, 26), D, 8); cyl("Turntable", (0, 30, 560), 262, 104, G, Z, 10); ring("Turntable ring", (0, 30, 548), 264, 12, B, Z)
    face("Front plate", [(-150, z - 205), (150, z - 205), (240, z + 40), (240, z + 215), (-240, z + 215), (-240, z + 40)], -235, -182, A, 14); face("V notch", [(-60, z + 212), (60, z + 212), (0, z + 60)], -250, -230, D, 4)
    for j in sides: box("Side armor", (j * 262, 40, z + 10), (52, 370, 400), A, 16); FLEET or box("Door", (j * 262, 325, z), (36, 200, 350), A, 10); [box("Lamp", (j * 170, -238, z + 168 - 22 * q), (54, 12, 12), B, 2) for q in range(3)]
    H = 1072; cyl("Neck", (0, 0, H + 4), 150, 40); face("Helmet", [(-150, H + 20), (150, H + 20), (262, H + 170), (262, H + 235), (-262, H + 235), (-262, H + 170)], -240, 200, A, 18)
    side("Brow", [(230, H + 225), (-292, H + 225), (-292, H + 270), (-120, H + 352), (150, H + 352), (230, H + 290)], -285, 285, A, 22); face("Visor", [(-236, H + 214), (236, H + 214), (236, H + 172), (0, H + 112), (-236, H + 172)], -258, -226, D, 6); cyl("Eye", (0, -264, H + 160), 27, 16, T, Y)
    for j in sides: box("Ear", (j * 290, -20, H + 185), (50, 190, 130), A, 14); [box("Groove", (j * 317, -20, H + 165 + 34 * q), (8, 120, 14), D, 2) for q in range(2)]
    for q, (a, d0) in enumerate(((165, 440), (-90, 400), (15, 440))): TURN10[0] = q; turn(a, lambda: claw3(790, d0))
def legs521():
    for j in sides: cyl("Hip", (j * 170, 30, 540), 82, 180, D, Y, 8); bar("Thigh", (j * 170, 30, 540), (j * 225, 30, 370), 160, D, 180); cyl("Knee", (j * 228, 30, 360), 82, 220, D, X, 8); [cyl("Knee cap", (j * 228 + t * 113, 30, 360), 40, 10, B, X, 3) for t in sides]; box("Shin", (j * 235, 30, 230), (240, 260, 230), A, 28); box("Boot", (j * 245, -10, 90), (300, 430, 80), A, 18); box("Sole", (j * 245, -10, 28), (312, 444, 56), D, 10)
def u521R():                                         # 腕を組み、上下の大顎を胸の前で噛み合わせる。八対がそろうと閂が降りる
    legs521(); shell(830); cyl("Neck", (0, 0, 1110), 92, 90); ahead(1290, -10, 380, 270, 16)
    for j in sides:
        up_ = j > 0; zj = 962 if up_ else 660; t = -1 if up_ else 1
        cyl("Shoulder", (j * 340, 20, 970), 90, 110, D, X, 10); box("Upper arm", (j * 450, 20, 940), (170, 230, 280), A, 28); cyl("Elbow", (j * 450, -10, 790), 78, 190, D, X, 8)
        bar("Forearm", (j * 450, -20, 790), (j * 440, -330, zj), 150, A, 150); cyl("Wrist", (j * 402, -385, zj), 76, 110, D, X, 8); ring("Wrist ring", (j * 392, -385, zj), 60, 9, B if up_ else P, X)
        box("Jaw spine", (j * 40, -390, zj), (620, 150, 116), A, 26); box("Jaw rail", (j * 25, -390, zj + t * 62), (580, 120, 20), D, 4)
        for q in range(8):
            x = -238 + 68 * q + (17 if up_ else -17); face("Jaw tooth", [(x - 14, zj + t * 66), (x + 14, zj + t * 66), (x + 11, zj + t * 190), (x, zj + t * 214), (x - 11, zj + t * 190)][::-t], -446, -334, G, 3); box("Bit", (x, -468, zj), (40, 12, 40), B if up_ else P, 3)
    box("Bolt", (0, -492, 811), (44, 30, 420), T, 6); [box("Bolt guide", (0, -482, z), (110, 40, 30), D, 5) for z in (655, 967)]; box("Enable", (0, -500, 1034), (96, 34, 28), P, 5)
def holed(name, cx, cy, z, L, W, h, hx, hy, r, m, b=1):   # 閂の通る穴を抜いた歯。穴の中心で前後の二枚に分ける
    for t in sides:
        arc = [(hx - t * r * cos(radians(a)), hy + t * r * sin(radians(a))) for a in range(0, 181, 20)]; pts = [(cx - t * L / 2, hy)] + arc + [(cx + t * L / 2, hy), (cx + t * L / 2, cy + t * W / 2), (cx - t * L / 2, cy + t * W / 2)]
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z - h / 2)) for x, y in pts]); e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]; bmesh.ops.translate(bm, vec=(0, 0, h), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4]); solid(bm, name, (0, 0, 0), m, 0)
def fist521(shut=True):                              # 太く短い腕。肘の縦軸で拳を寄せ、八枚ずつの歯を互い違いに噛ませる
    legs521(); shell(830); cyl("Neck", (0, 0, 1110), 92, 90); ahead(1290, -10, 380, 270, 16); z = 800
    for j in sides:
        E_ = (j * 455, -20, z); F_ = (j * 176, -400, z)
        cyl("Shoulder", (j * 345, 20, 1000), 92, 110, D, X, 10); box("Upper arm", (j * 462, 20, 1012), (214, 280, 166), A, 34); box("Arm band", (j * 462, 20, 938), (222, 288, 22), D, 6); cyl("Elbow", (j * 455, -20, 806), 106, 246, D, Z, 10); cyl("Elbow cap", (j * 455, -20, 678), 60, 14, G, Z, 3)
        def arm():
            d_ = (V(F_) - V(E_)).normalized(); a_, w_ = V(E_) + d_ * 96, V(E_) + d_ * 330; R = M.Rotation(math.atan2(d_.y, d_.x), 4, "Z"); moved(lambda: box("Forearm", (0, 0, 0), ((w_ - a_).length, 206, 226), A, 30), M.Translation((a_ + w_) / 2) @ R); cyl("Wrist", tuple(w_ + d_ * 6), 96, 50, D, tuple(d_), 8); ring("Wrist ring", tuple(w_ + d_ * 26), 92, 10, B if j > 0 else P, tuple(d_))
            cx, cy, _ = F_; box("Fist", (cx + j * 6, cy, z), (190, 230, 284), A, 32); box("Knuckle", (cx - j * 92, cy, z), (30, 206, 262), D, 8)
            for q in range(8):
                zz = z - 112 + 30 * q + (7.5 if j > 0 else -7.5) + 3.5; holed("Fist tooth", cx - j * 169, cy, zz, 142, 176, 11, 0, -400, 23, G)
                box("Bit", (cx + j * 6 + (-36 if q % 2 else 36), cy - 118, z - 96 + 64 * (q // 2)), (44, 12, 36), B if j > 0 else P, 4)
        swing(j, E_, arm)
    bolt(lambda: (cyl("Bolt", (0, -400, z), 20, 400, T, Z, 4), box("Enable", (0, -400, z + 206), (96, 60, 28), P, 6))); bar("Bolt arm", (0, -210, 1040), (0, -362, 1040), 44, D, 26); ring("Bolt eye", (0, -400, 1040), 32, 9, D, Z)
def u521T(): fist521(True)
def u521U(): fist521(False)
def u521S(): u521("jaw")

# --- 第5組：72TS。白・銀灰を主に、桜色は裾の帯だけ。赤は出力と回る軸、金は入力。角は大きく丸める
GO = material("TS Gold bright", (.80, .47, .10), .75); K.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.86, .53, .57, 1)
def tsface(z, y, k): moved(lambda: faceJ(0), M.Translation(V((0, y, z))) @ M.Scale(k, 4))
def tsbody(z):                                       # 白物家電のような、丸い箱の胴
    bay(40, z); pill("TS deck", (0, 40, z + 252), (590, 520, 70), W, 110, 26); pill("TS base", (0, 40, z - 246), (590, 500, 66), K, 110, 24); pill("TS belt", (0, 40, z - 208), (598, 508, 14), S, 112, 4)
    plate("TS front", 0, -214, z, 520, 430, 64, W, 90, 24); plate("TS front band", 0, -218, z - 150, 526, 60, 66, K, 26, 12); [plate("TS front vent", 0, -250, z - 30 - 30 * q, 200, 12, 8, N, 6, 2) for q in range(3)]
    for j in sides: box("Side armor", (j * 266, 40, z + 10), (56, 390, 420), W, 24); FLEET or box("Door", (j * 262, 335, z), (38, 200, 350), W, 16)
def tsdone():                                        # 7274 の部品を使った所を 72TS の色へ直し、角を丸める
    m_ = {A: W, D: S, G: S, B: GO, P: RD, T: RD}
    for o in col.objects:
        q = o.data.materials[0] if o.data.materials else None; n_ = o.name.split(" ", 1)[1].split(".")[0]
        if n_ in ("Bore", "Track", "Wheel", "Bay front", "Feed bore"): o.data.materials[0] = N
        elif n_ in ("TS dial cap",): o.data.materials[0] = GO
        elif q in m_: o.data.materials[0] = m_[q]
        if q in (A, W) and o.type == "MESH" and o.modifiers.get("Chamfer") and not n_.startswith("TS"): soft(o, o.modifiers["Chamfer"].width * 1.5)
def crane(x, y, z, a, k=1.0):                        # 赤い軸で交わる二枚の刃。片方ずつ別の入力で動く
    H_ = [(-170, -30), (-170, 30), (0, 52), (300, 44), (500, 0), (0, -34)]
    for t in sides: spin(x, y, z, a + t * 17, [(u * k, v * t * k) for u, v in H_], t * 16 - 13, t * 16 + 13, S, 4); c, q = cos(radians(a + t * 17)), sin(radians(a + t * 17)); line("Input", [(x + t * 33, y - 150 * c * k, z - 150 * q * k), (x + t * 33, y + 330 * c * k, z + 330 * q * k)], 8, GO); box("Blade weight", (x + t * 16, y - 170 * c * k, z - 170 * q * k), (40, 60, 60), W, 14)
    cyl("TS pivot", (x, y, z), 58 * k, 110, RD, X, 9); [cyl("TS pivot cap", (x + t * 58, y, z), 26 * k, 10, GO, X, 3) for t in sides]
DT = False                                           # True で、調べた機構の描き込みを足す
def u4030(kind):                                     # 二本の管が交わる四脚。上にも同じ交わりを四つ
    def leg():
        cyl("Hip", (250, 0, 590), 80, 220, S, Y, 10); [cyl("Hip cover", (250, t * 114, 590), 62, 22, W, Y, 9) for t in sides]
        line("Scissor", [(240, -58, 600), (600, -58, 90)], 34, S); line("Scissor", [(610, 58, 600), (330, 58, 90)], 34, S); line("Tie", [(250, 58, 596), (610, 58, 596)], 28, S); cyl("Knee", (610, 30, 598), 48, 130, W, Y, 9)
        cyl("TS pivot", (448, 0, 302), 62, 210, RD, Y, 12); [cyl("TS pivot cap", (448, t * 110, 302), 28, 14, GO, Y, 4) for t in sides]; line("Input", [(258, -100, 580), (590, -100, 112)], 11, GO); line("Input", [(598, 100, 580), (338, 100, 112)], 11, GO)
        if DT:                                       # 偏心の円盤を回し、三つの刻みで脚の高さを選ぶ
            for t in sides:
                cyl("Crank disc", (466, t * 124, 302), 88, 16, W, Y, 5); [cyl("Crank stop", (466 + 66 * cos(radians(a)), t * 133, 302 + 66 * sin(radians(a))), 13, 8, GO if a == 90 else N, Y, 2) for a in (30, 90, 150)]; cyl("Crank hub", (448, t * 136, 302), 32, 14, RD, Y, 4); line("Crank pointer", [(448, t * 140, 302), (464, t * 140, 350)], 7, GO)
        pill("TS foot", (465, 0, 75), (450, 230, 90), W, 90, 32); pill("TS foot belt", (465, 0, 42), (458, 238, 14), S, 92, 4); pill("TS sole", (465, 0, 20), (464, 244, 40), N, 92, 12)
    [turn(a, leg) for a in (-128, -52, 52, 128)]; tsbody(850); pill("TS neck", (0, -40, 1146), (150, 150, 60), S, 72, 10); tsface(1272, -60, 2.0)
    for x in sides:
        if kind == "shear":
            for y, z, a in ((-150, 860, 184), (230, 1130, 168)): bar("Arm", (x * 280, y * .5 + 40, 900 if y < 0 else 960), (x * 480, y, z), 90, S, 110); cyl("Elbow", (x * 480, y, z), 70, 90, W, X, 12); crane(x * 580, y, z, a, .95)
        else:
            for y, z in ((-170, 1050), (240, 1300)):
                X0 = x * 470; pill("TS rail", (X0, y, 780), (214, 330, 60), W, 60, 20); bar("Arm", (x * 290, y * .6 + 20, 772), (X0, y, 772), 90, S, 96); h = z - 110 - 812
                N_ = (x > 0) + 2 * (y > 0); dz = LIFT(N_) * (50 if h > 200 else 25); a_ = degrees(math.asin((h - dz) / math.hypot(260, h)) - math.atan2(h, 260)); mid_ = (X0, y, 812 + h / 2)
                for t in sides: up(-dz / 2, lambda: about(mid_, a_, lambda: line("Scissor lift", [(X0 + t * 28, y - 130, 812), (X0 + t * 28, y + 130, 812 + h)], 22, S))); up(-dz / 2, lambda: about(mid_, -a_, lambda: line("Scissor lift", [(X0 + t * 74, y + 130, 812), (X0 + t * 74, y - 130, 812 + h)], 22, S)))
                dz0 = 55 if h > 200 else 32
                if DT:                               # 昇降台の左右の伸縮筒。上げ切ると首の金具が掛かり、ばねを介さず支える
                    for t in sides: [cyl("Lift tube", (X0 + t * 51, y + q * 146, 812 + h * .3), 21, h * .6, W, Z, 4) for q in sides]; [(up(-dz, lambda: cyl("Lift rod", (X0 + t * 51, y + q * 146, 812 + (h + dz0) / 2), 12, h - dz0, S, Z, 2)), cyl("Lift collar", (X0 + t * 51, y + q * 146, 812 + h * .6), 26, 16, GO, Z, 3)) for q in sides]
                up(-dz / 2, lambda: cyl("TS pivot", (X0, y, 812 + h / 2), 34, 206, RD, X, 6)); up(-dz, lambda: (pill("TS rail", (X0, y, z - 96), (208, 330, 40), S, 60, 12), pill("TS breech", (X0, y + 20, z), (190, 360, 160), W, 60, 30), pill("TS breech band", (X0, y + 20, z - 52), (196, 366, 34), K, 62, 10), fire(N_, 4, lambda: gun(X0, z, y - 150, y - 480, 54)), [line("Input", [(X0 + t * 98, y + 180, z - 27 if DT else z + 10), (X0 + t * 98, y - 120, z - 27 if DT else z + 10)], 9, GO) for t in sides]))
    tsdone()
def u4030P(): u4030("shear")
def u4030Q(): u4030("gun")
def u4052(kind):                                     # 上下の四つ葉が、同じ番号を一緒に選ぶ
    Z0 = 760; tsbody(Z0)
    for z in (470, 1062): cyl("Rotor", (0, 40, z), 215, 60, S, Z, 12); cyl("Rotor cap", (0, 40, z + (40 if z > 700 else -40)), 160, 30, W, Z, 10)
    for z in (470, 1062):
        for q in range(4):
            on = q == 0
            def leaf():
                bar("Leaf arm", (150, 0, z), (430, 0, z), 90, S, 46); pill("TS leaf", (470, 0, z), (230, 230, 64), W, 114, 22); cyl("Leaf seat", (470, 0, z + 36), 74, 14, GO if not on else RD, Z, 4)
                if kind == "blade":
                    L = 300 if on or FLEET else 130; bm = bmesh.new(); pts = [(520, -30), (602, -76), (560 + L * .55, -64), (580 + L, 0), (560 + L * .55, 64), (602, 76), (520, 30)]; tp = [bm.verts.new((x, y, z + (4 if 1 < i_ < 5 else 14))) for i_, (x, y) in enumerate(pts)]; bt = [bm.verts.new((x, y, z - (4 if 1 < i_ < 5 else 14))) for i_, (x, y) in enumerate(pts)]
                    bm.faces.new(tp); bm.faces.new(bt[::-1]); [bm.faces.new((bt[i_], bt[(i_ + 1) % 7], tp[(i_ + 1) % 7], tp[i_])) for i_ in range(7)]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); moved(lambda: solid(bm, "Blade", (0, 0, 0), S), M.Translation(V((-170 * (1 - EXT(q)) if FLEET else 0, 0, 0)))); FLEET or line("Heat", [(540, 0, z + 18), (560 + L * .8, 0, z + 8)], 9, GO)
                else:
                    L = 260 if on else 40; cyl("Barrel", (560 + L / 2, 0, z), 48, L + 60, S, X, 5); cyl("Muzzle", (610 + L, 0, z), 64, 80, W, X, 10); cyl("Bore", (652 + L, 0, z), 40, 8, N, X); ring("Out", (653 + L, 0, z), 52, 7, RD, X)
            moved(lambda: turn(-90 + 90 * q, leaf), M.Translation(V((0, 40, 0))))
    if DT:                                           # 上下の環状の軌道を玉で支え、一つの操作輪から二本の選択棒を動かす
        for z in (470, 1062):
            for t in sides: cyl("Race", (0, 40, z + t * 21), 233, 12, S, Z, 3)
            for a in range(0, 360, 15): ballm("Race ball", (224 * cos(radians(a)), 40 + 224 * sin(radians(a)), z), 15)
            box("Transfer shoe", (0, -268, z), (104, 60, 60), RD, 10); [box("Transfer rail", (t * 58, -285, z), (12, 120, 52), S, 3) for t in sides]
        cyl("Hand wheel hub", (0, -276, 872), 26, 62, RD, Y, 5); knob(lambda: (ring("Hand wheel", (0, -300, 872), 74, 10, GO, Y), [line("Hand wheel spoke", [(0, -300, 872), (74 * cos(radians(a)), -300, 872 + 74 * sin(radians(a)))], 6, S) for a in (90, 210, 330)]))
        for x in sides: line("Link arm", [(x * 18, -272, 872), (x * 170, -286, 872), (x * 312, -190, 872)], 13, S); cyl("Link clamp", (x * 312, -190, 872), 28, 40, W, Z, 6)
    for x in sides: line("Select rod", [(x * 150, -110, 462), (x * 312, -190, 462), (x * 312, -190, 1065), (x * 150, -110, 1065)], 16, GO); [cyl("Rod guide", (x * 312, -190, z), 30, 34, S, Z, 6) for z in (640, 900)]
    pill("TS hull", (0, 40, 390), (480, 480, 80), W, 200, 26); pill("TS hull band", (0, 40, 344), (486, 486, 26), K, 202, 8)
    def wheel_():
        for t in sides: line("Wishbone", [(200, t * 70, 390), (560, t * 104, 225)], 22, S); line("Wishbone", [(200, t * 70, 340), (560, t * 104, 150)], 22, S); box("Knuckle", (586, t * 104, 185), (80, 34, 130), S, 12)
        line("Damper tie", [(368, -85, 252), (368, 85, 252)], 16, S); line("Damper", [(222, 0, 392), (366, 0, 262)], 26, RD); line("Damper rod", [(222, 0, 392), (368, 0, 254)], 14, S)
        cyl("Wheel", (590, 0, 180), 180, 130, N, Y, 30); [(cyl("Rim", (590, t * 66, 180), 104, 14, S, Y, 5), cyl("Rim cap", (590, t * 124, 180), 36, 14, GO, Y, 5)) for t in sides]
        soft(arc("TS fender", 590, 180, 204, 234, 20, 150, -86, 86, W, 14), 14)
    [moved(lambda a=a: turn(a, wheel_), M.Translation(V((0, 40, 0)))) for a in (-45, 45, 135, -135)]
    pill("TS neck", (0, 0, 1141), (170, 170, 104), S, 82, 10); tsface(1292, -10, 2.0); tsdone()
def u4052P(): u4052("blade")
def u4052Q(): u4052("gun")
def u4060(kind):                                     # 14 節の渦を軸で受け、履帯の車体に載せる
    for x in sides:
        track(x * 420, -420, 440, 150, 190); pill("TS cover", (x * 420, 10, 330), (230, 1130, 90), W, 100, 34); pill("TS cover band", (x * 420, 10, 292), (238, 1138, 24), K, 104, 8)
    tsbody(395); [box("Track beam", (x * 310, y, 300), (90, 130, 130), S, 16) for x in sides for y in (-60, 170)]; tsface(560, -350, 1.75); cyl("Neck", (0, -255, 540), 80, 90, S, Y, 10)
    cy, cz, r1 = 60, *((1040, 354) if kind == "gun" else (1070, 290)); r0 = r1 - 205; th = lambda q: 90 - 540 * (14 - q) / 14; pt = lambda q: (0, cy + (r0 + (r1 - r0) * q / 14) * cos(radians(th(q))), cz + (r0 + (r1 - r0) * q / 14) * sin(radians(th(q))))
    for q in range(1, 15):
        a_, b_ = V(pt(q - 1)), V(pt(q)); e_ = (b_ - a_) * .06; soft(bar("Stage", tuple(a_ + e_), tuple(b_ - e_), 280, W, 84) or col.objects[-1], 14); live = q not in (1, 2, 3, 11); mid = (a_ + b_) / 2
        bar("Stage rib", tuple(a_ - e_), tuple(a_ + e_), 244, S, 60)
        if live:
            for x in sides: cyl("Q", (x * 143, mid.y, mid.z), 24, 22, RD, X, 5)
            if kind == "fin" and q > 5: u_ = (mid - V((0, cy, cz))).normalized(); a = degrees(atan2(u_.z, u_.y)); p_ = mid + u_ * 34; [spin(x, p_.y, p_.z, a, [(0, -46), (0, 46), (32, 34), (50, -30), (22, -40)], -12, 12, S, 3) for x in (-70, 0, 70)]
    [bar("Spoke", (0, cy, cz), pt(q), 200, S, 44) for q in (0.5, 2.2, 4)]
    cyl("TS hub", (0, cy, cz), 74, 350, RD, X, 14); [cyl("TS hub cap", (x * 196, cy, cz), 60, 40, W, X, 12) for x in sides]
    for x in sides: line("Frame", [(x * 200, -140, 692), (x * 200, cy, cz), (x * 200, 270, 692)], 30, S); line("Frame", [(x * 200, -48, 840), (x * 200, 167, 840)], 22, S); [pill("TS shoe", (x * 200, y, 692), (100, 110, 30), S, 30, 8) for y in (-140, 270)]
    if DT:
        for x in sides:                              # 渦を両側の玉軸受で受け、左右の振り子が二重の吊り枠の中で逆へ振れる
            cyl("Bearing", (x * 228, cy, cz), 96, 16, S, X, 4); ring("Bearing lip", (x * 236, cy, cz), 92, 7, W, X); cyl("Bearing cap", (x * 240, cy, cz), 46, 18, W, X, 6)
            for a in range(0, 360, 36): ballm("Bearing ball", (x * 238, cy + 68 * cos(radians(a)), cz + 68 * sin(radians(a))), 11)
            yb = cy + x * 38; cyl("Pendulum pin", (x * 252, cy, cz), 18, 30, RD, X, 4); pend(x, (0, cy, cz), lambda: (line("Pendulum", [(x * 262, cy, cz), (x * 262, yb, 872)], 9, GO), cyl("Bob", (x * 262, yb, 862), 34, 24, GO, X, 6), ring("Gimbal", (x * 262, yb, 862), 50, 6, S, X), ring("Gimbal", (x * 262, yb, 862), 66, 6, W, tuple(V((1, 0, .3)).normalized())), line("Gimbal pin", [(x * 262, yb - 66, 862), (x * 262, yb + 66, 862)], 5, RD)))
            X1 = x * 546                             # 二輪一組の腕の揺れを、L字の腕で横向きのばねへ伝える
            for ym, c_ in ((-276.7, 1), (296.7, -1)):
                line("Bogie arm", [(X1, ym - 143.3, 150), (X1, ym, 214), (X1, ym + 143.3, 150)], 13, S); [cyl("Bogie pin", (X1, ym + q * 143.3, 150), 22, 22, GO, X, 4) for q in sides]; cyl("Bogie pivot", (X1, ym, 214), 27, 30, RD, X, 5); line("Bell crank", [(X1, ym, 214), (X1, ym + c_ * 52, 258)], 13, S); line("Spring rod", [(X1, ym + c_ * 52, 258), (X1, 10 - c_ * 110, 258)], 9, S)
            cyl("Spring tube", (X1, 10, 258), 23, 260, W, Y, 7); [cyl("Spring band", (X1, 10 + q * 108, 258), 26, 18, K, Y, 4) for q in sides]
    else: line("Pendulum", [(240, cy, cz), (240, cy + 40, 900)], 14, GO); cyl("Bob", (240, cy + 42, 880), 42, 26, GO, X, 6)
    if kind == "gun": y_, z_ = pt(14)[1:]; pill("TS breech", (0, y_ - 60, z_), (240, 260, 112), W, 60, 30); fire(0, 1, lambda: gun(0, z_ - 4, y_ - 170, -640, 47)); [line("Breech stay", [(x * 200, cy, cz), (x * 178, y_ - 60, z_ - 10), (x * 90, y_ - 60, z_ - 10)], 22, S) for x in sides]
    tsdone()
def u4060P(): u4060("fin")
def u4060Q(): u4060("gun")
def detail(fn):
    global DT
    DT = True; fn(); DT = False
def u4030R(): detail(u4030Q)
def u4052R(): detail(u4052P)
def u4060R(): detail(u4060Q)
from math import atan2, degrees
nm = lambda o: o.name.split(" ", 1)[1].split(".")[0]
for i, k in enumerate(sys.argv[sys.argv.index("--") + 1:]):
    n = k; offset = V((i * 5000, 0, 0)); g = col = group("IS" + k); globals()["u" + k](); bpy.context.view_layer.update()
    c = [o.matrix_basis @ V(q) - offset for o in col.objects for q in o.bound_box]; print("##", k, len(col.objects), "W D H", *[round(max(p[a] for p in c) - min(p[a] for p in c)) for a in range(3)], "z", round(min(p[2] for p in c)))
    from mathutils.bvhtree import BVHTree
    def tr(o): b = bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_basis); t = BVHTree.FromBMesh(b); b.free(); return t
    if k[0] == "T":
        ob = [o for o in col.objects if o.type == "MESH"]; bb = [(V([min((o.matrix_basis @ V(q))[a] for q in o.bound_box) for a in range(3)]), V([max((o.matrix_basis @ V(q))[a] for q in o.bound_box) for a in range(3)])) for o in ob]; tt = [None] * len(ob); lo = PAIR[g.name][0]; hits = set()
        for a in range(len(ob)):
            for b in range(a):
                if all(bb[a][0][c_] < bb[b][1][c_] and bb[b][0][c_] < bb[a][1][c_] for c_ in range(3)):
                    for c_ in (a, b): tt[c_] = tt[c_] or tr(ob[c_])
                    if tt[a].overlap(tt[b]): hits.add(tuple(sorted(("LU"[ob[c_] not in lo] + nm(ob[c_]) for c_ in (a, b)))))
        print("HIT", k, sorted(hits))
        for q in list(sc.collection.children): q.hide_render = q.name.startswith("IS") and q != g
        r.resolution_x, r.resolution_y = 700, 700; cam.data.ortho_scale = 3300; yaw, pitch = radians(32), radians(12); look = V((-sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch))); cam.rotation_euler = look.to_track_quat("Z", "Y").to_euler(); cam.location = offset + V((0, 0, 1330)) + look * 5000; r.filepath = str(HERE / f"armed-{k}.png"); bpy.ops.render.render(write_still=True); continue
    for ball_ in [o for o in col.objects if nm(o) == "Core"]:
        cp = ball_.matrix_basis.translation - offset; b_ = bmesh.new(); bmesh.ops.create_cone(b_, cap_ends=True, segments=40, radius1=175.5, radius2=175.5, depth=900)
        b_.transform(M.Translation(offset + cp + V((0, 450, 0))) @ V(Y).to_track_quat("Z", "Y").to_matrix().to_4x4()); way = BVHTree.FromBMesh(b_); b_.free(); b_ = bmesh.new(); bmesh.ops.create_cone(b_, cap_ends=True, segments=48, radius1=181, radius2=181, depth=10); b_.transform(M.Translation(offset + cp)); seam = BVHTree.FromBMesh(b_); b_.free(); b_ = bmesh.new(); bmesh.ops.create_cube(b_, size=1); b_.transform(M.Translation(offset + cp + V((0, 450, 0))) @ M.Diagonal((362, 900, 10, 1))); sway = BVHTree.FromBMesh(b_); b_.free(); CO = ("Core", "Core seam", "Core eye")
        print("   core hit", sorted({nm(o) for o in col.objects if nm(o) not in CO and o.type == "MESH" and (tr(o).overlap(tr(ball_)) or tr(o).overlap(seam))}), "way hit", sorted({nm(o) for o in col.objects if o.type == "MESH" and nm(o) not in CO and (tr(o).overlap(way) or tr(o).overlap(sway))}))
    WP, BD = {"Hook", "Barrel", "Muzzle", "Pod", "Blade", "Curl", "Breech"}, {"Knee", "Thigh", "Shin", "Hip", "Neck", "Head", "Visor", "Roof", "Wheel", "Track", "Fender", "Shield", "Claw", "Shared select", "Select half", "Floor", "Steer", "Direction arrow", "Yoke roof", "Enable link", "Enable latch", "Fore deck", "Data gate", "Enable shield", "Rail", "Fork arm", "Shin", "Bogie", "Bay roof", "Side armor", "Rack", "Rack end", "Helmet", "Clock blade", "Gate post", "Bench", "Foot", "Front plate", "Chest", "Knee disc", "Clock shaft", "Dial face", "Direction dial", "Visor bed", "Turntable", "Head deck", "Thigh"}
    ms = [(nm(o), tr(o)) for o in col.objects if o.type == "MESH"]; print("   weapon hit", sorted({(a, b) for a, x in ms if a in WP for b, y in ms if b in BD and x.overlap(y)}))
    if g.name in PAIR: lo, hi = [[(nm(o), tr(o)) for o in q if o.type == "MESH"] for q in PAIR[g.name]]; print("   pair hit", sorted({(a, b) for a, x in lo for b, y in hi if x.overlap(y)}))
    if g.name in PAIR and k in ("28XA", "28XB", "28XH"):
        def tz(o, d): b = bmesh.new(); b.from_mesh(o.data); b.transform(M.Translation((0, 0, d)) @ o.matrix_basis); t = BVHTree.FromBMesh(b); b.free(); return t
        print("   drop hit", sorted({(a, nm(o), d) for d in range(40, 481, 40) for o in PAIR[g.name][1] if o.type == "MESH" for t in [tz(o, d)] for a, x in lo if x.overlap(t)}))
    for q in list(sc.collection.children): q.hide_render = q.name.startswith("IS") and q != g
    tall = k[:-1] in ("74", "221", "109", "10"); r.resolution_x, r.resolution_y = 1100, 1040 if tall else 900; big = "X" in k or k[0] == "T"; r.resolution_x = 1100; cam.data.ortho_scale = 3800 if big else 2350
    for view, yaw, pitch in (("stand", 32, 14), ("back", 205, 16), ("front", 0, 0)) + ((("side", 90, 0),) if big else ()):
        yaw, pitch = radians(yaw), radians(pitch); look = V((-sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch))); cam.rotation_euler = look.to_track_quat("Z", "Y").to_euler(); cam.location = offset + V((0, 0, 1230 if big else 790 if tall else 640)) + look * 5000
        r.filepath = str(HERE / f"armed-{k}-{view}.png"); bpy.ops.render.render(write_still=True)
