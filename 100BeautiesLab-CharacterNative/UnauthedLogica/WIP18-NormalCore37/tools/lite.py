"""コアの軽い版 (武装姿への格納用)。コアの姿のまま、外のどこからも見えない面だけを外し、別ファイルへ書き出す。元の原本は読むだけ。
blender -b --factory-startup -P lite.py -- 283A [cull]      出力: out/7274IS283A/7274IS283A-core-lite.blend / .vrm
cull を付けると、平らな面をまとめない版を -core-cull として書き出す。"""
import bpy, bmesh, gpu, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Matrix as M, Vector as V
from gpu_extras.batch import batch_for_shader
A = sys.argv[sys.argv.index("--") + 1:]; n = A[0]; CULL = "cull" in A; D = Path(__file__).resolve().parents[1] / "out" / f"7274IS{n}"; NV, PX = 320, 2048
bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.vrm"); bpy.ops.wm.open_mainfile(filepath=str(D / f"7274IS{n}-jointed.blend")); gpu.init()
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc.frame_set(1); dg = bpy.context.evaluated_depsgraph_get()
obs = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups and o.data.polygons and not o.hide_render]
for o in obs:                                          # コアの姿を網へ焼く。1部品1ボーンなので、重みは骨の名前だけ控える
    o["b"] = o.vertex_groups[max(o.data.vertices[0].groups, key=lambda g: g.weight).group].name; me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world.inverted() @ o.evaluated_get(dg).matrix_world)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(me); b.free(); o["me"] = me
for o in obs: o.data = o["me"]; del o["me"]
T = np.concatenate([np.array([(o.matrix_world @ o.data.vertices[i].co)[:] for p in o.data.polygons for i in p.vertices], np.float32) for o in obs]).reshape(-1, 3, 3)
C = V((0, 0, .1747)); assert np.linalg.norm(T - np.array(C), axis=2).max() < .1755
nf = gpu.types.GPUStageInterfaceInfo("vs"); nf.flat("FLOAT", "k"); I = gpu.types.GPUShaderCreateInfo(); I.push_constant("MAT4", "mvp"); I.vertex_in(0, "VEC3", "pos"); I.vertex_in(1, "FLOAT", "id"); I.vertex_out(nf); I.fragment_out(0, "VEC4", "col")
I.vertex_source("void main(){k=id;gl_Position=mvp*vec4(pos,1.0);}"); I.fragment_source("void main(){col=vec4(k,0.0,0.0,1.0);}"); S = gpu.shader.create_from_info(I)
def batch(t, ids): return batch_for_shader(S, "TRIS", dict(pos=t.reshape(-1, 3), id=np.repeat(ids, 3).astype(np.float32)))
off = gpu.types.GPUOffScreen(PX, PX, format="RGBA32F"); buf = gpu.types.Buffer("FLOAT", PX * PX * 4); r = .1765; ortho = M(((1 / r, 0, 0, 0), (0, 1 / r, 0, 0), (0, 0, -1 / .2, 0), (0, 0, 0, 1)))
def look(bt, d):                                       # 向き d から見える三角形の番号 (0 は背景)
    view = (M.Translation(C) @ V(d).to_track_quat("Z", "Y").to_matrix().to_4x4()).inverted()
    with off.bind():
        fb = gpu.state.active_framebuffer_get(); fb.clear(color=(0, 0, 0, 0), depth=1.); gpu.state.depth_test_set("LESS"); gpu.state.depth_mask_set(True); gpu.state.face_culling_set("NONE")
        S.bind(); S.uniform_float("mvp", ortho @ view); bt.draw(S); fb.read_color(0, 0, PX, PX, 4, 0, "FLOAT", data=buf)
    return np.array(buf, np.float32, copy=False)[::4].astype(np.int32)
