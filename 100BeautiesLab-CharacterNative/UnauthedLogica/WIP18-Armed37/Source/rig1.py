"""blender -b --factory-startup -P rig1.py -- 241   単体の武装姿を剛体の骨に組み、コアの出し入れと武装の動きを焼き込んで rig-241.blend に保存する"""
import pathlib, sys, time, json
UNIT = sys.argv[-1]; sys.argv = ["x", "--"]
exec((pathlib.Path(__file__).resolve().parent / "armed.py").read_text("utf8")); exec((HERE / "fleet.py").read_text("utf8")); MAKE, POSE, RULES = BODY[UNIT]
from collections import defaultdict
from mathutils import Quaternion
S_ = lambda a, b, f: (lambda x: x * x * (3 - 2 * x))(min(max((f - a) / (b - a), 0), 1))
def hump(f, a, b, c, d): return S_(a, b, f) - S_(c, d, f)
ACTS = {
    "CoreTray": (205, lambda f: dict(op=hump(f, 1, 37, 169, 205), core=600 * hump(f, 33, 88, 118, 173))),
    "Arms": (97, lambda f: dict(cy=(f - 1) / 96)),
}
def timeline(op=0, core=0, cy=None):
    global OPEN, CORE, CY
    OPEN, CORE, CY = op, core, cy; MAKE(); OPEN = CORE = 0; CY = None
offset = V((0, 0, 0)); T0 = time.time()
def build(tag, **a):                                 # 部品の鍵 → (物体, 基準点込みの行列, 頂点)
    global g, col, n
    n = tag; g = col = group(tag); timeline(**a); c = defaultdict(int); out = {}
    for o in col.objects:
        k = UNIT + " " + nm(o); c[k] += 1; pts = [v.co.copy() for v in o.data.vertices] if o.type == "MESH" else [V(p.co[:3]) for p in o.data.splines[0].points]
        out[(k, c[k])] = (o, o.matrix_basis @ M.Translation(pts[0]), [p - pts[0] for p in pts])
    return out
def drop(tag):
    for o in list(bpy.data.collections[tag].objects): d = o.data; bpy.data.objects.remove(o); d.users or (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.curves).remove(d)
    bpy.data.collections.remove(bpy.data.collections[tag])
import os, pickle
rest = build("REST"); JOB = os.environ.get("JOB"); jobs = [(act, f) for act, (N, _) in ACTS.items() for f in range(1, N + 1)]
if JOB:                                              # 姿勢の標本を分担して採り、別の Blender へ渡す
    ONLY = os.environ.get("ONLY"); worst, out = pickle.load(open(HERE / f"job-{UNIT}-{JOB}.pkl", "rb")) if ONLY else (0, {})   # ONLY=動作名の頭: その動作だけ採り直す
    for act, f in jobs[int(JOB)::3]:
        if ONLY and not act.startswith(ONLY): continue
        cur = build("F", **ACTS[act][1](f)); assert cur.keys() == rest.keys(), set(cur) ^ set(rest)
        worst = max([worst] + [(a - b).length for k, (o, m, p) in cur.items() for a, b in zip(p, rest[k][2])]); out[(act, f)] = {k: [tuple(r) for r in (m @ rest[k][1].inverted())] for k, (o, m, p) in cur.items()}; drop("F")
    pickle.dump((worst, out), open(HERE / f"job-{UNIT}-{JOB}.pkl", "wb")); sys.stdout.flush(); os._exit(0)
J = [pickle.load(open(HERE / f"job-{UNIT}-{i}.pkl", "rb")) for i in range(3)]; worst = [max(j[0] for j in J)]; ALL = {k: v for j in J for k, v in j[1].items()}; MOV = {k: [M(ALL[q][k]) for q in jobs] for k in rest}
print("RIGID worst mm", worst[0], "parts", len(rest))
# 同じ動きの部品を一本の骨へまとめる
import re
def host(k):                                         # 部品 → 受け持つ人型の骨。左右も分ける
    h = next((h for r, h in RULES if re.fullmatch(r, k[0].split(" ", 1)[1])), "chest"); o = rest[k][0]; return h.replace("*", "left" if sum((o.matrix_basis @ V(q)).x for q in o.bound_box) > 0 else "right")
