"""コアの軽い版 (武装姿への格納用)。コアの姿のまま、外のどこからも見えない面だけを外し、別ファイルへ書き出す。元の原本は読むだけ。
blender -b --factory-startup -P lite.py -- 283A      出力: out/7274IS283A/7274IS283A-core-lite.blend / .vrm"""
import bpy, bmesh, gpu, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Matrix as M, Vector as V
from gpu_extras.batch import batch_for_shader
n = sys.argv[sys.argv.index("--") + 1]; D = Path(__file__).resolve().parents[1] / "out" / f"7274IS{n}"; NV, PX = 320, 2048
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
k = 0; left = 0
for o in obs:
    m = len(o.data.polygons); K = keep[k:k + m]; k += m; bn = o["b"]
    if not K.any(): bpy.data.objects.remove(o); continue
    b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[f for f, q in zip(b.faces[:], K) if not q], context="FACES"); b.to_mesh(o.data); b.free(); left += 1
    o.vertex_groups.clear(); o.vertex_groups.new(name=bn).add(range(len(o.data.vertices)), 1, "REPLACE")
bpy.ops.object.select_all(action="DESELECT"); arm.hide_set(False); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT"); bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode="OBJECT"); arm.animation_data_clear()      # コアの姿を骨の基準にする
for b in arm.pose.bones: b.matrix_basis = M()
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); left_ = [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups and o.data.polygons and not o.hide_render]
rad = max(((o.evaluated_get(dg).matrix_world @ v.co) - C).length for o in left_ for v in o.evaluated_get(dg).data.vertices) * 1000; assert rad < 175, rad
arm.data.vrm_addon_extension.vrm1.meta.vrm_name = arm.name + " core lite"; f = D / f"7274IS{n}-core-lite"; bpy.ops.wm.save_as_mainfile(filepath=str(f) + ".blend", compress=True)
for o in left_: o.select_set(True)
assert bpy.ops.export_scene.vrm(filepath=str(f) + ".vrm", use_addon_preferences=False, export_only_selections=True, armature_object_name=arm.name, export_gltf_animations=False, ignore_warning=True) == {"FINISHED"}
print("LITE", json.dumps(dict(unit=n, before=len(T), after=int(keep.sum()), parts=len(obs), partsAfter=left, radius=round(rad, 2), worstPixelDiff=round(max(lost), 6), meanPixelDiff=round(float(np.mean(lost)), 7))))
