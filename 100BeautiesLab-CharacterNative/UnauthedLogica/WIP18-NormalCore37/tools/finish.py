"""配布済みの土台の VRM から、表面の仕上げ (差し込み板・点検口などの画像) を、同じ部品へ移す。derive.py から呼ぶ。"""
import bpy, json, struct, os, tempfile
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
DB = os.environ.get("CREATIONS_DB", "C:/Claude Coworks ProjectFile/100BeautiesLab/UnauthedLogica-GeneratorsAI/.circle-official/.creation-db")      # 創作 DB の置き場 (読むだけ)
def apply(src, n, obs, rest):
    p = f"{DB}/data/Works_UnauthedLogica/VRMs/DB_Mobs7274/normalBody/7274IS{src}/vrm_normalBodyUAL-74x{src}.vrm"; b = open(p, "rb").read(); k = struct.unpack_from("<I", b, 12)[0]; J = json.loads(b[20:20 + k]); B = b[28 + k:]
    def arr(i):
        a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]; t = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]; z = np.dtype(t).itemsize
        return np.ndarray((a["count"], w), t, B, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", w * z), z)).copy()
    def image(t, color):
        i = J["textures"][t["index"]]["source"]; q = J["images"][i]; v = J["bufferViews"][q["bufferView"]]; o = v.get("byteOffset", 0); name = f"{q['name']} {n}"
        if name in bpy.data.images: return bpy.data.images[name]
        f = tempfile.NamedTemporaryFile(suffix=".png", delete=False); f.write(B[o:o + v["byteLength"]]); f.close(); im = bpy.data.images.load(f.name); im.name = name; im.colorspace_settings.name = "sRGB" if color else "Non-Color"; im.pack(); im.filepath = im.filepath_raw = "//" + name + ".png"; os.unlink(f.name); return im
    def material(d):
        name = d["name"].replace(src, n)
        if name in bpy.data.materials: return bpy.data.materials[name]
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; bs = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); pr = d["pbrMetallicRoughness"]; a = t.nodes.new("ShaderNodeTexImage"); a.image = image(pr["baseColorTexture"], True); t.links.new(a.outputs["Color"], bs.inputs["Base Color"])
        if "metallicRoughnessTexture" in pr: c = t.nodes.new("ShaderNodeTexImage"); c.image = image(pr["metallicRoughnessTexture"], False); s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(c.outputs["Color"], s.inputs["Color"]); t.links.new(s.outputs["Green"], bs.inputs["Roughness"]); t.links.new(s.outputs["Blue"], bs.inputs["Metallic"])
        return m
    done, far = 0, 0.
    for node in J["nodes"]:
        if "mesh" not in node or node["name"] not in bpy.data.objects: continue
        o = bpy.data.objects[node["name"]]; q, *more = J["meshes"][node["mesh"]]["primitives"]
        if more or "TEXCOORD_0" not in q["attributes"] or o not in obs: continue
        P = arr(q["attributes"]["POSITION"])[:, [0, 2, 1]] * (1000, -1000, 1000); U = arr(q["attributes"]["TEXCOORD_0"]); F = arr(q["indices"]).reshape(-1, 3); R = rest(o); me = o.data; W = np.array([(R @ v.co)[:] for v in me.vertices])
        P = P - (P.min(0) + P.max(0)) / 2 + (W.min(0) + W.max(0)) / 2; pv = [V(x) for x in P]; bvh = BVHTree.FromPolygons(pv, F.tolist()); L = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        for f in me.polygons:
            c = R @ f.center
            for li in f.loop_indices:
                w = V(W[me.loops[li].vertex_index]).lerp(c, .03); h, _, t, d = bvh.find_nearest(w); far = max(far, d); i, j, k = map(int, F[t]); u = barycentric_transform(h, pv[i], pv[j], pv[k], *[V((*U[x], 0)) for x in (i, j, k)]); L.data[li].uv = (u.x, 1 - u.y)
        o["plain"] = me.materials[0].name; me.materials.clear(); me.materials.append(material(J["materials"][q["material"]])); done += 1
    print("DERIVE finish", src, done, "parts, farthest", round(far, 3), "mm")
