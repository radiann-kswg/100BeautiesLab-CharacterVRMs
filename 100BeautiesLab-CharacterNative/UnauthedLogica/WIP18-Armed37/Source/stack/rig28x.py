"""blender -b --factory-startup -P rig28x.py   284・285 を剛体の骨に組み、合体とコアの出し入れを焼き込んで rig28x.blend に保存する"""
import pathlib, sys, time, json
sys.argv = ["x", "--"]
exec((pathlib.Path(__file__).resolve().parent / "armed.py").read_text("utf8"))
from collections import defaultdict
from mathutils import Quaternion
S_ = lambda a, b, f: (lambda x: x * x * (3 - 2 * x))(min(max((f - a) / (b - a), 0), 1))
def hump(f, a, b, c, d): return S_(a, b, f) - S_(c, d, f)
ACTS = {                                             # 動作名: (コマ数, コマ→timeline の引数)
    "Fuse_284_285": (241, lambda f: dict(t=(f - 1) / 240)),
    "CoreTray_Solo": (205, lambda f: dict(t=0, o5=hump(f, 1, 37, 169, 205), o4=hump(f, 1, 37, 169, 205), c5=600 * hump(f, 33, 88, 118, 173), c4=600 * hump(f, 33, 88, 118, 173))),
    "Arms_Solo": (97, lambda f: dict(t=0, cy=(f - 1) / 96)), "Arms_Docked": (97, lambda f: dict(t=1, cy=(f - 1) / 96)),
    "CoreTray_Docked": (289, lambda f: dict(t=1, o5=hump(f, 1, 25, 109, 133), c5=600 * hump(f, 25, 55, 79, 109), tl=hump(f, 133, 157, 265, 289), o4=hump(f, 157, 181, 241, 265), c4=600 * hump(f, 181, 205, 217, 241))),
}
offset = V((0, 0, 0)); T0 = time.time()
def build(tag, **a):                                 # 部品の鍵 → (物体, 基準点込みの行列, 頂点)
    global g, col, n
    n = tag; g = col = group(tag); timeline(**a); lo = PAIR[tag][0]; c = defaultdict(int); out = {}
    for o in col.objects:
        k = ("285" if o in lo else "284") + " " + nm(o); c[k] += 1; pts = [v.co.copy() for v in o.data.vertices] if o.type == "MESH" else [V(p.co[:3]) for p in o.data.splines[0].points]
        out[(k, c[k])] = (o, o.matrix_basis @ M.Translation(pts[0]), [p - pts[0] for p in pts])
    return out
def drop(tag):
    for o in list(bpy.data.collections[tag].objects): d = o.data; bpy.data.objects.remove(o); d.users or (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.curves).remove(d)
    bpy.data.collections.remove(bpy.data.collections[tag]); PAIR.pop(tag)
import os, pickle
rest = build("REST", t=0); JOB = os.environ.get("JOB"); jobs = [(act, f) for act, (N, _) in ACTS.items() for f in range(1, N + 1)]
if JOB:                                              # 姿勢の標本を分担して採り、別の Blender へ渡す
    ONLY = os.environ.get("ONLY"); worst, out = pickle.load(open(HERE / f"job{JOB}.pkl", "rb")) if ONLY else (0, {})   # ONLY=動作名の頭: その動作だけ採り直す
    for act, f in jobs[int(JOB)::3]:
        if ONLY and not act.startswith(ONLY): continue
        cur = build("F", **ACTS[act][1](f)); assert cur.keys() == rest.keys(), set(cur) ^ set(rest)
        worst = max([worst] + [(a - b).length for k, (o, m, p) in cur.items() for a, b in zip(p, rest[k][2])]); out[(act, f)] = {k: [tuple(r) for r in (m @ rest[k][1].inverted())] for k, (o, m, p) in cur.items()}; drop("F")
    pickle.dump((worst, out), open(HERE / f"job{JOB}.pkl", "wb")); sys.stdout.flush(); os._exit(0)
