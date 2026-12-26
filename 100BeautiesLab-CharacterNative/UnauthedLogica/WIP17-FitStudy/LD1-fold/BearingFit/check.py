"""Blender surface verification on re-opened VRM. No scene changes."""

import sys
import json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "Armed-27/Tools"))
from packet import File, digest

args = sys.argv[sys.argv.index("--") + 1 :]
N = int(args[0])
dst = Path(args[1])
src = next((here / "755IU-LD1").glob("*.vrm"))
if "--original" in args:
    src = here.parent / "ClaudeClear/755IU-LD1" / src.name
m = File(src)
parts = {}
inverse_bind = m.get(m.skin["inverseBindMatrices"]).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
ib = {m.nodes[j]["name"]: a for j, a in zip(m.joints, inverse_bind)}
ORIG = len(File(here.parent / "ClaudeClear/755IU-LD1" / src.name).nodes)
for node in m.nodes:
    if "mesh" not in node:
        continue
    for pr in m.doc["meshes"][node["mesh"]]["primitives"]:
        a = pr["attributes"]
        js = m.get(a["JOINTS_0"])[:, 0]
        assert (js == js[0]).all()
        k = m.nodes[m.joints[js[0]]]["name"]
        if node["name"].startswith("Service ") and int(node["name"].split(" ")[2]) >= ORIG:
            k += "/mount" + str((int(node["name"].split(" ")[2]) - ORIG) // 2)
        parts.setdefault(k, [])
        v = m.get(a["POSITION"]).astype(float) * 1000
        f = m.get(pr["indices"]).astype(int).reshape(-1, 3)
        parts[k].append((node["name"], v, f))


def bvh(v, f):
    return BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)


geom = {}
for k, ps in parts.items():
    vs = []
    fs = []
    names = []
    j = 0
    for name, v, f in ps:
        vs.append(v)
        fs.append(f + j)
        j += len(v)
        names.extend([name] * len(f))
    v, f = np.vstack(vs), np.vstack(fs)
    v, jj = np.unique(v, axis=0, return_inverse=True)
    f = jj.reshape(-1)[f]
    geom[k] = v, f, bvh(v, f), v.min(0), v.max(0), names


def sample(values, quat):
    t = (len(values) - 1) * (frames - 1) / 144
    i = np.minimum(t.astype(int), len(values) - 2)
    u = (t - i)[:, None]
    a, b = values[i], values[i + 1]
    if not quat:
        return a + (b - a) * u
    d = (a * b).sum(-1, keepdims=True)
    b = np.where(d < 0, -b, b)
    p = np.arccos(np.clip(abs(d), 0, 1))
    return (a * (1 - u) * np.sinc((1 - u) * p / np.pi) + b * u * np.sinc(u * p / np.pi)) / np.sinc(
        p / np.pi
    )


def rot(q):
    x, y, z, w = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack(
        [
            1 - 2 * (y * y + z * z),
            2 * (x * y - z * w),
            2 * (x * z + y * w),
            2 * (x * y + z * w),
            1 - 2 * (x * x + z * z),
            2 * (y * z - x * w),
            2 * (x * z - y * w),
            2 * (y * z + x * w),
            1 - 2 * (x * x + y * y),
        ],
        -1,
    ).reshape(-1, 3, 3)


windows = [(69, 70), (73, 75), (78, 82), (86, 87), (102, 103), (119, 120), (127, 129)]
targets = [
    ("FoldR0_0", "ShinR"),
    ("FoldL0_0", "BeltL"),
    ("FoldR3_1", "LatchR"),
    ("FoldR3_1", "FoldR4_0"),
    ("GunSpinR", "LatchR"),
    ("FoldL0_0", "FoldL2_1"),
    ("FoldL0_0", "BridgeL0"),
    ("FoldL0_0", "BridgeL2"),
]
report = dict(windows=windows, targets=targets, candidate=digest(src), subdivision=N, clips={})
keys = {k.split("/")[0] for k in parts}
up = {c: i for i, n in enumerate(m.nodes) for c in n.get("children", [])}
detail = "--local" in args
if "--belt" in args:
    targets = [("BeltL", "BridgeL" + str(i)) for i in range(6)] + [
        ("BeltL", "ClevisL" + str(i)) for i in range(1, 6)
    ]
    windows = [(49, 53), (62, 63), (86, 87)]
    report.update(windows=windows, targets=targets)
