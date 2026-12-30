"""Read the saved STEP tracks and indexed triangles for the 72TS connection check."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree

from retime import HERE, digest, floats, require, unpack


def standing(raw):
    g, buf = unpack(raw)
    clip, = g["animations"]
    require(clip["name"] == "CoreDeploy", "unexpected clip")
    nodes = g["nodes"]
    require(set(nodes[0]["children"]) == set(range(1, len(nodes))), "hierarchy")
    # At frame 102 both halves are fully open and the inner mechanism stands still.
    for c in clip["channels"]:
        s = clip["samplers"][c["sampler"]]
        require(s["interpolation"] == "STEP", "curve")
        t = floats(g, buf, s["input"]).ravel()
        k = max(0, np.searchsorted(t, 102 / 24, side="right") - 1)
        target = c["target"]
        nodes[target["node"]][target["path"]] = floats(g, buf, s["output"])[k]
    for n in nodes[1:]:
        require(not {"scale", "matrix", "children"}.intersection(n), "non-rigid")
        xyz = []
        for p in g["meshes"][n["mesh"]]["primitives"]:
            v = floats(g, buf, p["attributes"]["POSITION"])
            a = g["accessors"][p["indices"]]
            view = g["bufferViews"][a["bufferView"]]
            require(p.get("mode", 4) == 4 and not view.get("byteStride"), "triangle list")
            start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
            f = np.frombuffer(buf, {5123: "<u2", 5125: "<u4"}[a["componentType"]], a["count"], start)
            xyz.append(v[f])
        r = Rotation.from_quat(n.get("rotation", [0, 0, 0, 1])).as_matrix()
        pos = np.asarray(n.get("translation", [0, 0, 0]), float)
        # Use the same Z-up, millimetre space as the source rig.
        yield n["name"], ((np.concatenate(xyz) @ r.T + pos) * 1000).reshape(-1, 3, 3)


def shortlist(triangles, limit):
    lo = np.array([t.min(axis=(0, 1)) for t in triangles])
    hi = np.array([t.max(axis=(0, 1)) for t in triangles])
    mid = (lo + hi) / 2
    radii = np.linalg.norm(hi - lo, axis=1) / 2
    tree = cKDTree(mid)
    pairs = []
    for i, centre in enumerate(mid):
        ids = np.asarray(tree.query_ball_point(centre, radii[i] + radii.max() + limit), int)
        ids = np.sort(ids[ids > i])
        gap = np.maximum(0, np.maximum(lo[ids] - hi[i], lo[i] - hi[ids]))
        for j in ids[(gap * gap).sum(axis=1) <= limit * limit]:
            pairs.append((i, j))
    return np.asarray(pairs, np.uint32)


def prepare(dest, path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, "file hash")
    names, triangles = zip(*standing(raw))
    require(len(names) == len(set(names)), "duplicate part")
    pairs = shortlist(triangles, 16.001)
    counts = np.array(list(map(len, triangles)), np.int64)
    tests = counts[pairs[:, 0]] * counts[pairs[:, 1]]
    print(path.name, len(names), len(pairs), int(tests.sum()), int(tests.max()),
          [names[i] for i in pairs[tests.argmax()]], flush=True)
    np.savez(dest, names=names, source=expected, pairs=pairs,
             offsets=np.r_[0, np.cumsum(counts)], xyz=np.concatenate(triangles).astype("f"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    info = json.loads((HERE / "results.json").read_bytes())
    info["4060"] = json.loads((HERE / "lift4060.json").read_bytes())
    for number, rec in info.items():
        glb, = HERE.glob(f"72TS{number}-CoreDeploy205*.glb")
        prepare(args.out / (number + ".npz"), glb, rec["output"])