def dirs(k, ph): return [(math.sqrt(1 - z * z) * math.cos(t), math.sqrt(1 - z * z) * math.sin(t), z) for i in range(k) for z, t in [(1 - 2 * (i + .5) / k, i * 2.399963 + ph)]]
ids = np.arange(1, len(T) + 1); B0 = batch(T, ids); seen = np.zeros(len(T) + 1, bool)
for d in dirs(NV, 0): seen[look(B0, d)] = True
keep = seen[1:]; B1 = batch(T[keep], ids[keep]); lost = [float((look(B0, d) != look(B1, d)).mean()) for d in dirs(60, 1.1)]      # 消す前と、使っていない60方向で見比べる
k = 0; left = 0; worst = 0.; kept = []
from mathutils.bvhtree import BVHTree
def flat(b, me, tol=2e-5):                             # 陰影まで平らな所の余分な分割だけをまとめる。法線は元の値を持ち続ける。元の点が 0.02mm より離れる部品には掛けない
    global worst
    for v in [v for v in b.verts if not v.link_faces]: b.verts.remove(v)
    b.to_mesh(me); P = [v.co.copy() for v in b.verts]; c = bmesh.new(); c.from_mesh(me); q = c.loops.layers.float_vector["n0"]; even = {f for f in c.faces if f.calc_area() > 0 and all(l[q].dot(f.normal) > .99995 for l in f.loops)}
    E = [] if CULL else [e for e in c.edges if len(e.link_faces) == 2 and all(f in even for f in e.link_faces)]; W = [v for v in c.verts if v.link_faces and all(f in even for f in v.link_faces)]
    if E: bmesh.ops.dissolve_limit(c, angle_limit=math.radians(.1), use_dissolve_boundaries=False, verts=W, edges=E, delimit={"SHARP", "MATERIAL"}); bmesh.ops.triangulate(c, faces=c.faces); t = BVHTree.FromBMesh(c); d = max(t.find_nearest(p)[3] for p in P)
    if E and d < tol and len(c.faces) < len(b.faces): c.to_mesh(me); worst = max(worst, d)
    c.free(); nn = np.empty(len(me.loops) * 3, np.float32); me.attributes["n0"].data.foreach_get("vector", nn); me.attributes.remove(me.attributes["n0"]); me.normals_split_custom_set(nn.reshape(-1, 3))
PIX = {}
def near(o):                                           # 元の素材も画像付きの部品：その部品に貼られた色の中央値に、いちばん近い無地の素材を選ぶ
    im = next(l.from_node.image for n in o.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED" for l in n.inputs[0].links if l.from_node.type == "TEX_IMAGE"); w, h = im.size
    if im.name not in PIX: a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); PIX[im.name] = a.reshape(h, w, 4)[..., :3]
    uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2).mean(1) % 1; c = np.median(PIX[im.name][(uv[:, 1] * h).astype(int) % h, (uv[:, 0] * w).astype(int) % w], 0)
    c = np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); col = lambda m: np.array(next(n for n in bpy.data.materials[m].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value[:3])
    m = min(("v2_ivory", "v2_steel", "v2_dark", "v2_black", "v2_joint"), key=lambda m: float(((col(m) ** .45 - c ** .45) ** 2).sum())); print("PLAIN", o.name, c.round(3), m); return m
def plain(o):                                          # 表面の仕上げの画像は、格納用のコアへは載せない (既存の格納コアと同じ)
    if not any(x.type == "TEX_IMAGE" for x in o.data.materials[0].node_tree.nodes): return
    m = o.get("plain"); m = near(o) if m and m not in bpy.data.materials else m or ("v2_dark" if " calf " in o.name else "v2_steel" if "elbow cap" in o.name else "v2_ivory"); o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m])
def soup(L):                                           # 部品の三角形と、角の法線 (外の座標)
    A, B = [], []
    for o in L:
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); i = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", i); c = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", c); w = np.array(o.matrix_world, np.float32)
        A.append(v.reshape(-1, 3)[i] @ w[:3, :3].T + w[:3, 3]); c = c.reshape(-1, 3) @ np.linalg.inv(w[:3, :3]); B.append(c / np.linalg.norm(c, axis=1)[:, None].clip(1e-9))
    return np.concatenate(A), np.concatenate(B)