J = [pickle.load(open(HERE / f"job{i}.pkl", "rb")) for i in range(3)]; worst = [max(j[0] for j in J)]; ALL = {k: v for j in J for k, v in j[1].items()}; MOV = {k: [M(ALL[q][k]) for q in jobs] for k in rest}
print("RIGID worst mm", worst[0], "parts", len(rest))
# 同じ動きの部品を一本の骨へまとめる
RULE = {"284": [("True (?!neck).*|Gorget|Ear bracket|Lid|Crown.*|Face.*|Visor|Eye", "head"), ("True neck|Neck.*", "neck"), ("Barrel|Muzzle|Bore|Out|Band", "*Hand"), ("Breech|Sleeve|Elbow|Fold.*", "*LowerArm"), ("Arm (sleeve|rod)|Upper arm", "*UpperArm"), ("Arm link|Shoulder.*|Pauldron.*|Stack.*|Product high", "*Shoulder"), ("Thigh clamp|Waist lock|Lock bearing|Knee.*|Shin.*", "*LowerLeg"), ("Hip|Thigh.*|Bus", "*UpperLeg"), ("Sole|Boot", "*Foot"), ("Pelvis|Hip slide", "hips")],
        "285": [("Head|Visor|Eye|Ear|Groove|Crest|Pack (cover|inset|vent|bolt|sole|arm)", "head"), ("Neck", "neck"), ("Blade.*|Spine|Heat.*", "*Hand"), ("Forearm|Elbow", "*LowerArm"), ("Arm.*|Strut.*|Spine rod|Upper arm|Leaf.*", "*UpperArm"), ("Shoulder.*", "*Shoulder"), ("Skirt.*|Product low|Girdle.*|Latch.*|Pelvis", "hips"), ("Hip|Thigh.*", "*UpperLeg"), ("Knee.*|Shin.*|Brace|Brace pin|Shelf.*", "*LowerLeg"), ("Sole|Boot|Heel|Ankle.*|Brace foot", "*Foot")]}
import re
def host(k):                                         # 部品 → 受け持つ人型の骨。左右も分ける
    h = next((h for r, h in RULE[k[0][:3]] if re.fullmatch(r, k[0][4:])), "chest"); o = rest[k][0]; return h.replace("*", "left" if sum((o.matrix_basis @ V(q)).x for q in o.bound_box) > 0 else "right")
grp = defaultdict(list)
for k, L in MOV.items(): grp[(k[0][:3], host(k), tuple(tuple(round(x, 1) for x in (*(m @ V((0, 0, 0))), *(m @ V((900, 0, 0))), *(m @ V((0, 0, 900))))) for m in L[::4]))].append(k)
n = "REST"; g = col = bpy.data.collections["REST"]; UP = PAIR["REST"][1]
def lamp(o, name, src): m = bpy.data.materials.get(name) or src.copy(); m.name = name; o.data.materials[0] = m
for (k, c), (o, _, _) in rest.items():               # 合図の灯は、桁ごとに別の材質にして表情で点ける
    if k[4:] == "Product high": lamp(o, f"High{(c - 1) % 4}", T)
    elif k[4:] == "Product low": lamp(o, f"Low{(c - 1) % 4}", T)
    elif k[4:] == "Heat line": lamp(o, "Heat", B)
dress(list(col.objects)); rev = {o: k for k, (o, _, _) in rest.items()}
arm = bpy.data.objects.new("284_285_rig", bpy.data.armatures.new("284_285_rig")); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); BN = {}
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
    o = bpy.context.object; o.data = o.data.copy() if o.data.users > 1 else o.data; o.data.transform(o.matrix_basis); o.matrix_basis = M(); o.name = o.data.name = b; o.vertex_groups.new(name=b).add(range(len(o.data.vertices)), 1.0, "REPLACE"); o.parent = arm; o.modifiers.new("Rig", "ARMATURE").object = arm
i0 = 0; arm.animation_data_create()
for act, (N, fn) in ACTS.items():
    a = bpy.data.actions.new(act); a.use_fake_user = True; arm.animation_data.action = a
    for ks in grp.values():
        k = ks[0]; pb = arm.pose.bones[BN[k]]; pb.rotation_mode = "QUATERNION"; R0 = arm.data.bones[BN[k]].matrix_local; qp = None; L = MOV[k][i0:i0 + N]
        if act != "Fuse_284_285" and False: continue
        for f, m in enumerate(L, 1):
            lm = R0.inverted() @ m @ R0; q = lm.to_quaternion(); q = -q if qp and q.dot(qp) < 0 else q; qp = q; pb.location, pb.rotation_quaternion = lm.to_translation(), q
            pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
    i0 += N
arm.animation_data.action = bpy.data.actions["Fuse_284_285"]; sc.render.fps = 24; sc.frame_end = 241
print("BONES", len(grp), "TRIS", sum(len(p.vertices) - 2 for o in arm.children for p in o.data.polygons), "sec", round(time.time() - T0))
(HERE / "rig28x.json").write_text(json.dumps({"parts": len(rest), "bones": len(grp), "rigid_worst_mm": worst[0], "part_bone": {f"{k[0].replace(' ', '_')}_{k[1]}": v for k, v in BN.items()}, "actions": {k: v[0] for k, v in ACTS.items()}}, indent=1)); bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "rig28x.blend"))
