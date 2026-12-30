"""制作済みの近い機体の体を引き継いで、別の機番の通常姿を組む (元の .blend は読むだけ)。
blender -b --factory-startup -P derive.py -- 393      出力: out/7274IS393A/"""
import sys, json; sys.path.insert(0, __file__.rsplit("derive.py")[0]); sys.dont_write_bytecode = True
from pathlib import Path
import kit, detail, gclash
from kit import *
HERE = Path(__file__).resolve().parent; NORMAL = HERE.parents[1] / "7274Automatons" / "Normal"
n = sys.argv[sys.argv.index("--") + 1]; SRC_ = {"393": "93", "374": "273", "573": "273", "574": "273", "283": "82", "521": "82", "284": "82", "285": "82", "221": "82", "74": "225", "10": "11", "109": "112", "04": "05", **dict.fromkeys(("132", "138", "139", "154", "156", "238", "240", "32"), "182")}[n]; UP = {"374": 10, "573": 10, "574": 10}.get(n, 0)      # UP=首で足す身長 (mm)
LIFT = {"521": [("hips", -20), ("leftLowerLeg", 20), ("rightLowerLeg", 20)]}.get(n, [("head", UP)] if UP else [])      # 立ち姿だけ、その骨から先を上下へ動かす (mm)
bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.vrm"); bpy.ops.wm.open_mainfile(filepath=str(NORMAL / f"7274IS{SRC_}" / f"7274IS{SRC_}-jointed.blend"))
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); obs = lambda: [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups and o.data.vertices]
for o in [o for o in obs() if o.hide_render or o.hide_viewport]: bpy.data.objects.remove(o)      # 書き出されない控えの部品は使わない
def bone(o): return o.vertex_groups[max(o.data.vertices[0].groups, key=lambda g: g.weight).group].name
MM = M.Scale(1000, 4)
def deform(f):                                         # その骨の部品が、元の位置からどう動いたか (mm)
    sc.frame_set(f); bpy.context.view_layer.update(); A = arm.matrix_world; return {b.name: MM @ A @ b.matrix @ arm.data.bones[b.name].matrix_local.inverted() @ A.inverted() @ MM.inverted() for b in arm.pose.bones}
def lift(root, dz):                                    # 骨と部品を基準の姿ごと動かし、コアでは元の位置へ戻す
    sc.frame_set(88); act = arm.animation_data.action; kids = {b.name for b in arm.data.bones[root].children_recursive} | {root}; cbs = [cb for l in act.layers for st in l.strips for cb in st.channelbags]
    has = lambda k: any(f'"{k}"' in fc.data_path and fc.data_path.endswith("location") for cb in cbs for fc in cb.fcurves); top_ = {root} if has(root) else {b.name for b in arm.data.bones[root].children}; assert all(map(has, top_)), (root, [k for k in top_ if not has(k)])
    for o in obs():
        if bone(o) in kids: o.data.transform(o.matrix_world.inverted() @ M.Translation((0, 0, dz / 1000)) @ o.matrix_world)
    bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones: b.use_connect = False if b.name in kids or (b.parent and b.parent.name in kids) else b.use_connect
    q = {b.name: (b.head.copy(), b.tail.copy()) for b in arm.data.edit_bones if b.name in kids}
    for k, (h, t) in q.items(): arm.data.edit_bones[k].head = h + V((0, 0, dz / 1000)); arm.data.edit_bones[k].tail = t + V((0, 0, dz / 1000))
    bpy.ops.object.mode_set(mode="OBJECT"); e_ = lambda f: ease(min(1, max(0, ((f - 1) if f <= 88 else (205 - f) if f >= 118 else 87) / 87)), .02, .4)
    for cb in cbs:
        for fc in cb.fcurves:
            k = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
            if k in top_ and fc.data_path.endswith("location"):
                ax = (arm.data.bones[k].matrix_local.to_3x3().inverted() @ V((0, 0, 1)))[fc.array_index]
                for kp in fc.keyframe_points: d = -ax * dz / 1000 * (1 - e_(kp.co.x)); kp.co.y += d; kp.handle_left.y += d; kp.handle_right.y += d
CAR = {"240": 410, "32": 560}.get(n)                              # 脚の無い車両形。値は身長 (mm)
LEGS = {"leftFrontLowerLeg": (0, 1, 53.6, 24), "rightFrontLowerLeg": (0, 0, -53.6, -24), "leftLowerLeg": (0, 3, 126.4, 156), "rightLowerLeg": (0, 2, -126.4, -156)}      # 骨: (_, 組, 立ち姿の向き, 車輪の向き)
WR, WD, WO = 36, 111, 22                               # 車輪の半径、股から車軸まで下へ、外へ (脚が真下を向いた時)
if CAR:                                                # 182 の脛を股から外へ倒し、装甲を泥よけにする。脹脛と足は車輪へ替える
    import re
    feet = {b.name for k in ("leftFoot", "rightFoot", "leftFrontFoot", "rightFrontFoot") for b in (arm.data.bones[k], *arm.data.bones[k].children_recursive)}
    for o in [o for o in obs() if bone(o) in feet or re.search(r"calf|ankle|group\d window|Pin post|_group\d blade|shin armour Collar" + ("" if n == "32" else r"|Rail hip rail|Shoe hip (rail|tube|shoe)"), o.name)]: bpy.data.objects.remove(o)
    EX, SD = (46, (.84, .5435)) if n == "32" else (0, (0, 0)); drop_ = 0 if EX else 520 - CAR - 18; lo_, hi_ = 0., 100.        # 残り 18 mm は冠で下げる。EX=泥よけが股から離れる長さ、SD=その向き (外, 下)
    for _ in range(50): th = (lo_ + hi_) / 2; h = (WD + EX * SD[1]) * math.cos(rad(th)) - (WO + EX * SD[0]) * math.sin(rad(th)) + WR; lo_, hi_ = (th, hi_) if h > 172 - drop_ else (lo_, th)
    print("DERIVE tilt", round(th, 1)); SWING = {}; sc.frame_set(88); bpy.context.view_layer.update()
    for k, (_, g, a, a2) in LEGS.items():
        pb = arm.pose.bones[k]; pb.rotation_mode = "QUATERNION"; B_ = (arm.matrix_world @ pb.matrix).to_3x3().normalized(); basis = pb.matrix_basis.to_3x3().normalized(); t_ = V((math.cos(rad(a)), math.sin(rad(a)), 0)); SWING[k] = (arm.matrix_world @ pb.matrix).translation * 1000
        prev = None; leg_ = lambda q: V((math.sin(rad(a)), -math.cos(rad(a)), 0)) * q[0] - V((0, 0, q[1])); lc = {fc.array_index: fc for l in arm.animation_data.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves if fc.data_path == f'pose.bones["{k}"].location'}; base = {f: V([lc[i].evaluate(f) if i in lc else pb.location[i] for i in range(3)]) for f in range(1, 206)}
        for f in range(1, 206):
            u = ((f - 1) if f <= 88 else (205 - f) if f >= 118 else 87) / 87; e = ease(min(1, max(0, u)), .35, 1.); R3 = (M.Rotation(rad((a2 - a) * e), 3, "Z") @ M.Rotation(rad(th * e), 3, -t_)); q = (basis @ B_.inverted() @ R3 @ B_).to_quaternion()
            if prev and prev.dot(q) < 0: q.negate()
            prev = q; pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
            if EX: pb.location = base[f] + (B_ @ basis.inverted()).inverted() @ (R3 @ leg_(SD)) * EX / 1000 * ease(min(1, max(0, u)), .62, 1.); pb.keyframe_insert("location", frame=f)
    LIFT = [("head", 40)] if EX else [("hips", -drop_)]
for k in LIFT: lift(*k)
if n == "521":                                         # 脛が上がった分、腿から下りる棒の下の端を詰める
    sc.frame_set(88); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in obs():
        if o.name.startswith("Rail shank rod"):
            z = [(o.evaluated_get(dg).matrix_world @ v.co).z for v in o.evaluated_get(dg).data.vertices]; zm = (min(z) + max(z)) / 2; T = o.matrix_world.inverted().to_3x3() @ V((0, 0, .02))
            for v, h in zip(o.data.vertices, z): v.co += T if h < zm else V()
        if bone(o) in ("Collar L", "Collar R"):        # 襟は下の端を残し、上の端を下げる
            z = [(o.evaluated_get(dg).matrix_world @ v.co).z for v in o.evaluated_get(dg).data.vertices]; lo, hi = min(z), max(z); R_ = o.matrix_world.inverted().to_3x3(); print("DERIVE collar", o.name, round(lo * 1000), round(hi * 1000))
            for v, h in zip(o.data.vertices, z): v.co -= R_ @ V((0, 0, min(.02, (hi - lo) * .75) * (h - lo) / (hi - lo)))
if n in ("221", "74"):                                 # 腕を付けない。肩の覆いは残し、空いた所へ背負う筒をしまう
    gone = {b.name for a in ("leftLowerArm", "rightLowerArm") for b in arm.data.bones[a].children_recursive} | {"Guide035", "Guide021", "Cap in L", "Cap in R"}
    if n == "74": gone -= {"Guide035"}; gone |= {"Guide019", "Guide034", "Guide036", "Strut link", "Wheel stem", *(f"Strut {i}" for i in (1, 2, 3)), *(f"Guide0{i}" for i in range(88, 94))}      # 後ろの補助輪も付けない
    for o in [o for o in obs() if bone(o) in gone or o.name.startswith(("Shoe cap shoe", "Shoe strut", "Pin strut", "FIFO"))]: bpy.data.objects.remove(o)
