"""制作済みの近い機体の体を引き継いで、別の機番の通常姿を組む (元の .blend は読むだけ)。
blender -b --factory-startup -P derive.py -- 393      出力: out/7274IS393A/"""
import sys, json; sys.path.insert(0, __file__.rsplit("derive.py")[0]); sys.dont_write_bytecode = True
from pathlib import Path
import kit, detail, gclash
from kit import *
HERE = Path(__file__).resolve().parent; NORMAL = HERE.parents[1] / "7274Automatons" / "Normal"
n = sys.argv[sys.argv.index("--") + 1]; SRC_ = {"393": "93", "374": "273", "573": "273", "574": "273", "283": "82"}[n]; UP = {"374": 10, "573": 10, "574": 10}.get(n, 0)      # UP=首で足す身長 (mm)
bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.vrm"); bpy.ops.wm.open_mainfile(filepath=str(NORMAL / f"7274IS{SRC_}" / f"7274IS{SRC_}-jointed.blend"))
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); obs = lambda: [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups and o.data.vertices]
for o in [o for o in obs() if o.hide_render or o.hide_viewport]: bpy.data.objects.remove(o)      # 書き出されない控えの部品は使わない
def bone(o): return o.vertex_groups[max(o.data.vertices[0].groups, key=lambda g: g.weight).group].name
MM = M.Scale(1000, 4)
def deform(f):                                         # その骨の部品が、元の位置からどう動いたか (mm)
    sc.frame_set(f); bpy.context.view_layer.update(); A = arm.matrix_world; return {b.name: MM @ A @ b.matrix @ arm.data.bones[b.name].matrix_local.inverted() @ A.inverted() @ MM.inverted() for b in arm.pose.bones}
if UP:                                                 # 頭の骨と部品を、基準の姿ごと持ち上げる。コアでは元の高さへ戻す
    sc.frame_set(88); kids = {b.name for b in arm.data.bones["head"].children_recursive} | {"head"}; top_ = {b.name for b in arm.data.bones["head"].children}
    for o in obs():
        if bone(o) in kids: o.data.transform(o.matrix_world.inverted() @ M.Translation((0, 0, UP / 1000)) @ o.matrix_world)
    bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones: b.use_connect = False if b.name in kids or (b.parent and b.parent.name in kids) else b.use_connect
    q = {b.name: (b.head.copy(), b.tail.copy()) for b in arm.data.edit_bones if b.name in kids}
    for k, (h, t) in q.items(): arm.data.edit_bones[k].head = h + V((0, 0, UP / 1000)); arm.data.edit_bones[k].tail = t + V((0, 0, UP / 1000))
    bpy.ops.object.mode_set(mode="OBJECT"); e_ = lambda f: ease(min(1, max(0, ((f - 1) if f <= 88 else (205 - f) if f >= 118 else 87) / 87)), .02, .4)
    for l in arm.animation_data.action.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    k = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
                    if k in top_ and fc.data_path.endswith("location"):
                        ax = (arm.data.bones[k].matrix_local.to_3x3().inverted() @ V((0, 0, 1)))[fc.array_index]
                        for kp in fc.keyframe_points: d = -ax * UP / 1000 * (1 - e_(kp.co.x)); kp.co.y += d; kp.handle_left.y += d; kp.handle_right.y += d
