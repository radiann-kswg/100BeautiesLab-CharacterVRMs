"""新規37機の通常姿とコアを作る共通部品。mm、正面 -Y、原点はコアの中心。
部品はコアの形で作り、骨の回転と直動だけで立ち姿へ動かす (1部品1骨、拡縮なし)。"""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix as M, Vector as V, Euler
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
from pathlib import Path
R, GAP, F0, F1 = 173.6, 1.2, 1, 88
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
FONT = str(HERE / "PenchantManufacture-zero-numeral.otf")      # 0 は numeral-zero (デザインシステムの刻印)
rad, sin, cos = math.radians, math.sin, math.cos
PAL = dict(ivory=((.8157, .7765, .6706), .03, .55), dark=((.0431, .051, .0667), .18, .6), joint=((.1059, .1216, .149), .36, .45), steel=((.2745, .3137, .3647), .48, .35),
           brass=((.4863, .2549, .0471), .48, .35), gold=((1., .3216, .0471), 0., .4), cyan=((.0353, .651, .7922), 0., .4), violet=((.319, .102, .658), .05, .45), ink=((.0189, .0135, .0104), 0., .5), black=((.008, .008, .012), .12, .4), light=((.486, .525, .553), .06, .5))
META = {}                                              # 後から彫り込むための控え (輪郭と、平面から面への写し方)
def mat(k):
    m = bpy.data.materials.get(k)
    if m: return m
    c, me, ro = PAL[k]; m = bpy.data.materials.new(k); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value = (*c, 1); p["Metallic"].default_value = me; p["Roughness"].default_value = ro; m.diffuse_color = (*c, 1)
    if k == "cyan": p["Emission Color"].default_value = (*c, 1); p["Emission Strength"].default_value = .6
    return m

class Unit:
    def __init__(s, n): s.n, s.bones, s.parts, s.links = n, {}, [], set()
    def trunk(s, sp, ch): s.bone("hips"); s.bone("spine", "hips", pivot=sp); s.bone("chest", "spine", pivot=ch)
    def bone(s, name, parent=None, fn=None, pivot=(0, 0, 0)):       # fn(u) -> 親に対する 4x4 (コアで単位行列)
        s.bones[name] = (parent, fn or (lambda u: M.Identity(4)), V(pivot)); return name
    def D(s, u):
        out = {}
        for k, (p, fn, _) in s.bones.items(): out[k] = (out[p] if p else M.Identity(4)) @ fn(u)
        return out
    def add(s, name, bm, m, bone, smooth=35, tf=None):
        tag = META.pop(id(bm), None)
        if tf: bm.transform(tf)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=rad(smooth)); me.materials.append(mat(m))
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o["bone"] = bone; s.parts.append(o)
        if tag:                                        # tag=(種類, 控え, 厚み)
            k = f"{name}#{len(META)}"; META[k] = tag[1]; o[tag[0]] = k
            if tag[0] == "patch": o["patch_t"] = tag[2]
            if tf: o["tf"] = [q for w in tf for q in w]
        return o