grp = defaultdict(list)
for k, L in MOV.items(): grp[(UNIT, host(k), tuple(tuple(round(x, 1) for x in (*(m @ V((0, 0, 0))), *(m @ V((900, 0, 0))), *(m @ V((0, 0, 900))))) for m in L[::4]))].append(k)
n = "REST"; g = col = bpy.data.collections["REST"]; UP = set(); NUM = UNIT
def lamp(o, name, src): m = bpy.data.materials.get(name) or src.copy(); m.name = name; o.data.materials[0] = m
OUTS = sorted((k for k in rest if k[0].split(" ", 1)[1] == "Out" and rest[k][0].data.materials[0] in (T, RD) and max((m.translation - MOV[k][205].translation).length for m in MOV[k][205:]) > 1), key=lambda k: (rest[k][0].matrix_basis @ V(rest[k][0].bound_box[0])).x)
for k in rest:                                       # 選ばれていない出口は、暗いまま
    if k[0].split(" ", 1)[1] == "Out" and k not in OUTS and rest[k][0].data.materials[0] == T: lamp(rest[k][0], "OutIdle", T)
for i, k in enumerate(OUTS): lamp(rest[k][0], f"Out{i}", rest[k][0].data.materials[0])   # 砲口の灯は左から番号を振り、撃つ順に点ける
if not OUTS:                                        # 砲の無い機体は、刃の熱線を腕ごとに点ける
    HOT = [k for k in rest if k[0].split(" ", 1)[1] == "Heat" and rest[k][0].data.materials[0] == B]
    for k in HOT: lamp(rest[k][0], f"Heat{int((rest[k][0].matrix_basis @ V(rest[k][0].bound_box[0])).x > 0)}", B)
    OUTS = [0, 1] if HOT else []
RAW = list(col.objects); dress(RAW[:])
import math; exec((HERE / "rich.py").read_text("utf8")); exec((HERE / "tank.py").read_text("utf8")); (tank if len(UNIT) == 4 else rich)(RAW, UNIT); UNIT in ("10", "221") and (exec((HERE / "plus.py").read_text("utf8")), plus(RAW, UNIT))
for o in col.objects:                                # 本物のコア（約8〜11万）を入れても25万に収まるよう、小物の面取りは一段、本体の細い面取りは二段
    q = o.modifiers.get("Chamfer") if o.type == "MESH" else None
    if q and q.segments < 6: q.segments = 1 if o in ROOT or q.width < 3 or nm(o) in ("Bore", "Hub", "Cap", "Intake", "Barrel") else 2; o in ROOT and nm(o) in ("Collar ring", "Boss", "Pin", "Race in", "Rim in", "Gun ring") and o.modifiers.remove(q)
    elif q: q.segments = 2 if o in ROOT or "vent" in nm(o) else 5 if re.match("TS (head|front|deck|breech|cover|foot|hull|leaf|fender)$", nm(o)) else 3
    if o.type == "CURVE": o.data.bevel_resolution = 1 if o.data.bevel_depth < 10 else 2
    if o.type == "MESH" and nm(o) in ("Bolt", "Screw") and len(o.data.polygons) == 12:   # 八角の頭にする
        P_ = [v.co for v in o.data.vertices]; r_, z0_, z1_ = max(p.x for p in P_), min(p.z for p in P_), max(p.z for p in P_); m_0 = o.data.materials[0]; bm = bmesh.new()
        lo_, hi_ = ([bm.verts.new((r_ * cos(TAU * i / 8), r_ * sin(TAU * i / 8), z)) for i in range(8)] for z in (z0_, z1_)); bm.faces.new(hi_); bm.faces.new(lo_[::-1]); [bm.faces.new((lo_[i], lo_[(i + 1) % 8], hi_[(i + 1) % 8], hi_[i])) for i in range(8)]
        me = bpy.data.meshes.new("Bolt"); bm.to_mesh(me); bm.free(); me.materials.append(m_0); o.data = me