P = {f: deform(f) for f in range(1, 89)}; S88 = P[88]
def rest(o): return MM @ o.matrix_world
def front(names, axis, box=None):                                # 立ち姿での面へ置く。axis="y" 正面から / "z" 上から
    vs, fs = [], []
    for k in names:
        o = bpy.data.objects[k]; T = S88[bone(o)] @ rest(o); b = len(vs); vs += [T @ v.co for v in o.data.vertices]; o.data.calc_loop_triangles(); fs += [[b + i for i in p.vertices] for p in o.data.loop_triangles]
    t = BVHTree.FromPolygons(vs, fs); fit = []
    def place(x, y):
        for dx, dy in ((0, 0), (.4, .3), (-.4, -.3), (1, -1), (-1, 1), (2, 2), (-2, -2)):      # 継ぎ目に当たって抜けたら、すぐ隣の面を使う
            q, m, *_ = t.ray_cast(V((x + dx, -400, y + dy)), V((0, 1, 0))) if axis == "y" else t.ray_cast(V((x + dx, y + dy, 900)), V((0, 0, -1)))
            if q and (axis == "z" or q.y < 0): return (V((x, q.y, y)) if axis == "y" else V((x, y, q.z))), m
        if not fit:                                    # 穴の上は、残った面の丸みを延ばして使う
            c = [(p.x, p.z if axis == "y" else p.y, p.y if axis == "y" else p.z) for p in vs]; lo, hi = (np.min(c, 0), np.max(c, 0)) if box is None else (box[:2], box[2:]); g = []
            for u in np.linspace(lo[0], hi[0], 40):
                for w in np.linspace(lo[1], hi[1], 24):
                    q = (t.ray_cast(V((u, -400, w)), V((0, 1, 0))) if axis == "y" else t.ray_cast(V((u, w, 900)), V((0, 0, -1))))[0]
                    if q and (axis == "z" or q.y < 0): g.append((u, w, q.y if axis == "y" else q.z))
            F = lambda a, b: [1, a, b, a * a, a * b, b * b]; X = np.array([F(a, b) for a, b, _ in g]); Y = np.array([v for *_, v in g]); k = np.linalg.lstsq(X, Y, rcond=None)[0]
            for _ in range(3): ok = abs(X @ k - Y) < max(.5, np.median(abs(X @ k - Y)) * 2); k = np.linalg.lstsq(X[ok], Y[ok], rcond=None)[0]
            fit.append(lambda a, b: float(np.dot(F(a, b), k)))
        f = fit[0]; v = f(x, y); dx, dy = (f(x + .1, y) - v) / .1, (f(x, y + .1) - v) / .1
        return (V((x, v, y)), V((dx, -1, dy)).normalized()) if axis == "y" else (V((x, y, v)), V((-dx, -dy, 1)).normalized())
    return place
new = []
def add(name, bm, mat, b):                             # bm は立ち姿の座標 (mm)
    bm.transform(MM.inverted() @ S88[b].inverted()); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials[mat]); me.shade_smooth(); me.set_sharp_from_angle(angle=rad(30))
    o = bpy.data.objects.new(name, me); ref = next(q for q in obs() if q not in new); (ref.users_collection[0]).objects.link(o); o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted(); g = o.vertex_groups.new(name=b); g.add(range(len(me.vertices)), 1., "REPLACE"); m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm; new.append(o); return o
def plate(host, x0, x1, y0, y1, label, b, L=M(), tag="top", eye=900, on=None, deep=3):   # L=面の座標 (Z が外向き、X が文字の向き)             # 頭頂の番号の区画を抜いて、新しい番号の銘板をはめる。面は元の丸みに合わせる
    o = bpy.data.objects[host]; T = L.inverted() @ S88[bone(o)] @ rest(o); o.data.calc_loop_triangles(); t = BVHTree.FromPolygons([T @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.loop_triangles]); g = [(x, y, t.ray_cast(V((x, y, eye)), V((0, 0, -1)), 400)[0]) for x in np.arange(x0 - 12, x1 + 13, 4) for y in np.arange(y0 - 12, y1 + 13, 4)]
    g = [(x, y, q.z) for x, y, q in g if q and not (x0 < x < x1 and y0 < y < y1)] if on is None else on      # on=元の文字の表面 (縁の近くで周りの面が使えないとき)
    zm = float(np.median([z for *_, z in g])); F = lambda x, y: np.array([1, x, y, x * x, x * y, y * y]); X = np.array([F(x, y) for x, y, _ in g]); Z_ = np.array([z for *_, z in g])
    c = np.linalg.lstsq(X, Z_, rcond=None)[0]; ok = abs(X @ c - Z_) < 1.; c = np.linalg.lstsq(X[ok], Z_[ok], rcond=None)[0]; print("DERIVE plate fit", ok.sum(), len(ok), round(float(abs(X[ok] @ c - Z_[ok]).max()), 2))
    def top(x, y): h = 1e-2; f = lambda a, b_: float(F(a, b_) @ c); return V((x, y, f(x, y))), V((-(f(x + h, y) - f(x, y)) / h, -(f(x, y + h) - f(x, y)) / h, 1)).normalized()
    rr = lambda k: flat((x + (x0 + x1) / 2, y + (y0 + y1) / 2) for x, y in rrect(x1 - x0 - 2 * k, y1 - y0 - 2 * k, 1.2)); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(T); 
    for p, q in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):       # 元の網は閉じていないので、面を切り分けて区画だけ外す
        fs = [f for f in bm.faces if f.calc_center_median().z > zm - 40 and any(x0 - 9 < v.co.x < x1 + 9 and y0 - 9 < v.co.y < y1 + 9 for v in f.verts)]; bmesh.ops.bisect_plane(bm, geom=list({e for f in fs for e in (*f.verts, *f.edges, f)}), plane_co=p, plane_no=q, dist=1e-4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda m: x0 < m.x < x1 and y0 < m.y < y1 and m.z > zm - 14)(f.calc_center_median())], context="FACES"); bm.transform(T.inverted()); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=rad(30))
    for nm, q, mt in ((f"{n} Plate {tag}", detail.slab([rr(.7)], top, -deep, 0, .4, 4), "v2_ivory"), (f"{n} Text {tag}", decal(label, lambda x, y: top(x + (x0 + x1) / 2, y + (y0 + y1) / 2), .12), "Burnt umber")): q.transform(L); add(nm, q, mt, b)