def ease(u, a, b): x = min(1, max(0, (u - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10)
def slide(v, a, b): v = V(v); return lambda u: M.Translation(v * ease(u, a, b))
def spin(p, axis, deg, a, b): p = V(p); return lambda u: M.Translation(p) @ M.Rotation(rad(deg) * ease(u, a, b), 4, V(axis)) @ M.Translation(-p)
def about(p, axis, ang): p = V(p); return M.Translation(p) @ M.Rotation(ang, 4, V(axis)) @ M.Translation(-p)
def path(keys, u):                                    # [(u, (値...)), ...] を滑らかにつなぐ (単調3次)
    t = np.array([k[0] for k in keys], float); y = np.array([k[1] for k in keys], float); u = min(max(u, t[0]), t[-1])
    h = np.diff(t); d = np.diff(y, axis=0) / h[:, None]; g = np.zeros_like(y)
    for i in range(1, len(t) - 1):
        a, b = d[i - 1], d[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(all="ignore"): g[i] = np.where(a * b > 0, (w1 + w2) / (w1 / a + w2 / b), 0)
    i = min(len(h) - 1, int(np.searchsorted(t, u, "right")) - 1); x = (u - t[i]) / h[i]
    return (2*x**3 - 3*x**2 + 1) * y[i] + (x**3 - 2*x**2 + x) * h[i] * g[i] + (3*x**2 - 2*x**3) * y[i+1] + (x**3 - x**2) * h[i] * g[i+1]

# ---- 形
def sph(az, po): az, po = rad(az), rad(po); return V((sin(po) * cos(az), sin(po) * sin(az), cos(po)))
def dense(pts, step):
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = max(1, math.ceil((b - a).length / step)); out += [a.lerp(b, i / n) for i in range(n)]
    return out
def inset(P, d):
    n = len(P); out = []
    for i in range(n):
        e0 = (P[i] - P[i - 1]).normalized(); e1 = (P[(i + 1) % n] - P[i]).normalized(); n0, n1 = V((-e0.y, e0.x)), V((-e1.y, e1.x)); b = n0 + n1
        out.append(P[i] + b * (d / max(.35, b.dot(n0))) if b.length > 1e-6 else P[i] + n0 * d)
    return out
def patch(dirs, t=4., b=1.2, r=None, floor=None, step=7.):
    """球面の板。dirs=輪郭の方向、t=厚み。floor(p)->点 を渡すと内側の面をそこへ置く。"""
    r = r or R; c = sum((V(d).normalized() for d in dirs), V()).normalized(); x = c.orthogonal().normalized(); y = c.cross(x)
    def to2(d): d = V(d).normalized(); a = math.acos(max(-1, min(1, d.dot(c)))); q = V((d.dot(x), d.dot(y))); return q.normalized() * a * r if a > 1e-9 else V((0, 0))
    def to3(q):
        a = q.length / r
        if a < 1e-9: return c.copy()
        q = q.normalized(); return c * cos(a) + (x * q.x + y * q.y) * sin(a)
    P = dense([to2(d) for d in dirs], step)
    if sum(a.x * b_.y - a.y * b_.x for a, b_ in zip(P, P[1:] + P[:1])) < 0: P.reverse()
    Q = inset(P, b); lo = [min(q[i] for q in Q) for i in (0, 1)]; hi = [max(q[i] for q in Q) for i in (0, 1)]; n = len(Q)
    def inside(p, m):
        ok = False; dist = 1e9
        for a, b_ in zip(Q, Q[1:] + Q[:1]):
            if (a.y > p.y) != (b_.y > p.y) and p.x < (b_.x - a.x) * (p.y - a.y) / (b_.y - a.y) + a.x: ok = not ok
            e = b_ - a; s = max(0, min(1, (p - a).dot(e) / max(e.length_squared, 1e-12))); dist = min(dist, (a + e * s - p).length)
        return ok and dist > m
    G = []
    for i in range(int((hi[0] - lo[0]) / step) + 2):
        for j in range(int((hi[1] - lo[1]) / step) + 2):
            p = V((lo[0] + (i + .5 * (j % 2)) * step, lo[1] + j * step * .87))
            if inside(p, step * .45): G.append(p)
    vs, _, fs, *_ = delaunay_2d_cdt([V(q) for q in Q] + G, [], [list(range(n))], 1, 1e-5); assert len(vs) == n + len(G), (len(vs), n, len(G))
    lowf = floor or (lambda p: p * ((r - t) / r))
    bm = bmesh.new(); top = [bm.verts.new(to3(q) * r) for q in vs]; bot = [bm.verts.new(lowf(to3(q) * r)) for q in vs]
    def side(q): p = to3(q) * r; l = lowf(p); e = (l - p).normalized(); return bm.verts.new(p + e * b), bm.verts.new(l - e * b)
    rim = [side(q) for q in P]
    for f in fs: bm.faces.new([top[i] for i in f]); bm.faces.new([bot[i] for i in reversed(f)])
    for i in range(n):
        j = (i + 1) % n; a, b_ = rim[i], rim[j]
        bm.faces.new((top[j], top[i], a[0], b_[0])); bm.faces.new((b_[0], a[0], a[1], b_[1])); bm.faces.new((b_[1], a[1], bot[i], bot[j]))
    META[id(bm)] = ("patch", (P, c, x, y), t, bm)      # bm も持つ：捨てると id が使い回され、別の部品に型紙が付く
    return bm
def gore(a0, a1, p0, p1, g0=GAP / 2, g1=GAP / 2, n=10):          # 経線2本と緯線2本に囲まれた板の輪郭。g=縁からの隙間
    def edge(a, g, s): return [sph(a + s * math.degrees(g / (R * sin(rad(p)))), p) for p in np.linspace(p0, p1, n)]
    A, B_ = edge(a0, g0, 1), edge(a1, g1, -1); arc = lambda p, u, w: [sph(x, p) for x in np.linspace(u, w, n)[1:-1]]
    azi = lambda d: math.degrees(math.atan2(d.y, d.x)) % 360
    def span(d, e): u, w = azi(d), azi(e); return (u, u + ((w - u + 180) % 360 - 180))
    return A + arc(p1, *span(A[-1], B_[-1])) + B_[::-1] + arc(p0, *span(B_[0], A[0]))
def poly(pts, h0, h1, b=1.2, seg=2):                              # XY の多角形を Z へ押し出す
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, h0)) for x, y in pts]); e = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    bmesh.ops.translate(bm, vec=(0, 0, h1 - h0), verts=[v for v in e if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if b: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .6], offset=b, segments=seg, affect="EDGES", profile=.5)
    return bm
