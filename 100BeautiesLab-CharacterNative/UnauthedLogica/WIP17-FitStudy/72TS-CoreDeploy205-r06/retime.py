"""Re-time the three checked r06 shell GLBs. Only scalar time inputs may change."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "72TS-ShellSupport-r06"
FPS = 24
LAST = 204
OPEN = 12
MOVE = 87
HEIGHTS_MM = {"4030": 610., "4052": 600., "4060": 600.}  # db_Mobs72TS.Height_cm (unarmored)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unpack(raw):
    tag, ver, size, length, typ = struct.unpack_from("<4sIII4s", raw)
    require((tag, ver, size, typ) == (b"glTF", 2, len(raw), b"JSON"), "GLB")
    n, chunk = struct.unpack_from("<I4s", raw, 20 + length)
    require((n, chunk) == (len(raw) - 28 - length, b"BIN\0"), "binary")
    return json.loads(raw[20:20 + length]), bytearray(raw[28 + length:])


def pack(g, buf):
    j = json.dumps(g, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(j) + len(buf), len(j), b"JSON")
            + j + struct.pack("<I4s", len(buf), b"BIN\0") + buf)


def floats(g, buf, index):
    a = g["accessors"][index]
    view = g["bufferViews"][a["bufferView"]]
    require(a["componentType"] == 5126 and not view.get("byteStride")
            and view["buffer"] == 0 and "sparse" not in a, "packed float accessor")
    width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    count = a["count"] * width
    offset = a.get("byteOffset", 0)
    require(offset + count * 4 <= view["byteLength"], "truncated accessor")
    return np.frombuffer(buf, "<f4", count, view.get("byteOffset", 0) + offset).reshape(-1, width)


def clocks(g):
    clip, = g["animations"]
    require(clip["name"] == "CoreDeploy", "wrong clip")
    indices = set()
    for sampler in clip["samplers"]:
        require(sampler["interpolation"] == "STEP", "interpolated tracks require another method")
        indices.add(sampler["input"])
    ids = {g["accessors"][i]["count"]: i for i in indices}
    require(len(indices) == 2 and set(ids) == {154, 205}, "unexpected clocks")
    return ids


def build(raw):
    g, b = unpack(raw)
    meta = g["nodes"][0]["extras"]
    require((meta["frames"], meta["fps"]) == (243, FPS), "expected r06")
    meta["frames"] = LAST + 1
    # 76 transitions across 12 frames. Place the edges between 1/8-frame samples.
    shell = (np.floor((np.arange(76) + .5) * OPEN * 8 / 76) + .5) / 8
    # Keep each moving interior pose for the same time as in r06. Only shrink the dwell.
    # Half an eighth-frame keeps changes away from the sample boundary in float32.
    body = OPEN + np.arange(1, MOVE + 1) - .0625
    hold = np.linspace(OPEN + MOVE, LAST - OPEN - MOVE, 30, endpoint=False)
    offsets = {
        154: np.r_[0., shell, LAST - shell[::-1], LAST],
        205: np.r_[OPEN, body, hold, LAST - body[::-1]],
    }
    for count, index in clocks(g).items():
        values = floats(g, b, index)[:, 0]
        values[:] = offsets[count] / FPS
        g["accessors"][index].update(min=[float(values[0])], max=[float(values[-1])])
    return pack(g, b)


def states(g, b, times):
    # Combine both clocks. The 31 equal interior poses and the extra closed shell
    # key are checked against the actual channel values before merging their IDs.
    keys = {}
    for count, i in clocks(g).items():
        ts = floats(g, b, i).ravel()
        require(np.all(np.diff(ts) > 0), "key order")
        keys[count] = np.maximum(0, np.searchsorted(ts, times, side="right") - 1)
    return np.column_stack((np.minimum(keys[154], 152), keys[205] - np.clip(keys[205] - MOVE, 0, 30)))


def transitions(rows):
    return rows[np.r_[True, np.any(rows[1:] != rows[:-1], axis=1)]]


def bounds(g, b, index):
    nodes = g["nodes"]
    require(set(nodes[0]["children"]) == set(range(1, len(nodes))), "hierarchy")
    require(np.allclose(nodes[0]["rotation"], [-2**-.5, 0., 0., 2**-.5])
            and not {"translation", "scale", "matrix"}.intersection(nodes[0]), "root axes")
    poses = [node.copy() for node in nodes]
    clip, = g["animations"]
    for channel in clip["channels"]:
        t = channel["target"]
        s = clip["samplers"][channel["sampler"]]
        count = g["accessors"][s["input"]]["count"]
        idx = index if count == 205 else (0 if index == 0 else 76)
        poses[t["node"]][t["path"]] = floats(g, b, s["output"])[idx]
    low, high, radius = np.inf, -np.inf, 0.
    top = None
    for pose in poses[1:]:
        require(not {"children", "matrix", "scale"}.intersection(pose), "nonrigid hierarchy")
        mat = Rotation.from_quat(pose.get("rotation", [0, 0, 0, 1])).as_matrix()
        trans = np.array(pose.get("translation", [0, 0, 0])) * 1000.
        mesh = g["meshes"][pose["mesh"]]
        for p in mesh["primitives"]:
            xyz = floats(g, b, p["attributes"]["POSITION"]).astype(float) @ mat.T * 1000. + trans
            a = g["accessors"][p["indices"]]
            view = g["bufferViews"][a["bufferView"]]
            require(p.get("mode", 4) == 4 and a["count"] % 3 == 0 and not view.get("byteStride"),
                    "expected indexed triangles")
            offset = view.get("byteOffset", 0) + a.get("byteOffset", 0)
            indices = np.frombuffer(b, {5123: "<u2", 5125: "<u4"}[a["componentType"]], a["count"], offset)
            xyz = xyz[indices]
            low = min(low, xyz[:, 2].min())
            if xyz[:, 2].max() > high:
                high, top = xyz[:, 2].max(), pose["name"]
            if not index:
                radius = max(radius, np.linalg.norm(xyz - [0, 0, 174.7], axis=1).max())
    return float(low), float(high - low), float(radius), top


def verify(raw, result, reference):
    old, original = unpack(raw)
    g, b = unpack(result)
    ids = clocks(g)
    # Restore only the two time arrays in memory. An exact match then proves that
    # every other byte (geometry, textures, transforms, materials) survived.
    restored, test = unpack(result)
    restored["nodes"][0]["extras"]["frames"] = 243
    for i in ids.values():
        floats(restored, test, i)[:] = floats(old, original, i)
        for field in ("min", "max"):
            restored["accessors"][i][field] = old["accessors"][i][field]
    require(old == restored and original == test, "changed non-timing data")
    clip, = g["animations"]
    for s in clip["samplers"]:
        values = floats(g, b, s["output"])
        count = g["accessors"][s["input"]]["count"]
        require(len(values) == count, "track length")
        if count == 205:
            require(np.all(values[87:118] == values[87]), "interior dwell")
            require(np.array_equal(values, values[::-1]), "interior return")
        else:
            require(np.array_equal(values[:153], values[152::-1]) and
                    np.array_equal(values[-1], values[0]), "shell return")
    require(g["nodes"][0]["extras"]["frames"] == 205, "frame metadata")
    require(max(float(floats(g, b, i)[-1, 0]) for i in ids.values()) == LAST / FPS, "duration")
    # Evaluate the union of all changes, including exact STEP boundaries.
    def every_key(doc, buf):
        times = np.unique(np.concatenate([floats(doc, buf, i).ravel() for i in clocks(doc).values()]))
        return transitions(states(doc, buf, times))
    expected = every_key(old, original)
    require(len(expected) == 327 and np.array_equal(every_key(g, b), expected), "pose sequence")
    for rate in (24, 96, 192):
        samples = states(g, b, np.arange(LAST * (rate // FPS) + 1) / rate)
        require(np.array_equal(samples, [152, 174] - samples[::-1]), f"reverse at {rate}")
        if rate == 24:
            require(np.array_equal(transitions(samples[:, 1:]).ravel(), np.arange(175)), "body frames")
        if rate == 192:
            require(np.array_equal(transitions(samples), expected), "missing subframe")
    floor0, _, radius, _ = bounds(g, b, 0)
    floor1, height, _, top = bounds(g, b, 87)
    require(abs(radius - reference["closed_radius"]) < .0002 and radius <= 175, "radius")
    triangles = sum(g["accessors"][p["indices"]]["count"] // 3
                    for n in g["nodes"][1:] for p in g["meshes"][n["mesh"]]["primitives"])
    target = HEIGHTS_MM[reference["file"][4:8]]
    require(triangles <= 300000 and len(g["materials"]) <= 40, "model budget")
    require(max(abs(floor0), abs(floor1)) < .001, "ground contact")
    return dict(source=digest(raw), output=digest(result), frames=205, fps=FPS, poses=len(expected),
                triangles=triangles, materials=len(g["materials"]), closed_radius_mm=round(radius, 6),
                closed_floor_mm=round(floor0, 6), open_floor_mm=round(floor1, 6),
                open_height_mm=round(height, 6), top_part=top, target_height_mm=target,
                height_error_mm=round(height - target, 6), height_within_1um=abs(height - target) <= .001)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    refs = json.loads((SOURCE / "results.json").read_bytes())
    report = {}
    for number in ("4030", "4052", "4060"):
        name = f"72TS{number}-Shell.glb"
        ref, = [r for r in refs if r["file"] == name]
        raw = (SOURCE / name).read_bytes()
        require(digest(raw) == ref["sha256"], "source hash")
        candidate = build(raw)
        dest = args.out / f"72TS{number}-CoreDeploy205.glb"
        if not dest.exists():
            verify(raw, candidate, ref)
            with dest.open("xb") as out:
                out.write(candidate)
        saved = dest.read_bytes()
        require(candidate == saved, "existing output differs")
        report[number] = verify(raw, saved, ref)
        print(number, report[number], flush=True)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