if len(UNIT) == 4:
    m_ = {A: W, D: S, G: S, B: GO, P: RD, T: RD}
    for o in col.objects: o.data.materials and o.data.materials[0] in m_ and o.data.materials.__setitem__(0, m_[o.data.materials[0]])
if os.environ.get("PROF"):                           # 部品名ごとの三角形
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); C_ = defaultdict(lambda: [0, 0])
    for o in col.objects: m = o.evaluated_get(dg).to_mesh(); q = C_[("+" if o in ROOT else "") + nm(o)]; q[0] += sum(len(p.vertices) - 2 for p in m.polygons); q[1] += 1; o.evaluated_get(dg).to_mesh_clear()
    print("PROF", UNIT, sorted(((v, *q) for v, q in C_.items()), key=lambda t: -t[1])[:26]); sys.stdout.flush(); os._exit(0)
rev = {o: k for k, (o, _, _) in rest.items()}
arm = bpy.data.objects.new("rig", bpy.data.armatures.new("rig")); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); BN = {}
for ks in grp.values():
    big = max(ks, key=lambda k: rest[k][0].dimensions.length); nm_ = big[0].replace(" ", "_") + f"_{big[1]}"; b = arm.data.edit_bones.new(nm_); p = sum(((rest[big][0].matrix_basis @ V(q)) for q in rest[big][0].bound_box), V((0, 0, 0))) / 8; b.head = p; b.tail = p + V((0, 0, 60))
    for k in ks: BN[k] = nm_
bpy.ops.object.mode_set(mode="OBJECT")
for (u, h, _), ks in grp.items(): arm.data.bones[BN[ks[0]]]["host"] = h
parts = defaultdict(list)
for o in col.objects: parts[BN[rev[ROOT.get(o, o)]]].append(o)
for b, os_ in parts.items():                         # 骨ごとに一つの物体へまとめ、重み 1.0 で付ける
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.convert(target="MESH"); 
    if len(os_) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.data = o.data.copy() if o.data.users > 1 else o.data; o.data.transform(o.matrix_basis); o.matrix_basis = M(); o.name = o.data.name = b; o.vertex_groups.new(name=b).add(range(len(o.data.vertices)), 1.0, "REPLACE"); o.parent = arm; o.modifiers.new("Rig", "ARMATURE").object = arm; o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=radians(23.5))
i0 = 0; arm.animation_data_create()
for act, (N, fn) in ACTS.items():
    a = bpy.data.actions.new(act); a.use_fake_user = True; arm.animation_data.action = a
    for ks in grp.values():
        k = ks[0]; pb = arm.pose.bones[BN[k]]; pb.rotation_mode = "QUATERNION"; R0 = arm.data.bones[BN[k]].matrix_local; qp = None; L = MOV[k][i0:i0 + N]
        for f, m in enumerate(L, 1):
            lm = R0.inverted() @ m @ R0; q = lm.to_quaternion(); q = -q if qp and q.dot(qp) < 0 else q; qp = q; pb.location, pb.rotation_quaternion = lm.to_translation(), q
            pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
    i0 += N
arm.animation_data.action = bpy.data.actions["Arms"]; sc.render.fps = 24; sc.frame_end = 97
print("BONES", len(grp), "TRIS", sum(len(p.vertices) - 2 for o in arm.children for p in o.data.polygons), "sec", round(time.time() - T0))
(HERE / f"rig-{UNIT}.json").write_text(json.dumps({"parts": len(rest), "bones": len(grp), "rigid_worst_mm": worst[0], "peak": [max(range(97), key=lambda f: (lambda d: d if d > 5 else 0)(abs(MOV[k][205 + f].translation.y - MOV[k][205].translation.y))) / 96 or .16 + .68 * i / max(len(OUTS) - 1, 1) for i, k in enumerate(OUTS) if type(k) is tuple], "pose": POSE, "outs": len(OUTS), "part_bone": {f"{k[0].replace(' ', '_')}_{k[1]}": v for k, v in BN.items()}, "actions": {k: v[0] for k, v in ACTS.items()}}, indent=1)); bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f"rig-{UNIT}.blend"))