def rrect(w, h, r, n=6):
    return [(sx * (w / 2 - r) + r * cos(rad(a + 90 * i / n)), sy * (h / 2 - r) + r * sin(rad(a + 90 * i / n))) for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(n + 1)]
def box(c, s, b=1.2): x, y, z = (q / 2 for q in s); bm = poly([(-x, -y), (x, -y), (x, y), (-x, y)], -z, z, b); bm.transform(M.Translation(V(c))); return bm
def frame(a, b_): d = V(b_) - V(a); return M.Translation(V(a)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), d.length
def rod(a, b_, r, bev=.8, n=28): m, l = frame(a, b_); bm = poly([(r * cos(2 * math.pi * i / n), r * sin(2 * math.pi * i / n)) for i in range(n)], 0, l, min(bev, r * .4)); bm.transform(m); return bm
def tube(a, b_, r0, r1, n=36, bev=.8):                            # 中空の筒
    m, l = frame(a, b_); bm = bmesh.new(); L_ = [(r1, bev), (r1, l - bev), (r1 - bev, l), (r0 + bev, l), (r0, l - bev), (r0, bev), (r0 + bev, 0), (r1 - bev, 0)]
    ring = [[bm.verts.new((r * cos(2 * math.pi * i / n), r * sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in L_]
    for k in range(8):
        for i in range(n): j = (i + 1) % n; q = (k + 1) % 8; bm.faces.new((ring[k][i], ring[k][j], ring[q][j], ring[q][i]))
    bm.transform(m); return bm
def link(a, b_, w, y0, y1, r, bev=1.):                            # 2軸を結ぶ長円の板。XZ 面、厚みは Y
    a, b_ = V((a[0], a[1])), V((b_[0], b_[1])); t = math.atan2(b_.y - a.y, b_.x - a.x); n = 10
    P = [b_ + V((cos(t - math.pi / 2 + math.pi * i / n), sin(t - math.pi / 2 + math.pi * i / n))) * r for i in range(n + 1)] + [a + V((cos(t + math.pi / 2 + math.pi * i / n), sin(t + math.pi / 2 + math.pi * i / n))) * r for i in range(n + 1)]
    bm = poly([(p.x, -p.y) for p in P], y0, y1, bev); bm.transform(M(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))); return bm
def prof(pts, y0, y1, b=1.2): bm = poly([(x, -z) for x, z in pts], y0, y1, b); bm.transform(M(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))); return bm   # XZ の多角形を Y へ
def join(*bms):
    out = bmesh.new()
    for b in bms: me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out
def cut(bm, *tools):                                              # 差
    def ob(b): me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); return o
    o = ob(bm); ts = [ob(t) for t in tools]
    for t in ts: q = o.modifiers.new("b", "BOOLEAN"); q.operation = "DIFFERENCE"; q.solver = "MANIFOLD"; q.object = t
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); out = bmesh.new(); out.from_mesh(e.to_mesh()); assert len(out.faces) > 4
    for x in [o] + ts: bpy.data.objects.remove(x)
    return out