elif not detail:
    windows = [(1, 145)]
    for k in sorted(k for k in geom if k.startswith("Fold") or "/" in k or k == "GunSpinR"):
        targets.extend((k, o) for o in geom if (k, o) not in targets[:8])
    report.pop("targets")
    report.pop("windows")
for clip in m.doc["animations"]:
    if not clip["name"].startswith("To"):
        continue
    tr = {}
    for ch in clip["channels"]:
        c = ch["target"]
        s = clip["samplers"][ch["sampler"]]
        assert s.get("interpolation", "LINEAR") == "LINEAR" and c["path"] != "scale"
        tr[c["node"], c["path"]] = m.get(s["output"]).astype(float)
    frames = np.unique(
        np.concatenate([np.arange((a - 1) * N, (b - 1) * N + 1) / N + 1 for a, b in windows])
    )
    M = len(frames)
    W = {}

    def world(i):
        if i not in W:
            q = m.nodes[i]
            a = np.tile(np.eye(4), (M, 1, 1))
            for prop, d in [("rotation", [0.0, 0.0, 0.0, 1.0]), ("translation", [0.0, 0.0, 0.0])]:
                vals = tr.get((i, prop))
                if vals is None:
                    vals = np.array([q.get(prop, d)])
                else:
                    vals = sample(vals, prop == "rotation")
                if prop == "rotation":
                    a[:, :3, :3] = rot(vals)
                else:
                    a[:, :3, 3] = vals
            W[i] = world(up[i]) @ a if i in up else a
        return W[i]

    S = {k: world(m.lut[k]) @ ib[k] for k in keys}
    for mat in S.values():
        mat[:, :3, 3] *= 1000

    SI = {k: np.linalg.inv(s) for k, s in S.items()}

    def joint(k):
        return k.split("/")[0]

    hits = {}
    ran = set()
    floor = 1e4
    selected = sorted(set(x for x, y in targets))
    for k in selected:
        v, f, _, lo, hi, ns = geom[k]
        c = (hi + lo) / 2
        h = (hi - lo) / 2
        a = S[joint(k)]
        if k.startswith("Fold") or "/" in k:
            floor = min(floor, float(np.min(a[:, 1, :3] @ v.T + a[:, 1, 3:4])))
        for o in [b for a, b in targets if a == k]:
            if joint(o) == joint(k) or (o, k) in ran:
                continue
            if o.startswith("Fold") and k.startswith("Fold") and o[:-2] == k[:-2]:
                continue
            if k == "GunSpinR" and o.startswith("BarrelR"):
                continue

            ran.add((k, o))
            r = SI[joint(o)] @ a
            w = r[:, :3, :3]
            z = r[:, :3, 3]
            _, _, tree, L, H, other = geom[o]
            center = w @ c + z
            extent = np.abs(w) @ h
            cand = np.flatnonzero(((center + extent > L) & (center - extent < H)).all(1))
            if not len(cand):
                continue
            # Drop repeated stationary poses, retaining every distinct offset.
            ri = np.r_[True, np.any(np.diff(r[cand], axis=0) != 0, axis=(1, 2))]
            for i in cand[ri]:
                p = v @ w[i].T + z[i]
                if (p.max(0) < L).any() or (p.min(0) > H).any():
                    continue
                cross = tree.overlap(bvh(p, f))
                if not cross:
                    continue
                for name in {ns[y] + " | " + other[x] for x, y in cross}:
                    hits.setdefault(k + " vs " + o, {}).setdefault(name, []).append(float(frames[i]))
        if any(k + " vs " in a for a in hits):
            print(
                k,
                {
                    a: (min(min(w) for w in b.values()), max(max(w) for w in b.values()))
                    for a, b in hits.items()
                    if k + " vs " in a
                },
                flush=True,
            )

    def intervals(x):
        return [[float(a[0]), float(a[-1])] for a in np.split(x, np.flatnonzero(np.diff(x) > 1 / N) + 1)]

    report["clips"][clip["name"]] = dict(
        frames=M,
        linkFloorMm=floor if floor < 1e4 else None,
        pairChecks=len(ran),
        hits={k: {a: intervals(v) for a, v in vs.items()} for k, vs in hits.items()},
    )
    print(clip["name"], len(hits), flush=True)
    dst.write_text(json.dumps(report, indent=1) + "\n", encoding="utf8")