def relabel(old, host, label, h, margin=1.6):          # 彫り込まれた型番の区画を、向きと位置を保って差し替える
    o = bpy.data.objects[old]; T = S88[bone(o)] @ rest(o); p = np.array([(T @ v.co)[:] for v in o.data.vertices]); c = p.mean(0); N_ = V(np.linalg.svd(p - c)[2][2]); N_ = N_ if N_.dot(V(c) - V((0, 0, 300))) > 0 else -N_
    ax = V(np.linalg.svd(p - c)[2][0]); ax = (ax - N_ * ax.dot(N_)).normalized(); ax = ax if V((0, 0, 1)).dot(N_.cross(ax)) > 0 else -ax; up_ = N_.cross(ax); L = M.Translation(V(c)) @ M((ax, up_, N_)).transposed().to_4x4(); q = np.array([(L.inverted() @ V(v))[:] for v in p]); lo, hi = q.min(0), q.max(0)
    print("DERIVE label", old, [round(q, 2) for q in map(float, (*c, *N_, *ax))], lo.round(1).tolist(), hi.round(1).tolist()); w = (hi[0] - lo[0]) / 2 + margin; plate(host, -w + (lo[0] + hi[0]) / 2, w + (lo[0] + hi[0]) / 2, lo[1] - margin, hi[1] + margin, text(label, h or (hi[1] - lo[1]), 2 * w - 5), bone(o), L, "shoulder", 9, [tuple(v) for v in q if v[2] > np.median(q[:, 2])], 1.6); drop(old)
def drop(*ks):
    for k in ks: bpy.data.objects.remove(bpy.data.objects[k])
flat = lambda pts: [V(p) for p in pts]
if n == "393":                                         # 四段の計数が左右に二組。左の末尾から右の先頭へ、真鍮の橋が一本
    bed = front(["93 Control bed"], "y"); C = "Guide017"
    for j in (-1, 1):
        cx = j * 42
        add(f"393 Clock {j}", detail.slab([detail.disc(8, cx - 19, 364, 28)], bed, -1, 3.2, .8, 4), "v2_cyan", C); add(f"393 Clock rim {j}", detail.slab([detail.disc(10.5, cx - 19, 364, 28), detail.disc(8.6, cx - 19, 364, 28)[::-1]], bed, -1, 2.4, .4, 4), "v2_steel", C)
        for i, (w, z) in enumerate(((22, 364), (30, 338), (36, 312), (42, 287))): add(f"393 Stage {j}{i}", detail.slab([flat((x + (cx + 11 if i == 0 else j * (14 + w / 2)), y + z) for x, y in rrect(w, 16, 3))], bed, -1, 2.4 if i < 2 else 1.1, .8 if i < 2 else .5, 5), "v2_ivory", C)
    br = [(-13, 284), (3, 284), (3, 361), (9, 361), (9, 367), (-3, 367), (-3, 290), (-13, 290)]
    add("393 Bridge", detail.slab([flat(br)], bed, -1, 2.6, .7, 4), "v2_brass", C)
    house = front(["93 Display housing"], "y")
    for j in (-1, 1): add(f"393 Pilot {j}", detail.slab([flat((x + j * 24, y + 401) for x, y in rrect(22, 8, 2))], house, -.6, 1.6, .4, 3), "v2_cyan", C); add(f"393 Pilot socket {j}", detail.slab([flat((x + j * 24, y + 401) for x, y in rrect(28, 14, 3)), flat((x + j * 24, y + 401) for x, y in rrect(23, 9, 2.2))[::-1]], house, -.6, 1.2, .3, 3), "v2_steel", C)
    plate("V2_helmet B", 5, 64, -27, 11, text("393", 26, 50), "Guide001")
    relabel("LTI_V2_L facet cap", "Armour L facet cap G034", "AM-LG 7274IS393", 0)
    drop(*[o.name for o in obs() if o.name.startswith("93 ") and o.name not in ("93 Control bed", "93 Display housing")], "Seat no 93", "LTI_V2_helmet B")
    for o in obs():
        if o.name.startswith("93 "): o.name = "393 " + o.name[3:]