# ---- 文字とロゴ (薄い立体を面へ貼る)
def _flat(o, h, wmax=None):
    bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bpy.data.objects.remove(o)
    lo = V([min(v.co[i] for v in bm.verts) for i in range(3)]); hi = V([max(v.co[i] for v in bm.verts) for i in range(3)]); k = h / (hi.y - lo.y)
    if wmax: k = min(k, wmax / (hi.x - lo.x))
    for v in bm.verts: v.co = V(((v.co.x - (lo.x + hi.x) / 2) * k, (v.co.y - (lo.y + hi.y) / 2) * k, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-6], context="FACES"); return bm
def text(s, h, wmax=None):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.font = bpy.data.fonts.load(FONT, check_existing=True); c.resolution_u = 4; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); return _flat(o, h, wmax)
def logo(h):                                          # 正面 (-Y) の面だけを使う
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT / "WIP09/Source/7274-brand-maker-logo.glb")); new = [o for o in bpy.data.objects if o not in old]
    bm = bmesh.new(); bm.from_mesh(next(o for o in new if o.type == "MESH").data)
    for o in new: bpy.data.objects.remove(o)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > -.5], context="FACES"); lo, hi = min(v.co.z for v in bm.verts), max(v.co.z for v in bm.verts); xm = (min(v.co.x for v in bm.verts) + max(v.co.x for v in bm.verts)) / 2; k = h / (hi - lo)
    for v in bm.verts: v.co = V(((v.co.x - xm) * k, (v.co.z - (lo + hi) / 2) * k, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01); return bm
def ribbon(P, w):                                     # 平らな帯
    bm = bmesh.new(); P = [V(p) for p in P]; T_ = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    a, b = ([bm.verts.new((*(p + V((-t.y, t.x)) * k * w / 2), 0)) for p, t in zip(P, T_)] for k in (1, -1))
    for i in range(len(P) - 1): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return bm
def decal(bm, place, lift=.3):
    import detail; LP = detail.loops(bm) if len(bm.faces) < 400 else None                                    # place(x, y)->(点, 法線)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(4):
        L_ = [e for e in bm.edges if e.calc_length() > 5]
        if not L_: break
        bmesh.ops.subdivide_edges(bm, edges=L_, cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    q = {v: place(v.co.x, v.co.y) for v in bm.verts}
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    for v, (p, n) in q.items(): v.co = p + n * lift
    if LP: META[id(bm)] = ("flat", (LP, place, lift), 0, bm)
    return bm

# ---- 骨・コマ・検査
def low(D, un, verts): return min(float((verts[o] @ np.array(D[o["bone"]])[2, :3]).min() + D[o["bone"]][2][3]) for o in un.parts)
def pose(u, un, verts):                                           # 接地: いちばん低い点を床に置く。球の中心だけは 174.7mm に合わせ、その差は開き始めの1割で消す
    D = un.D(u); z = low(D, un, verts) - (174.7 + low(un.D(0), un, verts)) * max(0., 1 - u / .1) if u < .1 else low(D, un, verts)
    return {k: M.Translation((0, 0, -z)) @ m for k, m in D.items()}
def finish(un, path_):
    s = bpy.context.scene; s.unit_settings.system = "METRIC"; s.render.fps = 24; s.frame_start, s.frame_end = 1, 205
    ver = {o: np.array([v.co[:] for v in o.data.vertices]) for o in un.parts}
    P = {f: pose((f - F0) / (F1 - F0), un, ver) for f in range(F0, F1 + 1)}; full = lambda f: P[f] if f <= F1 else P[F1] if f <= 118 else P[206 - f]
    k = M.Scale(.001, 4); ki = M.Scale(1000, 4); st = P[F1]
    ad = bpy.data.armatures.new("rig"); ar = bpy.data.objects.new("7274IS" + un.n + " | Mechanical", ad); s.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode="EDIT")
    for b, (p, _, pv) in un.bones.items(): e = ad.edit_bones.new(b); e.head = k @ (st[b] @ pv); e.tail = e.head + V((0, .02, 0)); e.parent = ad.edit_bones[p] if p else None
    for root, sg, seq in (("chest", 1, ("Shoulder", "UpperArm", "LowerArm", "Hand")), ("hips", -1, ("UpperLeg", "LowerLeg", "Foot"))):   # VRM が求める腕と脚の骨。無い機体では動かない目印
        for sd, sx in (("left", 1), ("right", -1)):
            pr = rt = ad.edit_bones[root]
            for i, q in enumerate(seq):
                if sd + q in un.bones: pr = ad.edit_bones[sd + q]; continue
                e = ad.edit_bones.new(sd + q); e.head = rt.head + V((sx * (.03 + .03 * i), 0, 0) if sg > 0 else (sx * .03, 0, -.02 - .02 * i)); e.tail = e.head + V((0, .02, 0)); e.parent = pr; pr = e
    bpy.ops.object.mode_set(mode="OBJECT"); rest = {b.name: b.matrix_local.copy() for b in ad.bones}
    for o in un.parts:
        o.data.transform(k @ st[o["bone"]]); g = o.vertex_groups.new(name=o["bone"]); g.add(range(len(o.data.vertices)), 1, "REPLACE"); o.parent = ar; q = o.modifiers.new("Armature", "ARMATURE"); q.object = ar
    last = {}
    for f in range(1, 206):
        W = {b: (k @ full(f)[b] @ st[b].inverted() @ ki) @ rest[b] for b in un.bones}
        for b, (p, *_ ) in un.bones.items():
            m = (rest[p].inverted() @ rest[b]).inverted() @ W[p].inverted() @ W[b] if p else rest[b].inverted() @ W[b]; l, q, _ = m.decompose(); pb = ar.pose.bones[b]; pb.rotation_mode = "QUATERNION"
            if b in last and last[b].dot(q) < 0: q.negate()
            last[b] = q.copy(); pb.location, pb.rotation_quaternion = l, q; pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
    vrm(ar, un.n); s.frame_set(F1); Path(path_).parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(path_), compress=True); return ar, P