P = {f: deform(f) for f in range(1, 89)}; S88 = P[88]
def rest(o): return MM @ o.matrix_world
def front(names, axis, box=None, yaw=0):                                # 立ち姿での面へ置く。axis="y" 正面から / "z" 上から。yaw=正面から左へ回した向き (度)
    vs, fs = [], []; Q = M.Rotation(rad(yaw), 4, "Z"); Qi = Q.inverted()
    for k in names:
        o = bpy.data.objects[k]; T = Qi @ S88[bone(o)] @ rest(o); b = len(vs); vs += [T @ v.co for v in o.data.vertices]; o.data.calc_loop_triangles(); fs += [[b + i for i in p.vertices] for p in o.data.loop_triangles]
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
    return place if not yaw else lambda x, y: (lambda p, m: (Q @ p, Q.to_3x3() @ m))(*place(x, y))
if "v2_violet" not in bpy.data.materials:
    v = bpy.data.materials["v2_ivory"].copy(); v.name = "v2_violet"; c = (*kit.PAL["violet"][0], 1); v.diffuse_color = c
    for q in v.node_tree.nodes:
        for i in q.inputs:
            if i.name in ("Base Color", "Lit Color, Alpha", "Lit Color") and i.type == "RGBA": i.default_value = c
    mt = v.vrm_addon_extension.mtoon1 if hasattr(v, "vrm_addon_extension") else None
    if mt and mt.enabled: mt.pbr_metallic_roughness.base_color_factor = c
new = []
def add(name, bm, mat, b):                             # bm は立ち姿の座標 (mm)
    bm.transform(MM.inverted() @ S88[b].inverted()); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials[mat]); me.shade_smooth(); me.set_sharp_from_angle(angle=rad(30))
    o = bpy.data.objects.new(name, me); ref = next(q for q in obs() if q not in new); (ref.users_collection[0]).objects.link(o); o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted(); g = o.vertex_groups.new(name=b); g.add(range(len(me.vertices)), 1., "REPLACE"); m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm; new.append(o); return o
def plate(host, x0, x1, y0, y1, label, b, L=M(), tag="top", eye=900, on=None, deep=3):   # L=面の座標 (Z が外向き、X が文字の向き)             # 頭頂の番号の区画を抜いて、新しい番号の銘板をはめる。面は元の丸みに合わせる
    o = bpy.data.objects[host]; T = L.inverted() @ S88[bone(o)] @ rest(o); o.data.calc_loop_triangles(); t = BVHTree.FromPolygons([T @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.loop_triangles]); g = [(x, y, t.ray_cast(V((x, y, eye)), V((0, 0, -1)), 400 if eye < 900 else 600)[0]) for x in np.arange(x0 - 12, x1 + 13, 4) for y in np.arange(y0 - 12, y1 + 13, 4)]
    g = [(x, y, q.z) for x, y, q in g if q and not (x0 < x < x1 and y0 < y < y1)] if on is None else on      # on=元の文字の表面 (縁の近くで周りの面が使えないとき)
    zm = float(np.median([z for *_, z in g])); F = lambda x, y: np.array([1, x, y, x * x, x * y, y * y]); X = np.array([F(x, y) for x, y, _ in g]); Z_ = np.array([z for *_, z in g])
    c = np.linalg.lstsq(X, Z_, rcond=None)[0]; ok = abs(X @ c - Z_) < 1.; c = np.linalg.lstsq(X[ok], Z_[ok], rcond=None)[0]; print("DERIVE plate fit", ok.sum(), len(ok), round(float(abs(X[ok] @ c - Z_[ok]).max()), 2))
    def top(x, y): h = 1e-2; f = lambda a, b_: float(F(a, b_) @ c); return V((x, y, f(x, y))), V((-(f(x + h, y) - f(x, y)) / h, -(f(x, y + h) - f(x, y)) / h, 1)).normalized()
    rr = lambda k: flat((x + (x0 + x1) / 2, y + (y0 + y1) / 2) for x, y in rrect(x1 - x0 - 2 * k, y1 - y0 - 2 * k, 1.2)); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(T); 
    for p, q in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):       # 元の網は閉じていないので、面を切り分けて区画だけ外す
        fs = [f for f in bm.faces if f.calc_center_median().z > zm - 40 and any(x0 - 9 < v.co.x < x1 + 9 and y0 - 9 < v.co.y < y1 + 9 for v in f.verts)]; bmesh.ops.bisect_plane(bm, geom=list({e for f in fs for e in (*f.verts, *f.edges, f)}), plane_co=p, plane_no=q, dist=1e-4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda m: x0 < m.x < x1 and y0 < m.y < y1 and m.z > zm - 14)(f.calc_center_median())], context="FACES"); bm.transform(T.inverted()); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=rad(30))
    for nm, q, mt in ((f"{n} Plate {tag}", detail.slab([rr(.7)], top, -deep, 0, .4, 4), "v2_ivory"), (f"{n} Text {tag}", decal(label, lambda x, y: top(x + (x0 + x1) / 2, y + (y0 + y1) / 2), .12), "Burnt umber")): q.transform(L); add(nm, q, mt, b)
def relabel(old, host, label, h, margin=1.6, deep=1.6):          # 彫り込まれた型番の区画を、向きと位置を保って差し替える
    o = bpy.data.objects[old]; T = S88[bone(o)] @ rest(o); p = np.array([(T @ v.co)[:] for v in o.data.vertices]); c = p.mean(0); N_ = V(np.linalg.svd(p - c)[2][2]); N_ = N_ if N_.dot(V(c) - V((0, 0, 300))) > 0 else -N_
    ax = V(np.linalg.svd(p - c)[2][0]); ax = (ax - N_ * ax.dot(N_)).normalized(); ax = ax if V((0, 0, 1)).dot(N_.cross(ax)) > 0 else -ax; up_ = N_.cross(ax); L = M.Translation(V(c)) @ M((ax, up_, N_)).transposed().to_4x4(); q = np.array([(L.inverted() @ V(v))[:] for v in p]); lo, hi = q.min(0), q.max(0)
    print("DERIVE label", old, [round(q, 2) for q in map(float, (*c, *N_, *ax))], lo.round(1).tolist(), hi.round(1).tolist()); w = (hi[0] - lo[0]) / 2 + margin; plate(host, -w + (lo[0] + hi[0]) / 2, w + (lo[0] + hi[0]) / 2, lo[1] - margin, hi[1] + margin, text(label, h or (hi[1] - lo[1]), 2 * w - 5), bone(o), L, "shoulder", 9, [tuple(v) for v in q if v[2] >= np.median(q[:, 2]) - 1e-3], deep); drop(old)
def drop(*ks):
    for k in ks: bpy.data.objects.remove(bpy.data.objects[k])
def joint(name, parent, p, axis, angle=0, slide=(0, 0, 0), a=.68, b=.98):      # 新しい骨。p・axis・slide は立ち姿の座標 (mm) で、閉じた状態の位置。立ち姿で開く
    Ri = S88[parent].inverted(); h = Ri @ V(p); ax = (Ri.to_3x3() @ V(axis)).normalized(); sl = Ri.to_3x3() @ V(slide); Ai = (MM @ arm.matrix_world).inverted(); sc.frame_set(1)
    bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT"); e = arm.data.edit_bones.new(name); e.head = Ai @ h; e.tail = Ai @ (h + ax * 12); e.parent = arm.data.edit_bones[parent]; e.use_connect = False; bpy.ops.object.mode_set(mode="OBJECT")
    pb = arm.pose.bones[name]; pb.rotation_mode = "QUATERNION"; B_ = arm.data.bones[name].matrix_local.to_3x3().inverted(); la = (B_ @ (Ai.to_3x3() @ ax)).normalized()
    for f in range(1, 206):
        u = ease(min(1, max(0, ((f - 1) if f <= 88 else (205 - f) if f >= 118 else 87) / 87)), a, b); q = M.Rotation(rad(angle * u), 3, la).to_quaternion(); pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
        if sl.length: pb.location = B_ @ (Ai.to_3x3() @ (sl * u)); pb.keyframe_insert("location", frame=f)
        if f <= 88: P[f][name] = P[f][parent] @ M.Translation(sl * u) @ M.Translation(h) @ M.Rotation(rad(angle * u), 4, ax) @ M.Translation(-h)
    return P[88][name] @ P[88][parent].inverted()      # 閉じた位置で作った形を、開いた位置へ移す行列
def hole(host, place, x0, x1, z0, z1, yaw=0, axis="y", deep=6):      # 面の座標 (横, 縦) の四角を、表の一枚だけ抜く
    o = bpy.data.objects[host]; T = (M.Rotation(rad(-yaw), 4, "Z") if axis == "y" else M()) @ S88[bone(o)] @ rest(o); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(T); k = 2 if axis == "y" else 1
    for c, d in ((x0, 0), (x1, 0), (z0, k), (z1, k)):
        no = V((0, 0, 0)); no[d] = 1; co = no * c; near = [f for f in bm.faces if any(x0 - 12 < v.co.x < x1 + 12 and z0 - 12 < v.co[k] < z1 + 12 for v in f.verts)]; bmesh.ops.bisect_plane(bm, geom=list({e for f in near for e in (*f.verts, *f.edges, f)}), plane_co=co, plane_no=no, dist=1e-4)
    Qi = M.Rotation(rad(-yaw), 4, "Z"); gone = []
    for f in bm.faces:
        m = f.calc_center_median()
        if x0 < m.x < x1 and z0 < m[k] < z1:
            q, nn = place(m.x, m[k]); q = Qi @ q if axis == "y" else q
            if abs(m.y - q.y if axis == "y" else m.z - q.z) < deep: gone.append(f)
    print("DERIVE hole", host, len(gone)); bmesh.ops.delete(bm, geom=gone, context="FACES"); bm.transform(T.inverted()); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=rad(30))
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
def ribbon(ps, w):                                     # 折れ線を幅 w の帯にする (左回り)
    ps = [V((p[0], p[1], 0)) for p in ps]; L_, R_ = [], []
    for i, p in enumerate(ps):
        ns = [V((-(b - a).y, (b - a).x, 0)).normalized() for a, b in zip(ps, ps[1:])]; a, b = ns[max(0, i - 1)], ns[min(i, len(ns) - 1)]; m = (a + b).normalized() * (w / 2 / max(.4, (a + b).normalized().dot(a))); L_.append(p + m); R_.append(p - m)
    return [(q.x, q.y) for q in R_ + L_[::-1]]