if SRC_ == "273":                                      # 八ビットのレジスタ三機。体は同じで、胸の仕組みを替える
    C = "Guide020"; bed = front(["V2_motif panel"], "y"); bar = lambda nm, w, h, x0, z0, d, mt, r=2, lo=-1: add(f"{n} {nm}", detail.slab([flat((x + x0, z + z0) for x, z in rrect(w, h, r))], bed, lo, d, min(.9, d * .25), 12 if n == "574" or nm == "Panel back" else 5), mt, C)
    if "v2_violet" not in bpy.data.materials:
        v = bpy.data.materials["v2_ivory"].copy(); v.name = "v2_violet"; c = (*kit.PAL["violet"][0], 1); v.diffuse_color = c
        for q in v.node_tree.nodes:
            for i in q.inputs:
                if i.name in ("Base Color", "Lit Color, Alpha", "Lit Color") and i.type == "RGBA": i.default_value = c
        mt = v.vrm_addon_extension.mtoon1 if hasattr(v, "vrm_addon_extension") else None
        if mt and mt.enabled: mt.pbr_metallic_roughness.base_color_factor = c
    bar("Panel back", 200, 100, 0, 366, -.8, "v2_black", 6, -1.8)      # 273 の表示を外した穴を、裏からふさぐ
    brd = front(["V2_breast display"], "y"); add(f"{n} Breast blank", detail.slab([flat((x + 21, z + 454) for x, z in rrect(50, 19, 2))], brd, -.8, .35, .2, 4), "v2_black", C)
    for i in range(3): add(f"{n} Breast slot {i}", detail.slab([flat((x + 21, z + 454 + (i - 1) * 5.6) for x, z in rrect(38, 2.2, 1))], brd, .1, .9, .2, 4), "v2_steel", C)
    if n == "374":                                     # 上段=出力、下段=入力が半歩ずれて並ぶ。間に境の桟
        bar("Divider", 196, 5, 0, 361, 3.5, "v2_steel", 1.5)
        for i in range(4):
            for j, mt in ((1, "v2_cyan"), (-1, "v2_brass")): x0 = (i - 1.5) * 46 + j * 11.5; bar(f"Slot {i}{j}", 26, 50, x0, 361 + j * 30, .9, "v2_dark", 3); bar(f"Bit {i}{j}", 15, 40, x0, 361 + j * 30, 2.4, mt, 2.5)
    if n == "573":                                     # 九枚の羽板。間の八本が保持した値
        for z in (307, 415): bar(f"Louvre rail {z}", 206, 7, 0, z, 3, "v2_steel", 2)
        for i in range(9): bar(f"Louvre {i}", 7, 106, (i - 4) * 24.5, 361, 1.2 if i in (0, 8) else 2.8, "v2_ivory", 1.5)
        for i in range(8): bar(f"Bit {i}", 7, 58, (i - 3.5) * 24.5, 361, 2., "v2_cyan", 2)
    if n == "574":                                     # 左の入力八本が、中央の門を通って右の出力八本へ
        bar("Latch gate", 14, 118, 0, 361, 5.5, "v2_violet", 3)
        for i in range(8):
            z = 361 + (i - 3.5) * 14
            for j, mt in ((-1, "v2_brass"), (1, "v2_cyan")): bar(f"Line {i}{j}", 86, 5.5, j * 55, z, 1.4, mt, 2)
            if i: bar(f"Rib L{i}", 86, 3.5, -55, z - 7, 1.4, "v2_ivory", 1); bar(f"Rib R{i}", 86, 3.5, 55, z - 7, 1.4, "v2_ivory", 1)
    vis = front(["V2_visor"], "y"); E_ = "Guide002"; z = 548 + UP
    for i in range(4): add(f"{n} Visor blank {i}", detail.slab([detail.disc(10.6, (i - 1.5) * 34.3, z, 24)], vis, -1.2, .12, 0, 5), "v2_black", E_)
    hel = front(["V2_helmet A", "V2_helmet B"], "y", (-55, 580 + UP, 55, 625 + UP)); add(f"{n} Brow back", detail.slab([flat((x - .5, q + 600 + UP) for x, q in rrect(53, 23, 3))], hel, -5, -3, 0, 5), "v2_black", "Guide001")      # 額の番号の窓は、横の羽の通気口にする
    for i in range(3): add(f"{n} Brow vane {i}", detail.slab([flat((x - .5, q + 600 + UP + (i - 1) * 6.4) for x, q in rrect(48, 3.6, 1.2))], hel, -4, -1.2, .5, 5), "v2_light", "Guide001")
    add(f"{n} Eye rim", detail.slab([detail.disc(11.5, 0, z, 32), detail.disc(9.2, 0, z, 32)[::-1]], vis, -.5, 1.8, .4, 4), "v2_steel", E_); add(f"{n} Eye", detail.slab([detail.disc(9, 0, z, 32)], vis, -.5, 2.6, .8, 4), "v2_cyan", E_)
    plate("V2_helmet B", 3, 50, -8, 23, text(n, 21, 41), "Guide001"); relabel("LTI_V2_L cap", "Armour L cap G038", f"AM-LG 7274IS{n}", 0)
    drop(*[o.name for o in obs() if o.name.startswith(("V2_motif", "V2_eye", "Seat eye", "V2_no 273")) and o.name != "V2_motif panel"], "Seat no 273", "V2_number plate", "LTI_V2_helmet B")
