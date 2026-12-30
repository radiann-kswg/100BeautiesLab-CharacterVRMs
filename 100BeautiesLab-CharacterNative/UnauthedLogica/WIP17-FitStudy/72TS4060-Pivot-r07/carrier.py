"""Compose a 25-second carrier fit study. Preserve H hardware and all 4060 r07 motion values."""
import json
from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from pivot import GLB, HERE, store
from retime import pack, digest, unpack, require, floats
from verify import File, check
from station import H_FILE, SHA

OUTPUT = "72TS4060-H-Pivot-r07.glb"


def combine(out, *, number="4060", carrier=H_FILE, expected=SHA,
            core=None, info=None, output=OUTPUT):
    if core is None:
        core = out/GLB
    s = json.loads((out/"station.json").read_bytes())
    r = info if info is not None else json.loads((out/"readback.json").read_bytes())[number]
    raw = core.read_bytes()
    old = carrier.read_bytes()
    check(digest(raw) == r["shell"] and s["normal"] == r["vrm"], "input version")
    check(digest(old) == expected == s["h"] and s["candidate"]["minimum_mm"] > 0, "H version")
    g, b = unpack(raw)
    h, src = unpack(old)
    # The 205 normal frames align exactly with H frames 198 through 402.
    # Use matched edges on both sides of the 96 Hz grid to avoid STEP drift.
    a, = g["animations"]
    clocks = set()
    for ch in a["channels"]:
        node = g["nodes"][ch["target"]["node"]]
        sm = a["samplers"][ch["sampler"]]
        node[ch["target"]["path"]] = floats(g, b, sm["output"])[0].tolist()
        clocks.add(sm["input"])
    for ix in clocks:
        val = floats(g, b, ix)
        val[:] = val.astype(float) + 198/24
        g["accessors"][ix].update(min=[float(val.min())], max=[float(val.max())])
    del val
    check([p["name"] for p in g["materials"]] == [p["name"] for p in h["materials"][:17]],
          "materials")
    g["materials"].extend(deepcopy(h["materials"][17:]))
    mapped = {}
    def acc(i):
        if i not in mapped:
            x = deepcopy(h["accessors"][i])
            v = h["bufferViews"][x["bufferView"]]
            off = v.get("byteOffset", 0)
            size = v["byteLength"]
            x["bufferView"] = len(g["bufferViews"])
            g["bufferViews"].append(dict(v, buffer=0, byteOffset=len(b)))
            b.extend(src[off:off+size])
            b.extend(bytes(-len(b)%4))
            mapped[i] = len(g["accessors"])
            g["accessors"].append(x)
        return mapped[i]
    yaw = s["candidate"]["yaw_deg"]
    original = g["nodes"][0]["children"]
    tag = "Pivot" if number == "4060" else "Detail"
    g["nodes"][0] = dict(h["nodes"][0], name=f"72TS{number}_H_{tag}_r07", children=[],
                         extras=dict(normal=r["shell"], carrier=expected, yaw=yaw, fps=24, end=600))
    nodes = {}
    for index in h["nodes"][0]["children"]:
        p = deepcopy(h["nodes"][index])
        if p["name"] == "Transfer__Core":
            p["children"] = original
            p["rotation"] = Rotation.from_euler("z", yaw, degrees=True).as_quat().tolist()
        else:
            mesh = deepcopy(h["meshes"][p["mesh"]])
            p["mesh"] = len(g["meshes"])
            g["meshes"].append(mesh)
            for prim in mesh["primitives"]:
                check(prim["material"] >= 17, "unexpected H palette")
                prim["indices"] = acc(prim["indices"])
                prim["attributes"] = {k: acc(v) for k, v in prim["attributes"].items()}
        nodes[index] = len(g["nodes"])
        g["nodes"][0]["children"].append(nodes[index])
        g["nodes"].append(p)
    ext, = h["animations"]
    for ch in ext["channels"]:
        i = ch["target"]["node"]
        if i not in nodes:
            continue
        sm = ext["samplers"][ch["sampler"]]
        check(sm["interpolation"] == "LINEAR", "H carrier tracks")
        a["channels"].append(dict(sampler=len(a["samplers"]), target=dict(ch["target"], node=nodes[i])))
        a["samplers"].append(dict(sm, input=acc(sm["input"]), output=acc(sm["output"])))
    g["buffers"][0]["byteLength"] = len(b)
    g["asset"]["generator"] = f"72TS{number}-H / r07 deployment study"
    store(out/output, pack(g, b))