if SRC_ == "82":
    C = "Guide019"; bed = front(["82 Adder bank", "82 Adder bank.001"], "y"); put = lambda nm, ring, pl, lo, d, mt, b, hole=None: add(f"{n} {nm}", detail.slab([flat(ring)] + ([flat(hole)[::-1]] if hole else []), pl, lo, d, min(.8, d * .25), 5), mt, b)
    box = lambda x0, z0, w, h, r=2: [(x + x0, z + z0) for x, z in rrect(w, h, r)]; Y = -20 if n == "521" else 0      # Y=胴と頭の下がり
if n == "521":                                         # 八桁の一致。左右から八本ずつの歯が噛み合い、中央の閂が全部そろった時だけ落ちる
    for i in range(8):
        for j, mt in ((-1, "v2_brass"), (1, "v2_violet")): z = 326.5 + Y + (i - 3.5) * 14.4 + j * 3.6; put(f"Tooth {i}{j}", box(j * 27, z, 84, 5, 1.2), bed, -.8, 2.2, mt, C)
    for j, mt in ((-1, "v2_brass"), (1, "v2_violet")): put(f"Jaw {j}", box(j * 73, 326.5 + Y, 13, 122, 3), bed, -.8, 2.5, mt, C)
    put("Bolt", box(0, 326.5 + Y, 13, 124, 3), bed, -.8, 2.9, "v2_cyan", C)
if n == "283":                                         # 四桁の加算。和の窓が縦に四段、桁上げが下から上へ左右交互に渡る。284 の肩の積み板と 285 の腰の裾を小さく添える
    Z = (277, 306, 344, 375)
    for i, z in enumerate(Z):
        put(f"Sum {i}", box(0, z, 84, 15), bed, -.8, 2.4, "v2_ivory", C); put(f"Sum rim {i}", box(0, z, 94, 23, 3), bed, -.8, 1.6, "v2_steel", C, box(0, z, 86, 17))
        x = 64 if i % 2 == 0 else -64; put(f"Carry lamp {i}", detail.disc(4.6, -x, z, 14), bed, -.8, 3., "v2_cyan", C)
        if i < 3: put(f"Carry {i}", box(x, (z + Z[i + 1]) / 2, 20, Z[i + 1] - z + 6, 3), bed, -.8, 2.6, "v2_brass", C, box(x, (z + Z[i + 1]) / 2, 10, Z[i + 1] - z - 5, 1.5))
    for sd, k, b in ((1, "Armour L cap G034", "Guide034"), (-1, "Armour R cap G020", "Guide020")):
        cap = front([k], "y")
        for i, (w, z) in enumerate(((46, 436), (36, 420))): put(f"Shoulder leaf {sd}{i}", box(sd * 214, z, w, 11, 2.5), cap, -.6, 1.8, "v2_ivory", b); put(f"Shoulder lamp {sd}{i}", box(sd * 214, z, 14, 4, 1.2), cap, 1., 2.4, "v2_cyan", b)
    hem = front(["Armour pelvis plate G049"], "y")
    for sd in (-1, 1): put(f"Hem leaf {sd}", box(sd * 23, 188, 38, 26, 4), hem, -.6, 3., "v2_ivory", "Guide049"); put(f"Hem lamp {sd}", box(sd * 23, 188, 9, 15, 2), hem, 2., 4., "v2_cyan", "Guide049")
if n in ("284", "285"):                                # 十六ビットの桁上げ先見を二機で分ける。胸の四行四列のうち、284 は上位の六つ、285 は下位の十が起きる。合わせて十六
    for i in range(4):
        for j in range(4):
            on = (j > i) if n == "284" else (j <= i); x, z = (j - 1.5) * 29, 326.5 + (1.5 - i) * 29; put(f"Cell seat {i}{j}", box(x, z, 26, 26, 3), bed, -.8, .8, "v2_steel", C, box(x, z, 22.4, 22.4, 2)); put(f"Cell {i}{j}", box(x, z, 21, 21, 2.5), bed, -.8, 3. if on else .9, "v2_cyan" if on else "v2_ivory", C)
    for j in (-1, 1): put(f"Bus {j}", box(j * 68, 326.5, 5, 112, 2), bed, -.8, 1.8, "v2_brass", C)
def leaf(nm, ring, pl, lo, d, mt, b, D): bm = detail.slab([flat(ring)], pl, lo, d, min(.8, (d - lo) * .25), 5); bm.transform(D); return add(f"{n} {nm}", bm, mt, b)
if n == "284":                                         # 主役は肩の四段の積み板。コアでは肩の殻そのもので、立つと上から順に大きく開く。冠は頭の後ろから四本せり出す
    for sd, k, b in ((1, "Armour L cap G034", "Guide034"), (-1, "Armour R cap G020", "Guide020")):
        yaw = sd * 90; cap = front([k], "y", yaw=yaw); Q = M.Rotation(rad(yaw), 4, "Z"); z1 = 470; W_ = 104
        hole(k, cap, -W_ / 2, W_ / 2, 372, 470, yaw); put(f"Leaf bay {sd}", box(0, 421, W_ + 6, 104, 3), cap, -4.8, -3.7, "v2_dark", b)
        for i, (h, an) in enumerate(((31, 78), (26, 70), (22, 62), (19, 54))):
            zc = z1 - h / 2; q, m = cap(0, z1 - 1.5); ax = Q.to_3x3() @ V((1, 0, 0)); bn = f"Leaf {'L' if sd > 0 else 'R'}{i}"; D = joint(bn, b, q - m * 1.6, ax, -an, a=.66 + i * .03, b=.9 + i * .03); w = W_ - 1.6
            leaf(f"Leaf {sd}{i}", box(0, zc, w, h - 1.4, 2.5), cap, -2.8, 0, "v2_ivory", bn, D); leaf(f"Leaf lamp {sd}{i}", box(0, z1 - h + 4.4, 44, 3.6, 1.4), cap, -3.4, -2.6, "v2_cyan", bn, D); leaf(f"Leaf edge {sd}{i}", box(0, z1 - h + 2.6, w - 24, 1.6, .6), cap, -.4, .35, "v2_steel", bn, D)
            put(f"Leaf hinge {sd}{i}", box(0, z1 - 1.2, w - 30, 3, 1.2), cap, -4.9, -3.2, "v2_steel", b); z1 -= h
    top = front(["V2_helmet A", "V2_helmet B"], "z")
    for i in range(4):
        x = (i - 1.5) * 25; k = "V2_helmet A" if x < 0 else "V2_helmet B"; hole(k, top, x - 8.4, x + 8.4, 47, 83, axis="z"); q, m = top(x, 65); bn = f"Crown {i}"; D = joint(bn, "Guide001", q, (1, 0, 0), 0, (0, 0, 5.9), .7 + i * .03, .92 + i * .02)
        leaf(f"Crown {i}", [(a + x, c + 65) for a, c in rrect(16, 35, 4)], top, -14, 0, "v2_ivory", bn, D); leaf(f"Crown band {i}", [(a + x, c + 65) for a, c in rrect(16.5, 35.5, 4.2)], top, -8, -5.6, "v2_steel", bn, D)
if n == "285":                                         # 主役は腰の裾の四枚。骨盤の板に重ねて畳み、立つと下へ開く。足首の四段は外側へ張り出す
    for i in range(4):
        x = (i - 1.5) * 29; tilt = rad((-11, -3, 3, 11)[i]); u_, m_ = V((cos(tilt), sin(tilt), 0)), V((sin(tilt), -cos(tilt), 0)); o_ = V((x, -125.6 if i in (1, 2) else -123.4, 0)); pl = lambda a, c, o_=o_, u_=u_, m_=m_: (o_ + u_ * a + V((0, 0, c)), m_)
        bn = f"Hem {i}"; b = "Guide018" if x > 0 else "Guide017"; D = joint(bn, b, o_ + m_ * 3.4 + V((0, 0, 231)), u_, 170, a=.5 + i * .02, b=.76 + i * .02)
        leaf(f"Hem leaf {i}", [(-11.5, 233), (11.5, 233), (13.6, 238), (13.6, 260), (9.6, 264), (-9.6, 264), (-13.6, 260), (-13.6, 238)], pl, 1., 3.2, "v2_ivory", bn, D); leaf(f"Hem lamp {i}", [(a, c + 249) for a, c in rrect(8, 21, 1.8)], pl, .3, 1.2, "v2_cyan", bn, D)
        put(f"Hem hinge {i}", [(a, c + 230.6) for a, c in rrect(17, 4, 1.6)], pl, -1.5, 4.6, "v2_steel", b)
    for sd, S_ in ((1, "L"), (-1, "R")):
        side = front([f"Armour {S_} shin armour Flank {S_} 1", f"Armour {S_} calf Flank {S_}"], "y", yaw=sd * 90); b = bone(bpy.data.objects[f"Armour {S_} shin armour Flank {S_} 1"])
        for i in range(4): put(f"Ankle step {sd}{i}", box(-20 * sd, 51 + i * 11, 62 - i * 5, 9, 2.5), side, -.6, 9 - i * 2.2, "v2_ivory", b)