if n == "283":                                         # 四桁の加算。和の窓が縦に四段、桁上げが下から上へ左右交互に渡る。284 の肩の積み板と 285 の腰の裾を小さく添える
    C = "Guide019"; bed = front(["82 Adder bank", "82 Adder bank.001"], "y"); put = lambda nm, ring, pl, lo, d, mt, b, hole=None: add(f"{n} {nm}", detail.slab([flat(ring)] + ([flat(hole)[::-1]] if hole else []), pl, lo, d, min(.8, d * .25), 5), mt, b)
    box = lambda x0, z0, w, h, r=2: [(x + x0, z + z0) for x, z in rrect(w, h, r)]; Z = (277, 306, 344, 375)
    for i, z in enumerate(Z):
        put(f"Sum {i}", box(0, z, 84, 15), bed, -.8, 2.4, "v2_ivory", C); put(f"Sum rim {i}", box(0, z, 94, 23, 3), bed, -.8, 1.6, "v2_steel", C, box(0, z, 86, 17))
        x = 64 if i % 2 == 0 else -64; put(f"Carry lamp {i}", detail.disc(4.6, -x, z, 14), bed, -.8, 3., "v2_cyan", C)
        if i < 3: put(f"Carry {i}", box(x, (z + Z[i + 1]) / 2, 20, Z[i + 1] - z + 6, 3), bed, -.8, 2.6, "v2_brass", C, box(x, (z + Z[i + 1]) / 2, 10, Z[i + 1] - z - 5, 1.5))
    house = front(["82 Display housing"], "y")
    for i in range(3): put(f"Housing slot {i}", box(22, 406.5 + (i - 1) * 5.4, 34, 2.2, 1), house, -.4, .9, "v2_steel", C)
    plt = front(["V2_number plate"], "y")
    for i in range(3): put(f"Brow vane {i}", box(0, 588 + (i - 1) * 6, 44, 3.4, 1.2), plt, -.5, 1.6, "v2_light", "Guide001")
    for sd, k, b in ((1, "Armour L cap G034", "Guide034"), (-1, "Armour R cap G020", "Guide020")):
        cap = front([k], "y")
        for i, (w, z) in enumerate(((46, 436), (36, 420))): put(f"Shoulder leaf {sd}{i}", box(sd * 214, z, w, 11, 2.5), cap, -.6, 1.8, "v2_ivory", b); put(f"Shoulder lamp {sd}{i}", box(sd * 214, z, 14, 4, 1.2), cap, 1., 2.4, "v2_cyan", b)
    hem = front(["Armour pelvis plate G049"], "y")
    for sd in (-1, 1): put(f"Hem leaf {sd}", box(sd * 23, 188, 38, 26, 4), hem, -.6, 3., "v2_ivory", "Guide049"); put(f"Hem lamp {sd}", box(sd * 23, 188, 9, 15, 2), hem, 2., 4., "v2_cyan", "Guide049")
    plate("V2_helmet B", 4, 47, -10, 24, text(n, 21, 40), "Guide001"); relabel("LTI_V2_L cap", "Armour L cap G034", f"AM-LG 7274IS{n}", 0)
    drop(*[o.name for o in obs() if o.name.startswith("82 ") and o.name not in ("82 Adder bank", "82 Adder bank.001", "82 Display housing", "82 Pilot lamp", "82 Pilot socket")], "Seat no 82", "LTI_V2_helmet B")
