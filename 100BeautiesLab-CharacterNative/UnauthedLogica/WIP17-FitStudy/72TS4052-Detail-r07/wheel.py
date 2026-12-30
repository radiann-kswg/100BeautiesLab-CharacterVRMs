"""4052 r07. Wheel detail within existing box supports. Run with python -B."""
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
import json
import re
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
VR = HERE.parent / "72TS-NormalVRM-r06"
sys.path.insert(0, str(VR))
import build
from retime import digest, pack, require, unpack
import verify

SRC = build.SOURCE / "72TS4052-CoreDeploy205.glb"
BASE = VR / "72TS4052-Normal-r06-WIP.vrm"
OUT = HERE / "72TS4052-Normal-r07-WIP.vrm"
GLB = HERE / "72TS4052-CoreDeploy205-r07.glb"
PATTERN = re.compile(r"Wheel([0-3])__(sole|tread)(\d+)__(\d+)$")


def quad(f, a, b, c, d):
    f.extend(((a, b, c), (a, c, d)))


def pad():
    # Axis x tangent, y axle, z radial, millimetres. Preserve the complete
    # underside and continuous support strips on either side of the groove.
    v = []
    faces = defaultdict(list)
    for y in (-21, -19.5, 0, 19.5, 21):
        shift = 1.25 - 2.5 * abs(y) / 21
        row = [-5.1, -4.7, shift-1.15, shift-.73, shift+.73, shift+1.15, 4.7, 5.1]
        for j, x in enumerate(row):
            z = .3 - .14 * (abs(y) == 21) - .12 * (abs(x) == 5.1) - .16 * (j in (3, 4))
            v.append((x, y, z))
    for i in range(4):
        for j in range(7):
            a = i*8 + j
            quad(faces["screen" if j == 3 else "graphite"], a, a+1, a+9, a+8)
    # Fan each planar side from one of the four bottom corners. Only the
    # top contour needs the intermediate vertices.
    bottom = [0, 7, 39, 32]
    first = len(v)
    v.extend((v[i][0], v[i][1], -.3) for i in bottom)
    for j, side in enumerate([range(8), range(7,40,8), range(39,31,-1), range(32,-1,-8)]):
        k = (j+1) % 4
        faces["graphite"].append((first+j, first+k, side[-1]))
        for a, b in zip(side, side[1:]):
            faces["graphite"].append((a, first+j, b))
    quad(faces["graphite"], first+3, first+2, first+1, first)
    return np.asarray(v), faces


def spoke(metal):
    # A narrower waist and a chamfer at both ends. Keep the axial flats
    # at y=+/-1 and the two radial stops at z=+/-7.
    v = []
    faces = defaultdict(list)
    end, center = ("steel", "mist") if metal else ("graphite", "steel")
    for z, x in [(-7, 2), (-6.55, 2.3), (-4.6, 1.86),
                 (4.6, 1.86), (6.55, 2.3), (7, 2)]:
        v.extend([(-x, -1, z), (x, -1, z), (x, 1, z), (-x, 1, z)])
    for i in range(5):
        for j in range(4):
            a = i*4 + j
            b = i*4 + (j+1) % 4
            quad(faces[center if i == 2 else end], a, b, b+4, a+4)
    quad(faces[end], 3, 2, 1, 0)
    quad(faces[end], 20, 21, 22, 23)
    return np.asarray(v), faces