if n == "221":                                         # 単発のパルスが二組。長い筒と短い筒の背丈が、そのまま二つのパルスの幅になる
    for z, w, k in ((357, 92, "long"), (296, 34, "short")):
        put(f"Trace rim {k}", box(0, z, 164, 54, 5), bed, -.8, 1.8, "v2_steel", C, box(0, z, 156, 46, 3)); put(f"Trace bed {k}", box(0, z, 155, 45, 3), bed, -.8, .4, "v2_black", C)
        put(f"Pulse {k}", ribbon([(-50, z - 14), (-34, z - 14), (-34, z + 14), (-34 + w, z + 14), (-34 + w, z - 14), (70, z - 14)], 5.5), bed, 0, 2.2, "v2_cyan", C)
        put(f"Trigger {k}", [(-71, z - 21), (-58, z - 14), (-71, z - 7)], bed, 0, 2.2, "v2_brass", C); put(f"Clear {k}", box(-66, z + 13, 9, 9, 2), bed, 0, 2., "v2_violet", C)
if n == "74":                                          # D型フリップフロップが二つ。左から入力と時計、右へ出力と、反転した出力 (輪)
    C = "Guide018"; bed = front(["225 Control bed"], "y"); house = front(["225 Display housing"], "y"); plt = front(["V2_number plate"], "y"); box = lambda x0, z0, w, h, r=2: [(x + x0, z + z0) for x, z in rrect(w, h, r)]
    put = lambda nm, ring, pl, lo, d, mt, b, hole=None: add(f"{n} {nm}", detail.slab([flat(ring)] + ([flat(hole)[::-1]] if hole else []), pl, lo, d, min(.8, d * .25), 5), mt, b)
    for j in (-1, 1):
        x = j * 41; put(f"Latch {j}", box(x, 324, 44, 100, 4), bed, -.8, 2.6, "v2_ivory", C, box(x, 330, 22, 58, 3)); put(f"Latch bed {j}", box(x, 330, 22, 58, 3), bed, -.8, .4, "v2_black", C)
        put(f"State {j}", box(x, 330 - j * 13, 16, 26, 2), bed, 0, 2., "v2_cyan" if j < 0 else "v2_violet", C)
        for k, z in (("data", 354), ("clock", 292)): put(f"In {k} {j}", box(x - 28, z, 11, 6, 1.5), bed, -.6, 2., "v2_brass", C)
        put(f"Edge {j}", [(x - 21, 284), (x - 9, 292), (x - 21, 300)], bed, 1.5, 1.2, "v2_brass", C)
        put(f"Out {j}", box(x + 28, 354, 11, 6, 1.5), bed, -.6, 2.2, "v2_cyan", C); put(f"Out inverted {j}", detail.disc(5.6, x + 28.4, 292, 20), bed, -.6, 2.2, "v2_cyan", C, detail.disc(3, x + 28.4, 292, 20))
    for i in range(3): put(f"Housing slot {i}", box(19, 403 + (i - 1) * 5.4, 30, 2.2, 1), house, -.4, .9, "v2_steel", C); put(f"Brow vane {i}", box(0, 582.5 + (i - 1) * 5.4, 46, 3, 1.2), plt, -.5, 1.6, "v2_steel", "Guide001")
    plate("V2_octagon helmet B", 5, 45, -22, 5, text(n, 21, 36), "Guide001"); relabel("LTI_V2_L facet cap", "Armour L facet cap G035", f"AM-LG 7274IS{n}", 0)
    drop(*[o.name for o in obs() if o.name.startswith("225 ") and o.name.split(".")[0] not in ("225 Control bed", "225 Display housing", "225 Pilot lamp", "225 Pilot socket")], "Seat no 225", "LTI_V2_octagon helmet B")