def vrm(ar, n):
    if not hasattr(bpy.types.Armature, "vrm_addon_extension"): bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.vrm")
    x = ar.data.vrm_addon_extension; x.spec_version = "1.0"; m = x.vrm1.meta; m.vrm_name = "7274IS" + n; m.version = "WIP18"; m.authors.clear(); m.authors.add().value = "RadianN_kswg / 100BeautiesLab."
    m.copyright_information = "100BeautiesLab. Primary Works/Creations © 2021-2026 RadianN_kswg"; m.avatar_permission = "onlyAuthor"; m.commercial_usage = "personalNonProfit"; m.credit_notation = "required"; m.allow_redistribution = False; m.modification = "allowModification"; m.other_license_url = "https://creativecommons.org/licenses/by-nc/4.0/"
    x.vrm1.humanoid.pose = "restPositionPose"; x.vrm0.humanoid.initial_automatic_bone_assignment = False
    h = x.vrm1.humanoid.human_bones; h.initial_automatic_bone_assignment = False
    for k in "hips spine chest neck head".split() + [f"{s}_{q}" for s in ("left", "right") for q in "upper_leg lower_leg foot shoulder upper_arm lower_arm hand".split()]:
        a = k.split("_"); b = a[0] + "".join(w.title() for w in a[1:])
        if b in ar.data.bones: getattr(h, k).node.bone_name = b
def clash(un, P, frames, skip=()):                                # 別の骨の部品どうしの面の交差。un.links は関節でつながる組
    T = {}
    for o in un.parts:
        o.data.calc_loop_triangles(); T[o] = (np.array([v.co[:] for v in o.data.vertices]), [t.vertices[:] for t in o.data.loop_triangles])
    out = {}
    for f in frames:
        W = {o: T[o][0] @ np.array(P[f][o["bone"]])[:3, :3].T + np.array(P[f][o["bone"]])[:3, 3] for o in un.parts}; bb = {o: (w.min(0), w.max(0)) for o, w in W.items()}; tr = {}
        for i, a in enumerate(un.parts):
            for b in un.parts[i + 1:]:
                if a["bone"] == b["bone"] or frozenset((a["bone"], b["bone"])) in un.links or (bb[a][0] > bb[b][1]).any() or (bb[b][0] > bb[a][1]).any(): continue
                for o in (a, b):
                    if o not in tr: tr[o] = BVHTree.FromPolygons(W[o].tolist(), T[o][1])
                n = len(tr[a].overlap(tr[b]))
                if n: out.setdefault((a.name, b.name), {})[f] = n
    return out
