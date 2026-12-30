"""Convert the checked shell GLBs into standalone VRM 1.0 studies.

Run in Python with NumPy and SciPy. The humanoid, terms and expression colours
come from the corresponding Normal-A file. The 128-joint partition follows the
H r01 exporter. No authoring copy or Unity asset is modified.
"""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "72TS-CoreDeploy205-r06"
sys.path.insert(0, str(SOURCE))
from retime import digest, unpack, pack, floats, require

TEMPLATES = {
    "4030": "97d0a9e4e9148f97a6d4ac5b3506d6a89f721d6ce8fbdbfd1fe0a4e4a547286e",
    "4052": "62e454efe30eb7631866486180bfcf1598494a11e47cc966456053f10d374c1c",
    "4060": "bdebb48eeec6b9f4811e987492de2a4b090ca1b49cae89f421dcd56091173bff",
}


class Writer:
    def __init__(self, g):
        self.g = g
        self.buf = bytearray()

    def blob(self, data):
        index = len(self.g["bufferViews"])
        self.g["bufferViews"].append(dict(buffer=0, byteOffset=len(self.buf), byteLength=len(data)))
        self.buf.extend(data)
        self.buf.extend(bytes(-len(self.buf) % 4))
        return index

    def array(self, a, kind=5126, limits=False):
        a = np.ascontiguousarray(a, {5126: "<f4", 5125: "<u4", 5123: "<u2"}[kind])
        require(a.ndim == 2 and len(a) and np.isfinite(a).all(), "bad accessor")
        typ = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[a.shape[1]]
        x = dict(bufferView=self.blob(a.tobytes()), componentType=kind, type=typ, count=len(a))
        if limits:
            x.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        self.g["accessors"].append(x)
        return len(self.g["accessors"]) - 1


def skeleton(template, d, buf):
    vr = deepcopy(template["extensions"]["VRMC_vrm"])
    bones = vr["humanoid"]["humanBones"]
    require(sorted(x["node"] for x in bones.values()) == list(range(19)), "template skeleton")
    nodes = deepcopy(template["nodes"][:19])
    require(nodes[0]["name"] == "hips" and all("mesh" not in n for n in nodes), "humanoid")
    nodes[0]["children"] = [i for i in nodes[0]["children"] if i < 19] + [19]
    parts = deepcopy(d["nodes"])
    parts[0]["translation"] = (-np.asarray(nodes[0]["translation"])).tolist()
    parts[0]["children"] = [19 + i for i in parts[0]["children"]]
    # Bind in the open pose. Playing the clip from zero starts in the closed pose.
    clip, = deepcopy(d["animations"])
    for c in clip["channels"]:
        t = c["target"]
        s = clip["samplers"][c["sampler"]]
        require(s["interpolation"] == "STEP" and t["path"] in ("rotation", "translation"), "track")
        k = np.searchsorted(floats(d, buf, s["input"]).ravel(), 102 / 24, side="right") - 1
        parts[t["node"]][t["path"]] = floats(d, buf, s["output"])[max(k, 0)].tolist()
        t["node"] += 19
    bind = []
    root = Rotation.from_quat(parts[0]["rotation"]).as_matrix()
    for p in parts[1:]:
        p.pop("mesh")
        m = np.eye(4)
        m[:3, :3] = root @ Rotation.from_quat(p.get("rotation", [0, 0, 0, 1])).as_matrix()
        m[:3, 3] = root @ np.asarray(p.get("translation", [0, 0, 0]))
        bind.append(m)
    vr["meta"]["name"] = vr["meta"]["name"].removesuffix("-A")
    vr["meta"]["version"] = "WIP-TS350-r06"
    g = dict(asset=dict(version="2.0", generator="72TS Normal r06 / CoreDeploy205"),
             extensions=dict(VRMC_vrm=vr), extensionsUsed=["VRMC_vrm", "VRMC_materials_mtoon"],
             nodes=nodes+parts, buffers=[], bufferViews=[], accessors=[], meshes=[], skins=[],
             scenes=[dict(nodes=[0])], scene=0, animations=[clip], materials=deepcopy(d["materials"]),
             textures=deepcopy(d["textures"]), samplers=deepcopy(d["samplers"]), images=[])
    w = Writer(g)
    for im in d["images"]:
        v = d["bufferViews"][im["bufferView"]]
        start = v.get("byteOffset", 0)
        g["images"].append(dict(im, bufferView=w.blob(buf[start:start+v["byteLength"]])))
    moved = {}
    for s in clip["samplers"]:
        for key in ("input", "output"):
            i = s[key]
            if i not in moved:
                moved[i] = w.array(floats(d, buf, i), limits=(key == "input"))
            s[key] = moved[i]
    for name, exp in vr["expressions"]["custom"].items():
        link, = exp["materialColorBinds"]
        ma = deepcopy(template["materials"][link["material"]])
        require(ma["name"] == "TS " + name and link["type"] == "emissionColor", "light binding")
        link["material"] = len(g["materials"])
        g["materials"].append(ma)
    return w, np.stack(bind)


def light(name):
    if name.startswith(("Head__TS eye", "Original__TS mark")):
        return "TS Lamp"
    if (name in ("Original__TS button", "Original__Contact.001", "Original__Contact.005")
            or name.startswith(("Original__Wiper tip", "Original__Q."))):
        return "TS Signal"
    return None


def faces(d, b, p):
    a = d["accessors"][p["indices"]]
    view = d["bufferViews"][a["bufferView"]]
    require(a["type"] == "SCALAR" and not view.get("byteStride"), "triangle indices")
    offset = a.get("byteOffset", 0) + view.get("byteOffset", 0)
    return np.frombuffer(b, {5123: "<u2", 5125: "<u4"}[a["componentType"]], a["count"], offset).reshape(-1, 3)