arm.name = arm.data.name = f"7274IS{n}"
# ---- 検査：足した部品だけを、ほかの全部品と全88コマで比べる
mm = []
for o in obs(): me = o.data.copy(); me.transform(rest(o)); q = bpy.data.objects.new("chk " + o.name, me); q["bone"] = bone(o); mm.append((o, q))
class U: parts = [q for _, q in mm]; links = set()
MOUNT = ("393 Control bed", "393 Display housing", "V2_motif panel", "82 Adder bank", "82 Adder bank.001", "82 Display housing", "V2_number plate", "Armour R cap G020", "Armour L cap G034", "Armour pelvis plate G049", "V2_breast display", "V2_visor", "EdgeVisor plate", "V2_helmet A", "V2_helmet B", "Armour L cap G038", "Armour L facet cap G034")      # 足した部品を留めている、元からある部品
old = gclash.clash(U, P, range(1, 89), {q for o, q in mm if o.name in MOUNT}); partner = {x for k in old for x in k}
hit = gclash.clash(U, P, list(P), {q for o, q in mm if o in new}); r = max((P[1][q["bone"]] @ v.co - V((0, 0, 174.7))).length for o, q in mm if o in new for v in q.data.vertices)
lab = [(o.name, [m.name for m in o.data.materials]) for o in obs() if "LTI" in o.name]
print("DERIVE", json.dumps(dict(unit=n, source=SRC_, parts=len(mm), tris=sum(len(p.vertices) - 2 for o, _ in mm for p in o.data.polygons), newRadius=round(r, 2), inherited=len(hit), clash={" | ".join(k): sorted(v) for k, v in hit.items() if not all(x in partner or x[4:] in {o.name for o in new} for x in k)}, ink=lab), ensure_ascii=False))
for _, q in mm: bpy.data.objects.remove(q)
import re
for q in [*obs(), *bpy.data.materials, *arm.data.bones, *[o.data for o in obs()]]:       # 名前に残る土台の機番を、この機番へ
    k = re.sub(rf"(?<!\d){SRC_}(?!\d)", n, q.name)
    if k != q.name: q.name = k
kit.vrm(arm, n)
D = HERE.parent / "out" / f"7274IS{n}A"; D.mkdir(exist_ok=True); sc.frame_set(88); dg = bpy.context.evaluated_depsgraph_get(); z = [(o.evaluated_get(dg).matrix_world @ v.co).z * 1000 for o in obs() for v in o.evaluated_get(dg).data.vertices]; print("DERIVE height", round(min(z), 2), round(max(z), 2)); sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(D / f"7274IS{n}A-jointed.blend"), compress=True)
