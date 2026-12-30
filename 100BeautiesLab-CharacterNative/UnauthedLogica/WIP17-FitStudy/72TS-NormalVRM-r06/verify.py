"""Independent mesh, skin, motion and stamp readback for the three r06 VRMs."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
GLB = HERE.parent / "72TS-CoreDeploy205-r06"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


class File:
    def __init__(self, path):
        raw = path.read_bytes()
        self.sha = hashlib.sha256(raw).hexdigest()
        tag, v, size, n, typ = struct.unpack_from("<4sIII4s", raw)
        check((tag, v, size, typ) == (b"glTF", 2, len(raw), b"JSON"), "glTF header")
        self.g = json.loads(raw[20:20+n])
        self.b = raw[28+n:]
        check(struct.unpack_from("<I4s", raw, 20+n) == (len(self.b), b"BIN\0"), "chunk")
        check(len(self.b) == self.g["buffers"][0]["byteLength"], "buffer")
        self.nodes = self.g["nodes"]

    def view(self, index):
        v = self.g["bufferViews"][index]
        start = v.get("byteOffset", 0)
        check(v["buffer"] == 0 and not v.get("byteStride"), "non-packed")
        data = self.b[start:start+v["byteLength"]]
        check(len(data) == v["byteLength"], "view length")
        return data

    def array(self, i):
        a = self.g["accessors"][i]
        width = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a["type"]]
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        x = np.frombuffer(self.view(a["bufferView"]), dtype, a["count"] * width,
                          offset=a.get("byteOffset", 0)).reshape(-1, width)
        check(np.isfinite(x).all(), "nonfinite")
        return x

    def motion(self):
        a, = self.g["animations"]
        check(a["name"] == "CoreDeploy", "clip")
        tracks = {}
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]
            t = c["target"]
            name = self.nodes[t["node"]]["name"]
            key = name, t["path"]
            times = self.array(s["input"]).ravel()
            values = self.array(s["output"])
            check(key not in tracks and s["interpolation"] == "STEP", "duplicate or non-STEP")
            check(len(times) == len(values) and np.all(np.diff(times) > 0), name)
            tracks[key] = (times, values)
        return tracks


def rigid(n):
    check(not {"scale", "matrix"}.intersection(n), "rigidity")
    r = Rotation.from_quat(n.get("rotation", [0, 0, 0, 1])).as_matrix()
    t = np.array(n.get("translation", [0., 0., 0.]))
    return r, t


def check_tracks(v, d):
    src = d.motion()
    runs = v.motion()
    check(src.keys() == runs.keys(), "track names")
    clock = np.arange(205) / 24
    check(max(t[-1] for t, _ in runs.values()) == clock[-1], "duration")
    for key, (t, x) in runs.items():
        u, y = src[key]
        check(np.array_equal(t, u) and np.array_equal(x, y), key)
        values = x[np.maximum(0, np.searchsorted(t, clock, side="right") - 1)]
        check(np.array_equal(values, values[::-1]), "asymmetry")
    return runs


def geometry(v, serial_nodes=("Shell__-1", "Shell__1")):
    parts = defaultdict(list)
    stamps = set()
    serial = set()
    bind_error = 0.
    tri = 0
    for obj in v.nodes:
        if "mesh" not in obj:
            continue
        skin = v.g["skins"][obj["skin"]]
        bones = np.asarray(skin["joints"])
        inv = v.array(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        check(len(inv) == len(bones) <= 128, "bone palette")
        for p in v.g["meshes"][obj["mesh"]]["primitives"]:
            attr = {name: v.array(i) for name, i in p["attributes"].items()}
            f = v.array(p["indices"]).reshape(-1, 3)
            j = attr["JOINTS_0"]
            check((attr["WEIGHTS_0"] == [1, 0, 0, 0]).all() and not j[:, 1:].any(), "weight")
            check((j[f, 0] == j[f[:, :1], 0]).all(), "cross-joint triangle")
            check(np.max(np.abs(np.linalg.norm(attr["NORMAL"], axis=1) - 1)) < 1.e-5, "normal")
            xyz = attr["POSITION"].astype(float)[f]
            cross = np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0])
            check(np.all(np.any(cross != 0., axis=1)), "collapsed")
            tri += len(f)
            ma = v.g["materials"][p["material"]]["name"]
            part = j[f[:, 0], 0]
            for num in np.unique(part):
                bone = int(bones[num])
                m = inv[num]
                sel = part == num
                segment = xyz[sel]
                local = segment @ m[:3, :3].T + m[:3, 3]
                rot, pos = rigid(v.nodes[bone])
                rr, tt = rigid(v.nodes[skin["skeleton"]])
                hips = np.asarray(v.nodes[0]["translation"])
                world = ((local @ rot.T + pos) @ rr.T + tt) + hips
                bind_error = max(bind_error, float(np.linalg.norm(world-segment, axis=2).max()))
                uv = attr["TEXCOORD_0"][f[sel]] if "TEXCOORD_0" in attr else None
                if ma == "ink":
                    stamps.add(v.nodes[bone]["name"])
                if ma == "Serial":
                    check(uv is not None, "serial UV")
                    serial.add(v.nodes[bone]["name"])
                parts[bone].append((local, uv))
    check(stamps == {"Head__Plaque"} and serial == set(serial_nodes), "marking")
    check(bind_error < .000001 and tri <= 300000, "bind or triangle limit")
    return parts, tri, bind_error


def poses(v, d, motion, parts):
    # Compare each indexed triangle corner in its rigid joint frame. All keys
    # are identical, so the local discrepancy bounds every animated pose.
    error = 0.
    lo, hi = [np.inf]*2, [-np.inf]*2
    radius = 0.
    min_all = np.inf
    by_name = {n["name"]: n for n in d.nodes[1:]}
    check(len(parts) == len(by_name), "missing parts")
    root = v.nodes[19]
    r, t = rigid(root)
    check(np.allclose(r, rigid(d.nodes[0])[0]) and
          np.linalg.norm(t + v.nodes[0]["translation"]) < 1.e-10, "root alignment")
    for bone, pieces in parts.items():
        n = v.nodes[bone]
        name = n["name"]
        source = by_name[name]
        primitives = d.g["meshes"][source["mesh"]]["primitives"]
        check(len(primitives) == len(pieces), name)
        # Multiple primitives on one part can be grouped in a different order.
        todo = list(pieces)
        for p in primitives:
            f = d.array(p["indices"]).reshape(-1, 3)
            xyz = d.array(p["attributes"]["POSITION"])[f]
            val = p["attributes"].get("TEXCOORD_0")
            matches = [(i, float(np.linalg.norm(xyz-x, axis=2).max())) for i, (x, uv) in enumerate(todo)
                       if len(x) == len(xyz) and ((val is None and uv is None) or
                       (val is not None and np.array_equal(d.array(val)[f], uv)))]
            i, diff = min(matches, key=lambda q: q[1])
            error = max(error, diff)
            todo.pop(i)
        points = np.concatenate([a for a, _ in pieces]).reshape(-1, 3)
        # Every STEP change is right-continuous. Check all the keys of each part
        # and do an exact minimum only where the local box can approach the floor.
        ts = np.unique(np.r_[0., *[motion[name, path][0] for path in ("rotation", "translation")
                                  if (name, path) in motion]])

        def samples(path, fallback):
            if (name, path) not in motion:
                return np.asarray([n.get(path, fallback)])
            clock, values = motion[name, path]
            return values[np.maximum(0, np.searchsorted(clock, ts, side="right")-1)].astype(float)

        axes = np.einsum("i,tij->tj", r[1], Rotation.from_quat(samples("rotation", [0, 0, 0, 1])).as_matrix())
        shift = samples("translation", [0, 0, 0]) @ r[1]
        support = np.where(axes >= 0, points.min(axis=0), points.max(axis=0))
        if np.min((axes * support).sum(axis=1) + shift) < .00001:
            floor_series = np.min(points @ axes.T, axis=0) + shift
            min_all = min(min_all, float(np.min(floor_series)) * 1000)
            if name == "Landing__pad":
                check(np.max(np.abs(floor_series)) < 1.e-6, "landing pad off ground")
        for j, frame in enumerate((0, 102)):
            pose = source.copy()
            for path in ("rotation", "translation"):
                if (name, path) in motion:
                    times, data = motion[name, path]
                    pose[path] = data[max(0, np.searchsorted(times, frame/24, side="right")-1)]
            rot, pos = rigid(pose)
            if j:
                rb, pb = rigid(n)
                check(np.allclose(rot, rb, atol=1.e-9) and np.allclose(pos, pb, atol=1.e-9), name)
            world = ((points @ rot.T + pos) @ r.T) * 1000
            lo[j] = min(lo[j], world[:, 1].min())
            hi[j] = max(hi[j], world[:, 1].max())
            if not j:
                radius = max(radius, np.linalg.norm(world-[0., 174.7, 0.], axis=1).max())
    check(error <= 1.e-6 and radius <= 175 and max(map(abs, lo)) < .001, "fit")
    check(abs(min_all) < .001, "floor at STEP key")
    return error, radius, hi[1]-lo[1], lo, min_all


def inspect(path, number, *, source=None, serial_nodes=("Shell__-1", "Shell__1")):
    v = File(path)
    if source is None:
        source, = GLB.glob(f"72TS{number}*.glb")
    d = File(source)
    template = f"72TS{number}-Normal-A"
    a = File(HERE.parent / "72TS-Unity-r01" / "Models" / template / (template + "-WIP.vrm"))
    check(len({n["name"] for n in v.nodes}) == len(v.nodes), "duplicate names")
    vr = v.g["extensions"]["VRMC_vrm"]
    old = a.g["extensions"]["VRMC_vrm"]
    check(vr["humanoid"] == old["humanoid"] and len(vr["humanoid"]["humanBones"]) == 19, "rig")
    for key, value in old["meta"].items():
        if key not in ("name", "version"):
            check(vr["meta"][key] == value, key)
    for key in ("Lamp", "Signal"):
        def get(vrm, doc):
            link, = vrm["expressions"]["custom"][key]["materialColorBinds"]
            return doc.g["materials"][link["material"]], link["targetValue"], link["type"]
        check(get(vr, v) == get(old, a), "emission")
    check(len(v.g["materials"]) <= 40, "material budget")
    check([v.view(i["bufferView"]) for i in v.g["images"]] ==
          [d.view(i["bufferView"]) for i in d.g["images"]], "texture bytes")
    tracks = check_tracks(v, d)
    parts, triangles, rest = geometry(v, serial_nodes)
    error, radius, height, floor, min_all = poses(v, d, tracks, parts)
    check(abs(height - (610 if number == "4030" else 600)) < .001, "height")
    marking = {"serial_halves": 2} if len(serial_nodes) == 2 else {"serial_nodes": list(serial_nodes)}
    return dict(unit=number, vrm=v.sha, shell=d.sha, template=a.sha, parts=len(parts),
                triangles=triangles, tracks=len(tracks), materials=len(v.g["materials"]),
                skins=len(v.g["skins"]), stamp_plates=1, **marking, fps=24, samples=205,
                max_corner_error_mm=round(error*1000, 9), max_bind_error_mm=round(rest*1000, 9),
                height_mm=round(float(height), 6), closed_radius_mm=round(float(radius), 6),
                minimum_all_keys_mm=round(min_all, 7), floor_mm=[round(float(x), 7) for x in floor])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    for k in ("4030", "4052", "4060"):
        report = inspect(args.folder / f"72TS{k}-Normal-r06-WIP.vrm", k)
        print(k, report["height_mm"], report["closed_radius_mm"], report["max_corner_error_mm"],
              report["triangles"], report["tracks"], flush=True)
        (args.folder / (k + "-verify.json")).write_text(json.dumps(report, indent=2), "utf8")
