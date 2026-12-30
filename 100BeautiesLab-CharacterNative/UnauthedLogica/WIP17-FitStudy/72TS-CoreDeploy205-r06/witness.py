"""Prove connectivity with a point on each of two surfaces for every selected link.

GPU distances order the search only. Recompute an upper bound in float64 using
convex combinations within real mesh triangles, including edge-edge contacts.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def face(x, y):
    # Test projected vertices on the open triangle, then clamp to the simplex.
    a = x[:, 0]
    u, v = y[:, 1] - y[:, 0], y[:, 2] - y[:, 0]
    n = np.cross(u, v)
    div = np.maximum(dot(n, n), 1.e-30)
    s = np.clip(dot(np.cross(a-y[:, 0], v), n) / div, 0, 1)
    t = np.clip(dot(np.cross(u, a-y[:, 0]), n) / div, 0, 1-s)
    return float(np.linalg.norm(a - y[:, 0] - u*s[:, None] - v*t[:, None], axis=1).min())


def dot(a, b):
    return (a*b).sum(axis=1)


def edge(x, y):
    u, v = x[:, 1] - x[:, 0], y[:, 1] - y[:, 0]
    w = y[:, 0] - x[:, 0]
    n = np.cross(u, v)
    div = np.maximum(dot(n, n), 1.e-30)
    s = np.clip(dot(np.cross(w, v), n) / div, 0, 1)
    t = np.clip(dot(np.cross(w, u), n) / div, 0, 1)
    return float(np.linalg.norm(w - u*s[:, None] + v*t[:, None], axis=1).min())


def candidate(x, y):
    if len(x) > len(y):
        x, y = y, x
    near = cKDTree(y.reshape(-1, 3)).query(x.reshape(-1, 3), workers=1)[0].min()
    if near < .001:
        return near
    a, b = x.min(axis=1), x.max(axis=1)
    c, d = y.min(axis=1), y.max(axis=1)
    bound = min(1., near)
    for start in range(0, len(x), max(1, 50000 // len(y))):
        end = start + max(1, 50000 // len(y))
        i, j = np.nonzero(np.all((a[start:end, None] <= d+bound) & (c <= b[start:end, None]+bound), axis=2))
        if not len(i):
            continue
        p, q = x[start+i], y[j]
        for _ in range(3):
            near = min(near, face(p, q), face(q, p))
            if near < .001:
                return near
            p, q = np.roll(p, 1, axis=1), np.roll(q, 1, axis=1)
        for _ in range(3):
            for _ in range(3):
                near = min(near, edge(p, q))
                if near < .001:
                    return near
                p = np.roll(p, 1, axis=1)
            q = np.roll(q, 1, axis=1)
    return near


def verify(root, k):
    with np.load(root / (k+".npz")) as data:
        names, pairs, off, xyz = (data[x] for x in ("names", "pairs", "offsets", "xyz"))
        source = str(data["source"])
    mesh, = Path(__file__).resolve().parent.glob("72TS" + k + "*.glb")
    if source != hashlib.sha256(mesh.read_bytes()).hexdigest():
        raise ValueError("source mismatch")
    xyz = xyz.astype(float)
    gaps = np.load(root / (k+"-distances.npy"))
    parent = list(range(len(names)))

    def find(i):
        while i != parent[i]:
            i = parent[i]
        return i

    links = []
    for l in np.argsort(gaps, kind="stable"):
        if gaps[l] > 1.001:
            break
        i, j = map(int, pairs[l])
        a, b = find(i), find(j)
        if a == b:
            continue
        distance = candidate(xyz[off[i]:off[i+1]], xyz[off[j]:off[j+1]])
        if distance <= 1.:
            parent[b] = a
            links.append((float(distance), str(names[i]), str(names[j])))
    groups = {}
    for i, name in enumerate(names):
        groups.setdefault(find(i), []).append(str(name))
    print(k, len(groups), len(links), max(links), [v[0] for v in list(groups.values())[:6]], flush=True)
    return dict(source=source, groups=len(groups), links=len(links),
                max_witness_mm=round(max(links)[0], 8), largest=sorted(links, reverse=True)[:3])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    report = {k: verify(args.out, k) for k in ("4030", "4052", "4060")}
    if any(r["groups"] != 1 for r in report.values()):
        raise ValueError("missing connection witness")
    (args.out/"witness.json").write_text(json.dumps(report, indent=2)+"\n", "utf8", newline="\n")