def shade(P, N_):                                      # 法線を色にして見る
    nf = gpu.types.GPUStageInterfaceInfo("vn"); nf.smooth("VEC3", "q"); I = gpu.types.GPUShaderCreateInfo(); I.push_constant("MAT4", "mvp"); I.vertex_in(0, "VEC3", "pos"); I.vertex_in(1, "VEC3", "nor"); I.vertex_out(nf); I.fragment_out(0, "VEC4", "col"); I.vertex_source("void main(){q=nor;gl_Position=mvp*vec4(pos,1.0);}"); I.fragment_source("void main(){col=vec4(normalize(q),1.0);}"); S_ = gpu.shader.create_from_info(I); bt = batch_for_shader(S_, "TRIS", dict(pos=P, nor=N_))
    def f(d):
        view = (M.Translation(C) @ V(d).to_track_quat("Z", "Y").to_matrix().to_4x4()).inverted()
        with off.bind():
            fb = gpu.state.active_framebuffer_get(); fb.clear(color=(0, 0, 0, 0), depth=1.); gpu.state.depth_test_set("LESS"); gpu.state.depth_mask_set(True); S_.bind(); S_.uniform_float("mvp", ortho @ view); bt.draw(S_); fb.read_color(0, 0, PX, PX, 4, 0, "FLOAT", data=buf)
        return np.array(buf, np.float32).reshape(-1, 4)
    return f
full = shade(*soup(obs))
for o in obs:
    m = len(o.data.polygons); K = keep[k:k + m]; k += m; bn = o["b"]
    if not K.any(): bpy.data.objects.remove(o); continue
    plain(o); N0 = np.empty(len(o.data.loops) * 3, np.float32); o.data.corner_normals.foreach_get("vector", N0); N0 = N0.reshape(-1, 3); b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); q_ = b.loops.layers.float_vector.new("n0")
    for i, l in enumerate(l for f in b.faces for l in f.loops): l[q_] = V(N0[i])
    bmesh.ops.delete(b, geom=[f for f, q in zip(b.faces[:], K) if not q], context="FACES"); flat(b, o.data); b.free(); left += 1; kept.append(o)
    o.vertex_groups.clear(); o.vertex_groups.new(name=bn).add(range(len(o.data.vertices)), 1, "REPLACE")
lite = shade(*soup(kept)); turn = []     # 前後の画像を法線で比べる：3度より違う画素の割合
for d in dirs(60, 1.1): p, q = full(d), lite(d); turn.append(float((((p[:, :3] * q[:, :3]).sum(1) < .99863) & (p[:, 3] + q[:, 3] > 0)).mean()))
bpy.ops.object.select_all(action="DESELECT"); arm.hide_set(False); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT"); bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode="OBJECT"); arm.animation_data_clear()      # コアの姿を骨の基準にする
for b in arm.pose.bones: b.matrix_basis = M()
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); left_ = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups and o.data.polygons and not o.hide_render]
rad = max(((o.evaluated_get(dg).matrix_world @ v.co) - C).length for o in left_ for v in o.evaluated_get(dg).data.vertices) * 1000; assert rad < 175, rad
arm.data.vrm_addon_extension.vrm1.meta.vrm_name = arm.name + " core lite"; f = D / f"7274IS{n}-core-{'cull' if CULL else 'lite'}"; bpy.ops.wm.save_as_mainfile(filepath=str(f) + ".blend", compress=True)
for o in left_: o.select_set(True)
assert bpy.ops.export_scene.vrm(filepath=str(f) + ".vrm", use_addon_preferences=False, export_only_selections=True, armature_object_name=arm.name, export_gltf_animations=False, ignore_warning=True) == {"FINISHED"}
if not n.endswith("A"): sys.path.insert(0, str(Path(__file__).resolve().parent)); from lamps import lamps; assert lamps(Path(str(f) + ".vrm"))      # A は土台の素材のまま
print("LITE", json.dumps(dict(unit=n, cull=CULL, before=len(T), seen=int(keep.sum()), after=sum(len(o.data.polygons) for o in left_), worstNormalDiff=round(max(turn), 6), flatError_mm=round(worst * 1000, 4), parts=len(obs), partsAfter=left, radius=round(rad, 2), worstPixelDiff=round(max(lost), 6), meanPixelDiff=round(float(np.mean(lost)), 7))))