def extent(v, f):
    t = v[f].astype(float)
    return np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])


def surface(v, idx, uv):
    # Flat plates retain their edges. Smooth only where all incident faces
    # agree within 35 degrees of the vertex normal.
    n = extent(v, idx)
    n /= np.linalg.norm(n, axis=1)[:, None]
    flat = idx.ravel()
    fn = np.repeat(n, 3, axis=0)
    avg = np.column_stack([np.bincount(flat, weights=x, minlength=len(v)) for x in fn.T])
    avg /= np.maximum(np.linalg.norm(avg, axis=1)[:, None], 1.e-20)
    smooth = np.einsum("ij,ij->i", avg[flat], fn) >= np.cos(np.radians(35))
    normals = np.where(smooth[:, None], avg[flat], fn).astype("f")
    # Collapse corners only when their original index and normal agree.
    key = np.column_stack((flat.astype(np.uint32), normals.view(np.uint32)))
    _, pick, rev = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return v[flat[pick]], normals[pick], None if uv is None else uv[flat[pick]], rev.reshape(-1, 3)


def skinned(w, d, b, bind):
    g = w.g
    mat = [m["name"] for m in g["materials"]]
    inverse = np.linalg.inv(bind)
    totals = defaultdict(int)
    for start in range(0, len(bind), 128):
        count = min(128, len(bind)-start)
        by_material = defaultdict(list)
        for j in range(count):
            node = d["nodes"][1 + start + j]
            m = bind[start + j]
            kept = 0
            for p in d["meshes"][node["mesh"]]["primitives"]:
                pos = floats(d, b, p["attributes"]["POSITION"])
                f = faces(d, b, p)
                x = (pos @ m[:3, :3].T + m[:3, 3]).astype("f")
                original = np.all(extent(pos, f) == 0, axis=1)
                rounded = np.all(extent(x, f) == 0, axis=1)
                totals["source_zero"] += int(original.sum())
                totals["bind_zero"] += int((rounded & ~original).sum())
                f = f[~(original | rounded)]
                if not len(f):
                    continue
                kept += len(f)
                uv = p["attributes"].get("TEXCOORD_0")
                val = None if uv is None else np.frombuffer(b, "<f4", len(pos)*2,
                    d["bufferViews"][d["accessors"][uv]["bufferView"]].get("byteOffset", 0)
                    + d["accessors"][uv].get("byteOffset", 0)).reshape(-1, 2)
                v, n, tex, ix = surface(x, f, val)
                key = light(node["name"]) or mat[p["material"]]
                totals[key] += len(f)
                by_material[mat.index(key)].append((j, v, n, tex, ix))
            require(kept, "empty joint " + node["name"])
        ps = []
        for material, group in sorted(by_material.items()):
            ids, vs, ns, uv, fs = zip(*group)
            counts = list(map(len, vs))
            joint = np.zeros((sum(counts), 4), np.uint16)
            joint[:, 0] = np.repeat(ids, counts)
            weight = np.zeros(joint.shape, "f")
            weight[:, 0] = 1.
            attrs = dict(POSITION=w.array(np.vstack(vs), limits=True), NORMAL=w.array(np.vstack(ns)),
                         JOINTS_0=w.array(joint, 5123), WEIGHTS_0=w.array(weight))
            if uv[0] is not None:
                attrs["TEXCOORD_0"] = w.array(np.vstack(uv))
            idx = np.vstack([f + x for f, x in zip(fs, np.cumsum([0] + counts))])
            ps.append(dict(material=material, attributes=attrs, indices=w.array(idx.reshape(-1, 1), 5125)))
        name = f"TS350_Normal_{start // 128 + 1}"
        g["scenes"][0]["nodes"].append(len(g["nodes"]))
        g["nodes"].append(dict(name=name, mesh=len(g["meshes"]), skin=len(g["skins"])))
        g["meshes"].append(dict(name=name, primitives=ps))
        inv = inverse[start:start+count].transpose(0, 2, 1).reshape(-1, 16)
        g["skins"].append(dict(skeleton=19, joints=list(range(20+start, 20+start+count)),
                               inverseBindMatrices=w.array(inv)))
    require(totals["TS Lamp"] and totals["TS Signal"], "missing emission")
    return dict(totals)


def export(out, number):
    f = "72TS" + number + "-Normal-A"
    template = (HERE.parent / "72TS-Unity-r01" / "Models" / f / (f + "-WIP.vrm")).read_bytes()
    require(digest(template) == TEMPLATES[number], "wrong template")
    path, = SOURCE.glob(f"72TS{number}-CoreDeploy205*.glb")
    raw = path.read_bytes()
    expected = (json.loads((SOURCE / "lift4060.json").read_bytes()) if number == "4060"
                else json.loads((SOURCE / "results.json").read_bytes())[number])
    require(digest(raw) == expected["output"], "wrong GLB")
    d, b = unpack(raw)
    w, bind = skeleton(unpack(template)[0], d, b)
    counts = skinned(w, d, b, bind)
    w.g["buffers"] = [dict(byteLength=len(w.buf))]
    dest = out / f"72TS{number}-Normal-r06-WIP.vrm"
    result = pack(w.g, w.buf)
    if not dest.exists():
        with dest.open("xb") as h:
            h.write(result)
    require(dest.read_bytes() == result, "existing output differs")
    return dict(sha256=digest(result), source=digest(raw), template=digest(template), triangles=counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for k in TEMPLATES:
        report = export(args.out, k)
        (args.out / (k + "-build.json")).write_text(json.dumps(report, indent=2), "utf8")
        print(k, report["sha256"], report["triangles"], flush=True)