if n in ("221", "74"):                                 # 入れ子の角筒。コアでは肩の覆いの下に寝て、振り腕で回って起き、段が伸びる。221 は背中へ、74 は前後を逆にして腕になる
    FLIP = n == "74"; F_ = M.Translation((0, -27, 0)) @ M.Diagonal((1, -1, 1, 1)) if FLIP else M()
    def loft(rs, m=1):                                 # rs=[(幅 x, 高さ z, 角, 筒に沿った位置 y)…] を順につなぐ。両端は閉じる。筒の芯は (XT, ZT)
        bm = bmesh.new(); L_ = [[bm.verts.new((m * (XT + x), y, ZT + z)) for x, z in rrect(w, h, r)] for w, h, r, y in rs]
        for A, B in zip(L_, L_[1:]):
            for i in range(len(A)): bm.faces.new((A[i - 1], A[i], B[i], B[i - 1]))
        bm.faces.new(L_[0]); bm.faces.new(L_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    def shell(w, h, r, y0, y1, t, c=1.6): return [(w - 2 * c, h - 2 * c, r, y0), (w, h, r, y0 + c), (w, h, r, y1 - c), (w - 2 * c, h - 2 * c, r, y1), (w - 2 * t, h - 2 * t, max(.6, r - t), y1), (w - 2 * t, h - 2 * t, max(.6, r - t), y0 + 4)]
    def block(m, x0, x1, y0, y1, z0, z1, c=.8):
        bm = bmesh.ops.create_cube(q := bmesh.new(), size=1) and q; bm.transform(M.Translation((m * (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ M.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=c, segments=2, affect="EDGES", profile=.5); return bm
    def rod(m, r, x0, x1, y, z, seg=32, c=.8):
        bm = bmesh.new(); R_ = [[bm.verts.new((m * x, y + q * cos(2 * math.pi * i / seg), z + q * sin(2 * math.pi * i / seg))) for i in range(seg)] for x, q in ((x0, r - c), (x0 + c, r), (x1 - c, r), (x1, r - c))]
        for A, B in zip(R_, R_[1:]):
            for i in range(seg): bm.faces.new((A[i - 1], A[i], B[i], B[i - 1]))
        bm.faces.new(R_[0]); bm.faces.new(R_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    XT, ZT, Y1, Y2, ZH = (133, 143, 14, -44, 156.5) if FLIP else (133, 157.5, 28, -52, 175)          # 筒の芯、根元の軸と先の軸 (コアの座標 mm)
    up = lambda b: P[88][b] @ P[1][b].inverted()       # コアの座標から、その骨の立ち姿へ
    def part(nm, bm, mt, b): bm.transform(up(b) @ F_); FLIP and bmesh.ops.reverse_faces(bm, faces=bm.faces); return add(f"{n} {nm}", bm, mt, b)
    def jt(nm, b, p, angle=0, slide=(0, 0, 0), a=.6, c=.9): U_ = up(b); joint(nm, b, U_ @ F_ @ V(p), U_.to_3x3() @ V((1, 0, 0)), -angle if FLIP else angle, U_.to_3x3() @ F_.to_3x3() @ V(slide), a, c); return nm
    for m, s_, wall, reach in ((1, "L", "Guide006", (60, 58, 56) if FLIP else (40,)), (-1, "R", "Guide005", (60, 58, 56) if FLIP else (62, 60, 58))):
        p = (m * 109, Y1, ZH); slv = jt(f"Sling sleeve {s_}", wall, p, slide=(m * 18, 0, 0), a=.57, c=.67); shf = jt(f"Sling shaft {s_}", slv, p, slide=(m * 21, 0, 0), a=.57, c=.67)
        lk = jt(f"Sling arm {s_}", shf, p, 180, a=.69, c=.88); tb = jt(f"Tube {s_}", lk, (m * 112, Y2, ZH), -90, a=.69, c=.88)
        part(f"Sling collar {s_}", rod(m, 7.8, 103.5, 105.4, Y1, ZH), "v2_steel", wall); part(f"Sling sleeve {s_}", rod(m, 6.5, 80, 105, Y1, ZH), "v2_violet" if FLIP else "v2_joint", slv); part(f"Sling shaft {s_}", rod(m, 4.4, 79, 106.4, Y1, ZH), "v2_steel", shf)
        bm = bmesh.new(); ring = [(Y1 + 9 * cos(q), ZH + 9 * sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 14)] + [(Y2 + 9 * cos(q), ZH + 9 * sin(q)) for q in np.linspace(math.pi / 2, 3 * math.pi / 2, 14)]
        v_ = [[bm.verts.new((m * x, y, z)) for y, z in ring] for x in (105.6, 111.4)]; bm.faces.new(v_[0]); bm.faces.new(v_[1])
        for i in range(len(ring)): bm.faces.new((v_[0][i - 1], v_[0][i], v_[1][i], v_[1][i - 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len({round(v.co.x, 2) for v in e.verts}) == 1], offset=1.2, segments=2, affect="EDGES", profile=.5); part(f"Sling arm {s_}", bm, "v2_joint", lk)
        for i, y in enumerate((Y1, Y2)): part(f"Sling hub {s_}{i}", rod(m, 6.4, 111, 114, y, ZH, c=.4), "v2_violet", lk if i == 0 else tb)
        W, H, YB = (40, 42, -52) if FLIP else (40, 59, -58); part(f"Tube {s_}", loft(shell(W, H, 6, YB, 28, 1.6 if FLIP else 2.4), m), "v2_ivory", tb); part(f"Tube foot {s_}", loft([(W - 6, H - 6, 4, YB - 2.4), (W - 4, H - 4, 5, YB - 1), (W - 4, H - 4, 5, YB + 1)], m), "v2_black", tb)
        if FLIP:                                       # 指は二枚の板。筒の前後に畳んであり、下の端で半回転して開く
            for k in (-1, 1):
                fb = jt(f"Finger {s_}{k}", tb, (m * XT, YB - 5, ZT + k * 22.2), k * 180, a=.9, c=1.); z0, z1 = sorted((ZT + k * 22.3, ZT + k * 27.7)); t0, t1 = sorted((ZT + k * 27.5, ZT + k * 28.5))
                part(f"Finger {s_}{k}", block(m, XT - 15, XT + 15, YB - 4, -6, z0, z1, 1.4), "v2_ivory", fb); part(f"Finger pad {s_}{k}", block(m, XT - 12, XT + 12, -26, -8, t0, t1, .3), "v2_black", fb)
                part(f"Finger pin {s_}{k}", rod(m, 2.4, XT - 17, XT + 17, YB - 5, ZT + k * 22.2, 20, .5), "v2_violet", tb); part(f"Finger lug {s_}{k}", block(m, XT - 6, XT + 6, YB - 5.6, YB + 1, *sorted((ZT + k * 16.5, ZT + k * 20.9)), .5), "v2_joint", tb)
            q = [(m * (XT + x), y) for x, y in ribbon([(-9, -24), (0, -36), (9, -24)], 4.4)]; bm = bmesh.new(); v_ = [[bm.verts.new((x, y, z)) for x, y in q] for z in (ZT - 22.7, ZT - 21.7)]; bm.faces.new(v_[0]); bm.faces.new(v_[1])      # 時計の縁の印。開くと前を向く
            for i in range(len(q)): bm.faces.new((v_[0][i - 1], v_[0][i], v_[1][i], v_[1][i - 1]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); part(f"Finger edge {s_}", bm, "v2_brass", f"Finger {s_}-1")
        part(f"Tube band {s_}", loft([(W - .2, H - .2, 6, 15), (W + 1.6, H + 1.6, 6.6, 16), (W + 1.6, H + 1.6, 6.6, 22), (W - .2, H - .2, 6, 23)], m), "v2_steel", tb)
        def slot(nm, w, h, y0, y1, mt, b, g, hi):      # 外側の面と、立つと後ろを向く下の面の両方へ
            part(f"{nm} side", block(m, XT + w / 2 - .6, XT + w / 2 + hi, y0, y1, ZT - g, ZT + g, .25), mt, b); part(f"{nm} back", block(m, XT - g, XT + g, y0, y1, ZT - h / 2 - hi, ZT - h / 2 + .6, .25), mt, b)
        slot(f"Tube slot {s_}", W, H, YB + 20, 10, "v2_black", tb, 11 if FLIP else 5.5, .5); part(f"Tube hub {s_}", rod(m, 8, XT + W / 2 - 1, XT + W / 2 + .9, YB + 10, ZT, c=.4), "v2_violet", tb)
        a = tb
        for i, r_ in enumerate(reach):
            w, h, y0, y1 = *((W - 4.8 - 4.4 * i, H - 4.8 - 4.4 * i) if FLIP else (W - 7.6 - 6.8 * i, H - 8 - 7.5 * i)), YB + 5 + 3.5 * i, 25.5 - 1.2 * i; last = i == len(reach) - 1
            b_ = jt(f"Tube {s_}{i + 1}", a, (m * XT, 0, ZT), slide=(0, r_, 0), a=.83 + i * .02, c=.96 + i * .02); a = b_; e = max(1.2, 5 - i)
            part(f"Tube stage {s_}{i}", loft([(w - 2, h - 2, e, y0), (w, h, e, y0 + 1), (w, h, e, y1 - 1.6), (w - 3, h - 3, e, y1)] if last else shell(w, h, e, y0, y1, 1.4 if FLIP else 2.), m), "v2_ivory", b_)
            slot(f"Tube stage slot {s_}{i}", w, h, y0 + 16, y1 - 7, "v2_black", b_, 10 if FLIP else 4.5, .4)
            if last: slot(f"Tube knob {s_}", w, h, y1 - (44 if FLIP else 21), y1 - 9, "v2_violet" if FLIP and m > 0 else "v2_cyan", b_, 8 if FLIP else 6.5, .7 if FLIP else 1.); part(f"Tube cap {s_}", loft([(w - 5, h - 5, 1.2, y1 - .6), (w - 5, h - 5, 1.2, y1 + 1.4), (w - 7, h - 7, 1, y1 + 2.4)], m), "v2_black", b_)
if SRC_ == "82":
    house = front(["82 Display housing"], "y")
    for i in range(3): put(f"Housing slot {i}", box(22, 406.5 + Y + (i - 1) * 5.4, 34, 2.2, 1), house, -.4, .9, "v2_steel", C)
    plt = front(["V2_number plate"], "y")
    for i in range(3): put(f"Brow vane {i}", box(0, 588 + Y + (i - 1) * 6, 44, 3.4, 1.2), plt, -.5, 1.6, "v2_light", "Guide001")
    plate("V2_helmet B", 4, 47, -10, 24, text(n, 21, 40), "Guide001"); relabel("LTI_V2_L cap", "Armour L cap G034", f"AM-LG 7274IS{n}", 0)
    drop(*[o.name for o in obs() if o.name.startswith("82 ") and o.name not in ("82 Adder bank", "82 Adder bank.001", "82 Display housing", "82 Pilot lamp", "82 Pilot socket")], "Seat no 82", "LTI_V2_helmet B")
if SRC_ in ("11", "112"):
    C = {"11": "Guide017", "112": "Guide020"}[SRC_]; bed = front(["V2_motif panel"], "y"); brd = front(["V2_breast display"], "y"); box = lambda x0, z0, w, h, r=2: [(x + x0, z + z0) for x, z in rrect(w, h, r)]
    put = lambda nm, ring, d, mt, b=C, pl=bed, lo=-1., hole=None, st=5: add(f"{n} {nm}", detail.slab([flat(ring)] + ([flat(hole)[::-1]] if hole else []), pl, lo, d, min(.8, abs(d) * .25), st), mt, b)
    circ = lambda nm, x, z, r1, r0, d, mt: put(nm, detail.disc(r1, x, z, 24), d, mt, hole=detail.disc(r0, x, z, 24))
if n == "10":                                          # 三入力 NAND が三組。V字の斜面を三本ずつの線が下り、出口は輪 (反転) になる
    put("Panel back", box(0, 435, 200, 142, 6), -.8, "v2_black", lo=-1.8, st=12)
    for j in (-1, 1):
        q = [(100, 508), (40, 508), (9, 437), (9, 402), (32, 402), (100, 462)]; q = [(j * x, z) for x, z in q]; put(f"Slope {j}", q if j > 0 else q[::-1], 1.6, "v2_ivory")
        for i in range(3):
            w = [(j * x, z) for x, z in ((88 - 15 * i, 501), (83 - 15 * i, 501), (18 + 1 - 0 * i, 415 + 9 * i), (22, 411 + 9 * i))]; put(f"Input {j}{i}", w[::-1] if j < 0 else w, 2.9, "v2_brass", lo=1.)
        circ(f"Inverted out {j}", j * 62, 389, 13, 7.5, 3., "v2_cyan"); put(f"Out stem {j}", box(j * 38, 389, 24, 5, 1), 1.8, "v2_steel")
    put("Gate", box(0, 389, 52, 20, 4), 3.2, "v2_violet"); circ("Inverted out 0", 0, 368, 9.5, 5., 3., "v2_cyan")
    for i in range(3): put(f"Input 0{i}", box((i - 1) * 9, 484, 4, 40, 1), 2., "v2_brass")
    put("Breast blank", box(27, 545, 34, 23, 2), .35, "v2_black", pl=brd, lo=-.8)
    for i in range(3): put(f"Breast slot {i}", box(27, 545 + (i - 1) * 5.6, 26, 2.2, 1), .9, "v2_steel", pl=brd, lo=.1)
    hel = front(["V2_helmet A", "V2_helmet B"], "y", (-20, 664, 30, 704)); put("Brow back", box(5, 684, 25, 21, 2), -2., "v2_black", "Guide001", hel, -4.)
    for i in range(3): put(f"Brow vane {i}", box(5, 684 + (i - 1) * 5.8, 20, 3.2, 1.2), -.4, "v2_steel", "Guide001", hel, -3.)
    plate("V2_helmet B", 7, 49, -30, 13, text(n, 26, 34), "Guide001")
    drop("V2_no 11", "V2_no 11 2", "Seat no 11")
if n == "109":                                         # JとK (反転) の顎が二組。大きな上顎と、輪で折り返す小さな下顎が、立ち上がりで噛む
    put("Panel back", box(0, 353, 204, 110, 6), -.8, "v2_black", lo=-1.8, st=12)
    for j in (-1, 1):                                  # 肩の後ろの羽を肩の球へ留める棒。閉じる間は羽の中へしまう
        d_ = V((0, -18.8, -6.7)); bm = rod(V((j * 184.5, 53, 457)) - d_, V((j * 182, 77.5, 465)) - d_, 2.5); bm.transform(joint(f"Wing stay {j}", "Guide038" if j > 0 else "Guide022", V((j * 181, 74, 464)), d_, slide=d_, a=.25, b=.5)); add(f"109 Wing stay {j}", bm, "v2_steel", f"Wing stay {j}")
    for j in (-1, 1):
        a = lambda pts: [(j * x, z) for x, z in (pts if j > 0 else pts[::-1])]
        put(f"Jaw J {j}", a([(8, 384), (8, 404), (62, 408), (98, 396), (98, 378), (90, 372), (12, 372)]), 2.6, "v2_ivory"); put(f"Jaw J line {j}", a([(14, 397), (14, 401), (60, 404), (92, 394), (92, 390), (60, 399)]), 3.6, "v2_brass", lo=1.5)
        for i in range(4): x = 20 + 19 * i; put(f"Tooth {j}{i}", a([(x - 7, 373), (x, 356), (x + 7, 373)]), 2., "v2_dark")
        put(f"Jaw K {j}", a([(8, 318), (8, 338), (56, 338), (68, 328), (68, 318), (60, 312), (16, 312)]), 2.6, "v2_ivory"); put(f"Jaw K line {j}", box(j * 34, 331, 42, 4, 1), 3.4, "v2_brass", lo=1.5)
        circ(f"Inverted K {j}", j * 84, 323, 12.5, 7., 3., "v2_cyan"); put(f"Hinge {j}", detail.disc(9, j * 92, 352, 24), 3., "v2_violet"); put(f"Rise {j}", a([(40, 343), (46, 353), (52, 343)]), 2.4, "v2_white")
    put("Breast blank", box(26, 445, 40, 26, 2), .35, "v2_black", pl=brd, lo=-.8)
    for i in range(3): put(f"Breast slot {i}", box(26, 445 + (i - 1) * 5.6, 32, 2.2, 1), .9, "v2_steel", pl=brd, lo=.1)
    vis = front(["V2_visor"], "y"); E_ = "Guide002"
    for x in (-24, 24): put(f"Visor blank {x}", detail.disc(12, x, 539.5, 24), .12, "v2_black", E_, vis, -1.2)
    put("Eye rim", detail.disc(11.5, 0, 539.5, 32), 1.8, "v2_steel", E_, vis, -.5, detail.disc(9.2, 0, 539.5, 32)); put("Eye", detail.disc(9, 0, 539.5, 32), 2.6, "v2_cyan", E_, vis, -.5)
    plt = front(["V2_number plate"], "y")
    for i in range(3): put(f"Brow vane {i}", box(0, 591 + (i - 1) * 6, 44, 3.4, 1.2), 1.6, "v2_light", "Guide001", plt, -.5)
    plate("V2_helmet B", 4, 48, -10, 25, text(n, 21, 40), "Guide001")
    drop("V2_no 112", "V2_no 112 2", "Seat no 112", "V2_eye0", "V2_eye1", "Seat eye0", "Seat eye1")
if SRC_ in ("11", "112"):
    relabel("LTI_V2_L facet cap", {"11": "Armour L facet cap G034", "112": "Armour L facet cap G038"}[SRC_], f"AM-LG 7274IS{n}", 0, deep={"11": 1.6, "112": .7}[SRC_])
    drop(*[o.name for o in obs() if o.name.startswith("V2_motif") and o.name != "V2_motif panel"], "LTI_V2_helmet B")
if SRC_ == "182":
    for o in obs():                                    # 首を縮めると胴に当たるので、冠だけを低くして DB の身長にする
        if bone(o) == "Guide001" and n != "32":
            T = S88[bone(o)] @ rest(o); Ti = T.inverted()
            H_, B_ = (510, 480) if n == "132" else (500, 470); Z0 = 520.03 - (drop_ if CAR else 0); H_, B_ = (CAR, Z0 - 50) if CAR else (H_, B_)
            for v in o.data.vertices: p = T @ v.co; p.z = min(p.z, B_ + (p.z - B_) * (H_ - B_) / (Z0 - B_)); v.co = Ti @ p
    C = "Guide006"; YC = -drop_ if CAR else 0; bed = front(["V2_breast face", "V2_breast edge"], "y"); box = lambda x0, z0, w, h, r=2: [(x + x0, z + z0 + YC) for x, z in rrect(w, h, r)]
    put = lambda nm, ring, d, mt, b=C, pl=bed, lo=-1., hole=None, st=4: add(f"{n} {nm}", detail.slab([flat(ring)] + ([flat(hole)[::-1]] if hole else []), pl, lo, d, min(.7, abs(d) * .25), st), mt, b)
    put("Loop bed", box(0, 324, 112, 70, 7), .5, "v2_black"); put("Loop rim", box(0, 324, 116, 74, 9), 1.6, "v2_steel", hole=box(0, 324, 110, 68, 6))
    if n == "132":                                     # 二入力 NAND が四組。入力がゆっくり動いても、上る道と下る道が別なので出口は迷わない
        put("Loop up", ribbon([(-44, 303), (14, 303), (24, 343), (46, 343)], 5), 1.9, "v2_violet", lo=0); put("Loop down", ribbon([(21, 343), (-10, 343), (-19, 306)], 5), 1.9, "v2_ivory", lo=0)
        for i, (x, z) in enumerate(((-40, 348), (-40, 338))): put(f"Input {i}", box(x, z, 16, 5, 1), 2., "v2_brass", lo=0)
        put("Inverted out", detail.disc(6.5, 42, 312, 24), 2.4, "v2_cyan", lo=0, hole=detail.disc(3.6, 42, 312, 24))
        for i in range(4): put(f"Gate {i}", box((i - 1.5) * 15, 281, 9, 5, 1), 1.2, "v2_cyan")
    elif n == "32":                                    # OR が四つ。左から金の入力が二本、右へ水色の出力が一本
        back = front(["Armour back pack G010"], "y", yaw=180); T_ = np.linspace(0, 1, 13)
        for where, pl, b, k, zc, px, pz in (("", bed, C, .66, 324, 26, 16), ("Back ", back, "Guide010", 1., 344, 36, 24)):
            for g, (x, z) in enumerate(((-px, zc + pz), (px, zc + pz), (-px, zc - pz), (px, zc - pz))):
                sh = lambda q: [(x + (-16 + 6 * math.sin(math.pi * t)) * q, z + (17 - 34 * t) * q) for t in T_] + [(x + (-16 + 38 * t) * q, z - 17 * q * (1 - t ** 2.2)) for t in T_[1:]] + [(x + (22 - 38 * t) * q, z + 17 * q * (1 - (1 - t) ** 2.2)) for t in T_[1:-1]]
                for j in (-1, 1): put(f"{where}In {g}{j}", box(x - 17 * k, z + j * 8 * k, 20 * k, 4.6 * k, 1), 1.4, "v2_brass", b, pl, lo=0)
                put(f"{where}Gate {g}", sh(k), 2.4, "v2_joint" if where else "v2_ivory", b, pl, lo=0); put(f"{where}Gate bed {g}", sh(k * .5), 1., "v2_violet", b, pl, lo=1.8); put(f"{where}Out {g}", box(x + 24 * k, z, 12 * k, 5.4 * k, 1), 1.8, "v2_cyan", b, pl, lo=0)
        put("Back rail", box(0, 390, 72, 4, 1.5), 1.2, "v2_steel", "Guide010", back)
    elif CAR:                                          # 八本の流れが四本ずつ二組。金の入口から入り、先で巻いて (反転して) 出る。外側の紫の柵が、組ごとに通す・止める
        back = front(["Armour back pack G010"], "y", yaw=180)
        for where, pl, b, w, zc, h, up in (("", bed, C, 100, 326, 34, 2.), ("Back ", back, "Guide010", 128, 348, 58, 2.4)):
            for g in (-1, 1):
                put(f"{where}Gate {g}", box(g * (w / 2 + 1), zc - 4, 4, h + 14, 1.5), up, "v2_violet", b, pl, lo=0)
                for i in range(4):
                    x = g * (w / 2 - 8 - i * (w - 26) / 7.4); put(f"{where}Lane {g}{i}", box(x, zc, w * .092, h, 2), up, "v2_ivory", b, pl, lo=0); put(f"{where}In {g}{i}", box(x, zc + h / 2 + 4.5, w * .06, 4, 1), up, "v2_brass", b, pl, lo=0)
                    put(f"{where}Curl {g}{i}", detail.disc(w * .038, x, YC + zc - h / 2 - 5.4, 24), up, "v2_cyan", b, pl, lo=0, hole=detail.disc(w * .02, x, YC + zc - h / 2 - 5.4, 24))
        put("Back rail", box(0, 390, 140, 4, 1.5), 1.2, "v2_steel", "Guide010", back)
    else:                                              # 番地で一枚だけを選ぶ。138・139・154・156 は選んだ板が下がり、238 は上がる。154 は十六枚、139・156 は四枚が二組
        N_, G_, A_ = {"138": (8, 1, 3), "238": (8, 1, 3), "139": (4, 2, 2), "156": (4, 2, 2), "154": (16, 1, 4)}[n]; back = front(["Armour back pack G010"], "y", yaw=180)
        for where, pl, b, w, zc, h in (("", bed, C, 100, 318, 40), ("Back ", back, "Guide010", 128, 344, 66)):
            for g in range(G_):
                gw = w / G_ - (8 if G_ > 1 else 0); x0 = (g - (G_ - 1) / 2) * (w / G_); p = gw / N_; sel = {8: 5, 4: 1 + g, 16: 10}[N_]
                for i in range(N_):
                    x = x0 + (i - (N_ - 1) / 2) * p; on = i == sel; dz = (6 if n == "238" else -6) if on else 0
                    put(f"{where}Leaf {g}{i}", box(x, zc + dz, p - max(1.6, p * .16), h, min(2, p * .2)), 1.5 if where else 2., "v2_violet" if on else "v2_ivory", b, pl, lo=-.8 if where else 0)
                    if on: put(f"{where}Out {g}", box(x, zc + dz + (1 if n == "238" else -1) * (h / 2 + 3.2), p - max(1.6, p * .16), 3.4, 1), 1.5 if where else 2., "v2_cyan", b, pl, lo=-.8 if where else 0)
                    if on and n == "156": put(f"{where}Hook {g}", detail.disc(4 if where else 3, x, zc + dz - h / 2 - 9, 20), 1.5, "v2_cyan", b, pl, lo=-.8 if where else 0, hole=detail.disc(2, x, zc + dz - h / 2 - 9, 20))
                if not where:
                    for i in range(A_): put(f"Address {g}{i}", box(x0 + (i - (A_ - 1) / 2) * 11, 351, 8, 4, 1), 2., "v2_brass", lo=0)
            if G_ > 1: put(f"{where}Divider", box(0, zc, 2.6, h + 8, 1), 1.5, "v2_steel", b, pl, lo=-.8 if where else 0)
        put("Back rail", box(0, 384, 140, 4, 1.5), 1.2, "v2_steel", "Guide010", back)
    for sd, k in ((1, "V2_temple plate1"), (-1, "V2_temple plate-1")):
        t = front([k], "y", yaw=sd * 90)
        for i in range(3): put(f"Temple vane {sd}{i}", box(sd * 15, 475.5 + (40 if n == "32" else 0) + (i - 1) * 6, 50, 3, 1.2), 1., "v2_steel", "Guide001", t, -.4)
    for sd, b in ((1, "L"), (-1, "R")):                # 番号札の跡は、縦の通気口にする
        t = front([f"Flank {b} number seat"], "y"); b_ = bone(bpy.data.objects[f"Flank {b} number seat"])
        for i in range(4): put(f"Flank vane {b}{i}", box(sd * 141 + (i - 1.5) * 6, 349.5, 2.6, 15, 1), .8, "v2_steel", b_, t, -.3)
    if CAR:                                            # 股の軸から二股の腕が下り、車輪を両側から持つ。装甲は腕に付いた泥よけ
        def lathe(prof, c, ax, seg=48, cut=None):      # prof=[(半径, 軸方向)…] を軸のまわりに回す (閉じた断面)
            bm = bmesh.new(); u = ax.orthogonal().normalized(); w = ax.cross(u); R_ = []
            for i in range(seg):
                d = u * cos(2 * math.pi * i / seg) + w * sin(2 * math.pi * i / seg); R_.append([bm.verts.new(c + d * (q - (cut if cut and i % 4 == 0 and q > WR - .5 else 0)) + ax * h) for q, h in prof])
            for A, B in zip(R_, R_[1:] + R_[:1]):
                for j in range(len(prof)): bm.faces.new((A[j], A[j - 1], B[j - 1], B[j]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
        def beam(p, q, ax, w, t):                      # p から q への、角を落とした平たい腕
            d = (q - p).normalized(); m = d.cross(ax); L_ = (q - p).length; ring = [(-w * .3, -w / 2), (L_ + w * .3, -w / 2 * .8), (L_ + w / 2 * .8, 0), (L_ + w * .3, w / 2 * .8), (-w * .3, w / 2), (-w / 2, 0)]
            bm = bmesh.new(); v = [[bm.verts.new(p + d * x + m * y + ax * (h * t / 2)) for x, y in ring] for h in (-1, 1)]; bm.faces.new(v[0][::-1]); bm.faces.new(v[1])
            for i in range(6): bm.faces.new((v[0][i - 1], v[0][i], v[1][i], v[1][i - 1]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=1.2, segments=2, affect="EDGES", profile=.5); return bm
        for (k, (_, g, a, a2)), sh in zip(LEGS.items(), ("G062", "G051", "G084", "G073")):
            R3 = M.Rotation(rad(a2 - a), 3, "Z") @ M.Rotation(rad(th), 3, -V((cos(rad(a)), sin(rad(a)), 0))); p0 = SWING[k] - V((0, 0, drop_)); c = p0 + R3 @ (V((sin(rad(a)), -cos(rad(a)), 0)) * WO - V((0, 0, WD))); ax = (R3 @ V((cos(rad(a)), sin(rad(a)), 0))).normalized(); b_ = bone(bpy.data.objects[f"Armour group{g} shin armour {sh}"]); W2 = 15; p1 = p0.lerp(c, .5); og = V((sin(rad(a)), -cos(rad(a)), 0)); E_ = R3 @ (og * SD[0] - V((0, 0, SD[1]))) * EX; c = c + E_; p1 = p1 + E_          # 腕は、畳んだ時に股の部品が下りてくる所を空けて、泥よけの内側から始める
            add(f"{n} Tyre {g}", lathe([(WR, -W2 + 5), (WR, W2 - 5), (WR - 2, W2 - 2), (WR - 6, W2), (WR - 15, W2 - 1), (WR - 15, -W2 + 1), (WR - 6, -W2), (WR - 2, -W2 + 2)], c, ax, 72, 1.6), "v2_black", b_)
            add(f"{n} Wheel rim {g}", lathe([(WR - 14.5, -W2 + 2), (WR - 14.5, W2 - 2), (WR - 17.5, W2 - .5), (WR - 19, W2 - 4), (WR - 19, -W2 + 4), (WR - 17.5, -W2 + .5)], c, ax), "v2_steel", b_)
            add(f"{n} Wheel disc {g}", lathe([(WR - 18.5, -W2 + 5), (WR - 18.5, W2 - 5), (12, W2 - 2), (6, W2 - 2), (6, -W2 + 2), (12, -W2 + 2)], c, ax), "v2_ivory", b_)
            add(f"{n} Axle {g}", lathe([(6.2, -W2 - 8), (6.2, W2 + 8), (4.5, W2 + 9.5), (.5, W2 + 9.5), (.5, -W2 - 9.5), (4.5, -W2 - 9.5)], c, ax, 32), "v2_brass", b_)
            for j in (-1, 1): add(f"{n} Fork {g}{j}", beam(p1 + ax * j * (W2 + 4), c + ax * j * (W2 + 4), ax, 12, 5), "v2_joint", b_)
            for j in (-1, 1): add(f"{n} Fork stud {g}{j}", lathe([(.5, W2 + 1.5), (5, W2 + 1.5), (5, W2 + 14), (3.5, W2 + 15.5), (.5, W2 + 15.5)], p1, ax * j, 24), "v2_steel", b_)      # 腕を泥よけの内側へ留める
            if EX:                                     # 弓の腕。閉じると泥よけの中に収まり、開くと股に残る。上の面に金の二本線
                Ra = lambda q: R3 @ (og * q[0] - V((0, 0, q[1]))); D_ = Ra(SD).normalized(); N_ = D_.cross(ax); N_ = N_ if N_.z > 0 else -N_; ho = bpy.data.objects[f"Armour group{g} shin armour {sh}"]; tn = [(S88[b_] @ rest(ho) @ v.co - p0 - E_).dot(ax) for v in ho.data.vertices]; CT = ax * (min(tn) + max(tn)) / 2; q0 = p0 + E_ + CT + Ra((15, 27.5)); s0 = 35
                def bar(rs, dx=0):                     # rs=[(沿う位置, 幅の半分, 下, 上, 角)…]
                    bm = bmesh.new(); L_ = [[bm.verts.new(q0 + D_ * s_ + ax * (x + dx) + N_ * (y + (lo + hi) / 2)) for x, y in rrect(2 * w, hi - lo, r_)] for s_, w, lo, hi, r_ in rs]
                    for A, B in zip(L_, L_[1:]):
                        for i in range(len(A)): bm.faces.new((A[i - 1], A[i], B[i], B[i - 1]))
                    bm.faces.new(L_[0]); bm.faces.new(L_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
                tube_ = lambda x0, x1, w, t, u=1.6: bar([(x0, w - 1, -t + 1, t - 1, 4), (x0 + 1, w, -t, t, 5), (x1 - 1, w, -t, t, 5), (x1, w - 1, -t + 1, t - 1, 4), (x1, w - u, -t + u, t - u, 3.6), (x0, w - u, -t + u, t - u, 3.6)][:4] + [(x1, w - u, -t + u, t - u, 3.6), (x0 + 2, w - u, -t + u, t - u, 3.6)])
                mid, rt = f"Arch mid {g}", f"Arch arm {g}"; K1 = joint(mid, b_, p0 + E_, ax, slide=-E_ / 2, a=.62, b=1.); K2 = joint(rt, mid, p0 + E_, ax, slide=-E_ / 2, a=.62, b=1.); K2 = P[88][rt] @ S88[b_].inverted()
                def on(nm, bm, mt, b): bm.transform({b_: M(), mid: K1, rt: K2}[b]); add(f"{n} Arch {nm} {g}", bm, mt, b)
                on("sleeve", tube_(s0 + 3, 70, 25, 12.6), "v2_ivory", b_); on("mid", tube_(s0 + 1, 69, 22.8, 10.4), "v2_ivory", mid); on("arm", bar([(s0 - 2, 19, -7, 7, 4), (s0, 20.6, -8.2, 8.2, 5), (67, 20.6, -8.2, 8.2, 5), (68, 19, -7, 7, 4)]), "v2_ivory", rt)
                for j in (-1, 1):
                    for nm, x0, x1, top_, b in (("sleeve", s0 + 6, 68, 12.6, b_), ("mid", s0 + 4, 67, 10.4, mid), ("arm", s0 + 8, 65, 8.2, rt)): on(f"line {nm}{j}", bar([(x0, 2, top_ - .4, top_ + .35, .3), (x1, 2, top_ - .4, top_ + .35, .3)], j * 9), "v2_brass", b)
                    fo = min((o for o in obs() if o.name.startswith("Shoe hip rail foot") and bone(o) == b_), key=lambda o: ((S88[b_] @ rest(o) @ o.data.vertices[0].co) - p0 - E_ - CT - ax * j * 42).length); f0 = sum((S88[b_] @ rest(fo) @ v.co for v in fo.data.vertices), V()) / len(fo.data.vertices); h0 = q0 + D_ * s0; y_ = (h0 - f0).dot(ax); pc = q0 - CT + CT; cx = (f0 - q0).dot(ax); bx = ax * (j * 35.2)
                    P0 = f0 - ax * cx + bx; P1 = h0 + bx; on(f"cheek {j}", beam(P0, P1, ax, 8, 2.2), "v2_joint", rt)
                on("hub", lathe([(6.6, -36), (6.6, 36), (5.2, 37.5), (.5, 37.5), (.5, -37.5), (5.2, -37.5)], q0 + D_ * s0, ax, 40), "v2_violet", rt)
                def cover(x0, x1, lo, hi, c=2.5):      # 股の外側を覆う弓形の板。上は股の輪の前、下は紫の軸の外
                    o0 = p0 + E_ + CT; ln = [(33.5, -26), (38, -14), (41.5, 0), (44, 14), (45.5, 28), (46, 42)]; bm = bmesh.new(); L_ = []
                    for i_, (u, d) in enumerate(ln):
                        A, B = ln[max(0, i_ - 1)], ln[min(len(ln) - 1, i_ + 1)]; tx, ty = B[0] - A[0], B[1] - A[1]; q_ = math.hypot(tx, ty); nx, ny = ty / q_, -tx / q_; w = (min(1, .78 + .11 * i_) if g < 2 else (.5, .5, .58, .76, .92, 1)[i_]) if x1 - x0 > 20 else 1; xm = (x0 + x1) / 2; hw = (x1 - x0) / 2 * w
                        L_.append([bm.verts.new(o0 + ax * (xm + hw * a_) + Ra((u + nx * h, d + ny * h))) for a_, h in ((-1, lo), (-1, hi - c), (-1 + c / hw, hi), (1 - c / hw, hi), (1, hi - c), (1, lo))])
                    for A, B in zip(L_, L_[1:]):
                        for i_ in range(6): bm.faces.new((A[i_ - 1], A[i_], B[i_], B[i_ - 1]))
                    bm.faces.new(L_[0]); bm.faces.new(L_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
                on("cover", cover(-33, 33, 0, 4.5), "v2_ivory", rt)
                for j in (-1, 1): on(f"cover line {j}", cover(j * 9 - 2, j * 9 + 2, 4.2, 5.1, .3), "v2_brass", rt)
                for o in [o for o in obs() if bone(o) == b_ and o.name.startswith(("Rail hip rail", "Shoe hip rail foot"))]: o.vertex_groups[b_].name = rt      # 股の筒に入る棒は、離れていく泥よけでなく弓の付け根が持つ
    if EX if CAR else False:                           # 首は三段の筒。頭の中にしまってあり、頭が上がると下りてくる
        a = "Guide001"
        for i, r_ in enumerate((21, 18.4, 15.8)): c = V((0, 0, 0)); k = f"Neck tube {i}"; K = joint(k, a, V((0, 0, 456)), V((0, 0, 1)), slide=(0, 0, -22), a=.13, b=.45); a = k; bm = lathe([(r_ - 1, 475), (r_, 476), (r_, 502), (r_ - 1, 503), (r_ - 2.2, 503), (r_ - 2.2, 475)], c, V((0, 0, 1)), 48); bm.transform(P[88][k] @ S88["Guide001"].inverted()); add(f"{n} Neck tube {i}", bm, "v2_joint" if i else "v2_steel", k)
    if EX if CAR else False:                           # 泥よけの表。金の二本線が下りて、紫の結び目で一つになり、水色の出口へ
        for (k, (_, g, a, a2)), sh in zip(LEGS.items(), ("G062", "G051", "G084", "G073")):
            t = front([f"Armour group{g} shin armour {sh}"], "y", yaw=a); b_ = bone(bpy.data.objects[f"Armour group{g} shin armour {sh}"]); v = [S88[b_] @ rest(bpy.data.objects[f"Armour group{g} shin armour {sh}"]) @ q.co for q in bpy.data.objects[f"Armour group{g} shin armour {sh}"].data.vertices]; w = [(M.Rotation(rad(-a), 3, "Z") @ q) for q in v]; X0 = sum(min(q.x for q in w) for _ in (0,)) / 2 + max(q.x for q in w) / 2; print("DERIVE fender", g, round(X0), [round(f_(q.z for q in w)) for f_ in (min, max)])
            for j in (-1, 1): put(f"Fender line {g}{j}", box(X0 + j * 9, 89, 4, 46, 1.5), .35, "v2_brass", b_, t, lo=-.4)
            put(f"Fender knot {g}", box(X0, 60, 34, 10, 3), .5, "v2_violet", b_, t, lo=-.4); put(f"Fender out {g}", box(X0, 48, 26, 9, 3), .8, "v2_cyan", b_, t, lo=-.4)
    for g, k, yaw in () if CAR else ((0, "G051", -53.6), (1, "G062", 53.6), (2, "G073", -126.4), (3, "G084", 126.4)):      # 外側を下る二本の導きと、上下二つの爪。出口は輪
        t = front([f"Armour group{g} shin armour {k}"], "y", yaw=yaw); b_ = bone(bpy.data.objects[f"Armour group{g} shin armour {k}"])
        for j in (-1, 1): put(f"Shin rail {g}{j}", box(j * 25, 98, 5, 64, 2), .4, "v2_brass", b_, t)
        if n == "132": put(f"Shin pawl {g}", box(0, 88, 22, 14, 3), .5, "v2_violet", b_, t); put(f"Shin step {g}", box(0, 104, 36, 5, 1.5), .6, "v2_dark", b_, t)
        put(f"Shin out {g}", detail.disc(8, 0, 66, 24), .4, "v2_cyan", b_, t, hole=detail.disc(4.6, 0, 66, 24))
    o = bpy.data.objects["LTI_V2_brow"]; T = S88[bone(o)] @ rest(o); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (T @ f.calc_center_median()).x > -8], context="FACES"); bm.to_mesh(o.data); bm.free()      # ロゴだけ残す
    plate("V2_brow", -5, 46, -81, -48, text(n, 23, 47), "Guide001"); relabel("Flank L part code", "Flank L cheek", f"AM-LG 7274IS{n}", 0, deep=.9)
    drop("V2_no 182", "Seat no 182", "V2_number window", "V2_temple no1", "V2_temple no-1", "Flank L serial", "Flank R serial", *[o.name for o in obs() if o.name.split(" | ")[-1].startswith(("V2_C0", "V2_C1", "V2_C2", "V2_term"))])
if n == "04": exec(compile((HERE / "unit04.py").read_text("utf8"), "unit04.py", "exec"))
arm.name = arm.data.name = f"7274IS{n}"
import finish; finish.apply(SRC_, n, set(obs()) - set(new), rest)      # 配布済みの版にある表面の仕上げを移す
# ---- 検査：足した部品だけを、ほかの全部品と全88コマで比べる
mm = []
for o in obs(): me = o.data.copy(); me.transform(rest(o)); q = bpy.data.objects.new("chk " + o.name, me); q["bone"] = bone(o); mm.append((o, q))
class U: parts = [q for _, q in mm]; links = set()
MOUNT = ("V2_door1", "V2_door-1", "Armour L shin armour G075", "Armour R shin armour G056", "393 Control bed", "393 Display housing", "V2_motif panel", "82 Adder bank", "82 Adder bank.001", "82 Display housing", "V2_number plate", "Armour R cap G020", "Armour L cap G034", "Armour pelvis plate G049", "V2_breast display", "V2_visor", "EdgeVisor plate", "V2_helmet A", "V2_helmet B", "Armour L cap G038", "Armour L facet cap G034", "Armour L facet cap G038", "Armour back pack G010", "V2_brow", "V2_breast face", "V2_breast edge", "V2_temple plate1", "V2_temple plate-1", "Flank L number seat", "Flank R number seat", "Flank L cheek", "Armour group0 shin armour G051", "Armour group1 shin armour G062", "Armour group2 shin armour G073", "Armour group3 shin armour G084")      # 足した部品を留めている、元からある部品
old = gclash.clash(U, P, range(1, 89), {q for o, q in mm if o.name in MOUNT}); partner = {x for k in old for x in k}
hit = gclash.clash(U, P, list(P), {q for o, q in mm if o in new}); r = max((P[1][q["bone"]] @ v.co - V((0, 0, 174.7))).length for o, q in mm if o in new for v in q.data.vertices)
nn = {o.name for o in new}; [print("DERIVE meets", " | ".join(x[4:] for x in k), len(v), min(v), max(v)) for k, v in hit.items() if n in ("221", "74", "32", "04") and len({x[4:] for x in k} & nn) == 1 and {bone(bpy.data.objects[x[4:]]) for x in k}.__len__() == 2]
lab = [(o.name, [m.name for m in o.data.materials]) for o in obs() if "LTI" in o.name]
print("DERIVE far", sorted(((round(max((P[1][q["bone"]] @ v.co - V((0, 0, 174.7))).length for v in q.data.vertices), 2), o.name) for o, q in mm if o in new), reverse=True)[:6]); print("DERIVE", json.dumps(dict(unit=n, source=SRC_, parts=len(mm), tris=sum(len(p.vertices) - 2 for o, _ in mm for p in o.data.polygons), newRadius=round(r, 2), inherited=len(hit), clash={" | ".join(k): sorted(v) for k, v in hit.items() if not all(x in partner or x[4:] in {o.name for o in new} for x in k)}, ink=lab), ensure_ascii=False))
for _, q in mm: bpy.data.objects.remove(q)
import re
for q in [*obs(), *bpy.data.materials, *arm.data.bones, *[o.data for o in obs()]]:       # 名前に残る土台の機番を、この機番へ
    k = re.sub(rf"(?<!\d){SRC_}(?!\d)", n, q.name)
    if k != q.name: q.name = k
kit.vrm(arm, n)
D = HERE.parent / "out" / f"7274IS{n}A"; D.mkdir(exist_ok=True); sc.frame_set(88); dg = bpy.context.evaluated_depsgraph_get(); z = [(o.evaluated_get(dg).matrix_world @ v.co).z * 1000 for o in obs() for v in o.evaluated_get(dg).data.vertices]; print("DERIVE height", round(min(z), 2), round(max(z), 2)); sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(D / f"7274IS{n}A-jointed.blend"), compress=True)
