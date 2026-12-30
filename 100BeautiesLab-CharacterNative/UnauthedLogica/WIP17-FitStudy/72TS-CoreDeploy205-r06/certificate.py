"""Replay the GPU connection graph and check the broad-phase bounds."""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np

HERE = Path(__file__).resolve().parent


def certificate(source, number):
    report = json.loads((source / (number+"-gaps.json")).read_bytes())
    mesh, = HERE.glob("72TS" + number + "*.glb")
    with np.load(source / (number+".npz")) as f:
        names, pairs, offsets, xyz = (f[k] for k in ("names", "pairs", "offsets", "xyz"))
        if str(f["source"]) != report["sha256"] or report["sha256"] != hashlib.sha256(mesh.read_bytes()).hexdigest():
            raise ValueError("input mismatch")
    lengths = np.diff(offsets)
    gaps = np.load(source / (number+"-distances.npy"))
    if len(gaps) != len(pairs) or np.isnan(gaps).any() or (gaps < 0).any():
        raise ValueError("bad output")
    if int(np.prod(lengths[pairs], axis=1).sum()) != report["triangle_pairs"]:
        raise ValueError("pair count")
    # Lower bounds are independent of the GPU's face and edge calculations.
    lo = np.minimum.reduceat(xyz.min(axis=1), offsets[:-1], axis=0)
    hi = np.maximum.reduceat(xyz.max(axis=1), offsets[:-1], axis=0)
    a, b = pairs.T
    lower = np.linalg.norm(np.maximum(0., np.maximum(lo[a]-hi[b], lo[b]-hi[a])), axis=1)
    if np.any(lower > gaps + .001):
        raise ValueError("distance below box gap")
    parent = list(range(len(names)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    links = []
    for k in np.argsort(gaps, kind="stable"):
        i, j = map(int, pairs[k])
        u, v = root(i), root(j)
        if u == v:
            continue
        parent[v] = u
        links.append([str(names[i]), str(names[j]), round(float(gaps[k]), 8)])
    if len(links) != len(names)-1 or links[-1][2] > 1. or report["groups_at_1mm"] != 1:
        raise ValueError("a group is separated by more than 1 mm")
    report.update(links=len(links), largest_link_mm=links[-1][2], longest_links=links[-3:])
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    records = {k: certificate(args.out, k) for k in ("4030", "4052", "4060")}
    for number, result in records.items():
        print(number, result["links"], result["largest_link_mm"])
    (args.out/"connections.json").write_text(json.dumps(records, indent=2)+"\n", "utf8", newline="\n")
