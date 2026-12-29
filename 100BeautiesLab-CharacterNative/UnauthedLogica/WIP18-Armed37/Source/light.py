"""blender -b --factory-startup -P light.py -- 82 …   格納したコアの、外のどこからも見えない三角形を除き、見た目が変わらないことを同じカメラで確かめる"""
import bpy, bmesh, sys, time, pathlib, random
import numpy as np
from math import *
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H)); from usegpu import gpu
DIR = [V((sqrt(1 - z * z) * cos(i * 2.399963), sqrt(1 - z * z) * sin(i * 2.399963), z)) for i in range(96) for z in (1 - (2 * i + 1) / 96,)]
for U in sys.argv[sys.argv.index("--") + 1:]:
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=str(H / "rig-138.blend")); sc = bpy.context.scene
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type in ("MESH", "ARMATURE")]
    bpy.ops.import_scene.gltf(filepath=str(H / f"old/{U}.glb")); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P, T, K, O = [], [], [], []
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        m = o.evaluated_get(dg).data; ids = {i for i, q in enumerate(o.data.materials) if q and "Core" in q.name}; b = len(P)
        if not any(p.material_index in ids for p in o.data.polygons): continue
        P += [o.matrix_world @ v.co for v in m.vertices]
        for p in m.polygons:
            if p.material_index in ids: T.append(tuple(b + i for i in p.vertices)); K.append((o.data.materials[p.material_index].name)); O.append((o.name, p.index))
    A = np.array(P); k = 1000 if np.ptp(A[[i for t in T for i in t]], 0).max() < 5 else 1; P = [p * k for p in P]; Q = [P[i] for t in T for i in t]; lo, hi = V(map(min, *Q)), V(map(max, *Q)); tree = BVHTree.FromPolygons(P, T); keep = []
    c0 = (lo + hi) / 2; R_ = (hi - lo).length / 2 + 5; seen = set(); random.seed(1); G_ = 170      # 外の全方向から細かい格子で光線を当て、最初に当たった三角形を残す
    for d in DIR:
        u = d.orthogonal().normalized(); w = d.cross(u); q = 2 * R_ / G_; ju, jw = random.random(), random.random()
        for i in range(G_):
            for j in range(G_):
                x, y = (i + ju) * q - R_, (j + jw) * q - R_
                if x * x + y * y < R_ * R_: h = tree.ray_cast(c0 + d * R_ + u * x + w * y, -d); h[2] is not None and seen.add(h[2])
    key = [tuple(round(c, 2) for c in p) for p in P]; near = {key[i] for t in seen for i in T[t]}; keep = [i in seen or any(key[v] in near for v in t) for i, t in enumerate(T)]   # 縁の取りこぼしを防ぐため、隣の三角形も残す
    print("LIGHT", U, "core", len(T), "->", sum(keep), "size", [round(v) for v in hi - lo], "sec", round(time.time() - t0)); sys.stdout.flush()
    # 前後を描く
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type in ("MESH", "ARMATURE", "EMPTY")]; gpu(); mats = sorted(set(K)); IM = {}
    for tag, sel in (("a", [True] * len(T)), ("b", keep), ("c", keep)):
        me = bpy.data.meshes.new(tag); me.from_pydata(P, [], [t for t, s in zip(T, sel) if s]); [me.materials.append(bpy.data.materials[x]) for x in mats]; me.polygons.foreach_set("material_index", [mats.index(x) for x, s in zip(K, sel) if s]); o = bpy.data.objects.new(tag, me); sc.collection.objects.link(o)
        if tag == "c":                               # 同じ平面に並ぶ面をまとめる
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.01); bmesh.ops.dissolve_limit(bm, angle_limit=radians(4), verts=list(bm.verts), edges=list(bm.edges), delimit={"MATERIAL"}); bmesh.ops.triangulate(bm, faces=list(bm.faces)); print("FLAT", U, len(bm.faces)); bm.to_mesh(me); bm.free()
        cam = bpy.data.objects.get("lc")
        if not cam: cam = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = 390; cam.data.clip_end = 5000; sc.camera = cam
        r = sc.render; r.resolution_x = r.resolution_y = 700; r.film_transparent = True
        for i, l in enumerate((V((-.6, -.7, .45)), V((.6, .7, .5)), V((.2, -.5, -.8)), V((0, 0, 1)))):
            l = l.normalized(); cam.rotation_euler = l.to_track_quat("Z", "Y").to_euler(); cam.location = c0 + l * 1000; r.filepath = str(H / f"old/lc-{U}-{tag}{i}.png"); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(r.filepath); IM[tag, i] = np.array(im.pixels[:]).reshape(700, 700, 4)
        bpy.data.objects.remove(o)
    print("DIFF", U, *[[(round(float(np.abs(IM["a", i] - IM[t, i]).max(2).__gt__(.12).mean() * 100), 3)) for i in range(4)] for t in "bc"], "% of pixels differ, sec", round(time.time() - t0)); sys.stdout.flush()