def audit(out, *, carrier=H_FILE, core=None, output=OUTPUT):
    h = File(carrier)
    d = File(core if core is not None else out/GLB)
    g = File(out/output)
    yaw = json.loads((out/"station.json").read_bytes())["candidate"]["yaw_deg"]
    names = [p["name"] for p in g.nodes]
    check(len(set(names)) == len(names), "duplicated node")
    cap = g.nodes[names.index("Transfer__Core")]
    check(abs(Rotation.from_quat(cap["rotation"]).as_rotvec()[2]-np.deg2rad(yaw)) < 1.e-7, "orientation")
    check(cap["children"] == d.nodes[0]["children"], "core tree")
    def track(doc):
        a, = doc.g["animations"]
        result = {}
        for ch in a["channels"]:
            key = doc.nodes[ch["target"]["node"]]["name"], ch["target"]["path"]
            sm = a["samplers"][ch["sampler"]]
            check(key not in result, "overlapping writer")
            result[key] = (doc.array(sm["input"]).ravel(), doc.array(sm["output"]), sm["interpolation"])
        return result
    full = track(g)
    inner = track(d)
    hardware = {k: v for k, v in track(h).items() if v[2]=="LINEAR"}
    check(set(full) == set(inner)|set(hardware), "motion inventory")
    check(max(float(val[0][-1]) for val in full.values()) == 25., "duration")
    check(h.g["materials"][17:] == g.g["materials"][17:] and d.g["materials"] == g.g["materials"][:17],
          "materials")
    for k, source in {**inner, **hardware}.items():
        t, x, mode = full[k]
        check(mode == source[2] and np.array_equal(x, source[1]), "values")
        check(np.all(np.diff(t)>0), "clock order")
        if k in hardware:
            check(np.array_equal(t, source[0]), "old clock")
        else:
            check(np.allclose(g.nodes[names.index(k[0])][k[1]], x[0]), "parked")
            check(np.max(abs(t.astype(float)-source[0]-8.25)) < 2.e-6, "clock offset")
    def index(clock, grid):
        return np.maximum(0, np.searchsorted(clock, grid, side="right")-1)
    grid = np.arange(2401)/96.
    for k in inner:
        old, new = inner[k][0], full[k][0]
        poses = full[k][1][index(new, grid)]
        check(np.array_equal(inner[k][1][index(old, grid-8.25)], poses), "96 Hz drift")
        check(np.array_equal(poses, poses[::-1]), "asymmetric transfer payload")
    # Match every primitive and texcoord of the new core and original carrier.
    total = 0
    for doc, indices in ((d, d.nodes[0]["children"]), (h, h.nodes[0]["children"])):
        for i in indices:
            node = doc.nodes[i]
            if "mesh" not in node:
                continue
            dest = g.nodes[names.index(node["name"])]
            a = doc.g["meshes"][node["mesh"]]["primitives"]
            b = g.g["meshes"][dest["mesh"]]["primitives"]
            check(len(a) == len(b), "primitive count")
            for p, q in zip(a, b):
                check(p["material"] == q["material"], "material index")
                x = doc.array(p["indices"])
                check(np.array_equal(x, g.array(q["indices"])), "faces")
                total += x.size//3
                for key, j in p["attributes"].items():
                    check(np.array_equal(doc.array(j), g.array(q["attributes"][key])), key)
    result = dict(sha=g.sha, h=h.sha, core=d.sha, triangles=total, nodes=len(names),
                  core_tracks=len(inner), carrier_tracks=len(hardware), fps=24, frames=601,
                  check_hz=96, checks=len(grid), yaw_deg=yaw, dock_hold=[198, 402])
    store(out/"carrier.json", (json.dumps(result, indent=2)+"\n").encode())
    print(result)


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE
    combine(target)
    audit(target)