def check_solid(v, groups):
    f = np.vstack(list(groups.values()))
    links = Counter((int(a), int(b)) for face in f for a, b in zip(face, np.roll(face, -1)))
    require(all(count == links[b, a] == 1 for (a,b), count in links.items()), "manifold")
    require(len(v) - len(links)//2 + len(f) == 2, "Euler")
    volume = np.einsum("ij,ij->", v[f[:, 0]], build.extent(v, f)) / 6
    require(volume > 0, "orientation")
    return round(float(volume), 6)


def compact(g, buf):
    # Drop superseded geometry accessors and binary views. Keep the original
    # samplers and texture bytes. No sparse or strided views in this input.
    items = []
    for mesh in g["meshes"]:
        for p in mesh["primitives"]:
            items.append((p, "indices"))
            items.extend((p["attributes"], key) for key in p["attributes"])
    for s in g["animations"][0]["samplers"]:
        items.extend(((s, "input"), (s, "output")))
    old = g["accessors"]
    kept = sorted({d[k] for d, k in items})
    lookup = {old_i: i for i, old_i in enumerate(kept)}
    g["accessors"] = [old[j] for j in kept]
    for d, k in items:
        d[k] = lookup[d[k]]
    old = g["bufferViews"]
    g["bufferViews"] = []
    out = build.Writer(g)
    lookup = {}
    for d in g["accessors"] + g["images"]:
        i = d["bufferView"]
        if i not in lookup:
            source = old[i]
            start = source.get("byteOffset", 0)
            require(not source.get("byteStride"), "stride")
            lookup[i] = out.blob(buf[start:start+source["byteLength"]])
        d["bufferView"] = lookup[i]
    g["buffers"][0]["byteLength"] = len(out.buf)
    return pack(g, out.buf)


def detail(src):
    g, buf = unpack(src)
    writer = build.Writer(g)
    writer.buf = buf
    materials = [m["name"] for m in g["materials"]]
    library = {"sole": pad(), "metal": spoke(True), "end": spoke(False)}
    parts, counts, volumes = {}, Counter(), {}
    for kind, (v, groups) in library.items():
        volumes[kind] = check_solid(v, groups)
        # Separate material vertices to retain the sharp contact between
        # the groove floor and its walls, including in the VRM normals.
        parts[kind] = []
        for mat, f in groups.items():
            used, ix = np.unique(f, return_inverse=True)
            pos = writer.array(v[used] / 1000, limits=True)
            tri = writer.array(ix.reshape(-1, 1), 5123)
            parts[kind].append(dict(attributes=dict(POSITION=pos), indices=tri,
                                    material=materials.index(mat)))
    for n in g["nodes"]:
        match = PATTERN.fullmatch(n["name"])
        if not match:
            continue
        _, part, _, layer = match.groups()
        kind = "sole" if part == "sole" else "metal" if layer in "123" else "end"
        mesh = g["meshes"][n["mesh"]]
        p, = mesh["primitives"]
        a = g["accessors"][p["attributes"]["POSITION"]]
        require(a["count"] == 8 and g["accessors"][p["indices"]]["count"] == 36, "original box")
        v = library[kind][0] / 1000
        for side, xyz in (("min", v.min(0)), ("max", v.max(0))):
            require(np.array_equal(np.asarray(a[side]), xyz.astype("f")), "box bound")
        mesh["primitives"] = deepcopy(parts[kind])
        counts[kind] += 1
    require(counts == dict(sole=256, end=128, metal=192), "counts")
    g["asset"]["generator"] = "72TS4052 r07 wheel detail / CoreDeploy205 r06"
    return compact(g, buf), dict(parts=counts, solid_mm3=volumes)


def save(path, raw):
    if path.exists():
        require(path.read_bytes() == raw, "existing output differs " + path.name)
    else:
        with path.open("xb") as f:
            f.write(raw)


def make():
    src = SRC.read_bytes()
    base = BASE.read_bytes()
    require(digest(src) == "f944ec30d73b22bbaca2d099c7f0fbf003e23e51390961ece27e979982d9932a", "source")
    require(digest(base) == "6baa9e406997f166880131b5c8a05bb89d8562dbdf9554a4a809336bac2eb1ab", "base")
    glb, report = detail(src)
    d, b = unpack(glb)
    w, bind = build.skeleton(unpack(base)[0], d, b)
    w.g["extensions"]["VRMC_vrm"]["meta"]["version"] = "WIP-TS350-r07-wheel"
    w.g["asset"]["generator"] = "72TS4052 Normal r07 wheel detail"
    counts = build.skinned(w, d, b, bind)
    w.g["buffers"] = [dict(byteLength=len(w.buf))]
    require(not counts["source_zero"] and not counts["bind_zero"], "collapsed triangle")
    save(GLB, glb)
    save(OUT, pack(w.g, w.buf))
    return report
