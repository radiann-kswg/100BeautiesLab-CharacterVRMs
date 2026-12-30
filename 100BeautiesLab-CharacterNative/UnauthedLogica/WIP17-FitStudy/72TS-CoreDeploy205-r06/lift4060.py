"""Lift the 4060 display on the original ten mast slides. Keep every stored shape."""
import json
from pathlib import Path
import argparse

import numpy as np
from scipy.spatial.transform import Rotation

from retime import unpack, floats, pack, bounds, require, digest


def parts(g, b):
    clip, = g["animations"]
    tracks = {}
    for c in clip["channels"]:
        s = clip["samplers"][c["sampler"]]
        if g["accessors"][s["input"]]["count"] == 205:
            tracks[c["target"]["node"], c["target"]["path"]] = s["output"]
    return tracks


def gain(name):
    if name.startswith("Coil__pylon"):
        return int(name.removeprefix("Coil__pylon")) / 9.
    return float((name.startswith("Coil__") and name != "Coil__beam")
                 or name.startswith("Original__Q.") or name == "Original__TS hub cap.001")


def boxes(g, b, tracks):
    # Each moving part has at most 88 distinct postures, including both ends.
    nodes = g["nodes"][1:]
    lo = np.empty((88, len(nodes), 3))
    hi = np.empty_like(lo)
    for j, node in enumerate(nodes):
        ps = g["meshes"][node["mesh"]]["primitives"]
        xyz = np.concatenate([floats(g, b, p["attributes"]["POSITION"]) for p in ps])
        centre = (xyz.min(axis=0).astype(float) + xyz.max(axis=0)) * 500.
        half = (xyz.max(axis=0).astype(float) - xyz.min(axis=0)) * 500.

        def tr(path, fallback):
            if (j+1, path) in tracks:
                return floats(g, b, tracks[j+1, path])[:88].astype(float)
            return np.array(node.get(path, fallback), float)[None, :]

        r = Rotation.from_quat(tr("rotation", [0, 0, 0, 1])).as_matrix()
        mid = r @ centre + tr("translation", [0, 0, 0]) * 1000.
        span = abs(r) @ half
        lo[:, j], hi[:, j] = mid - span, mid + span
    return lo, hi


def lift(raw):
    g, b = unpack(raw)
    tracks = parts(g, b)
    nodes = g["nodes"]
    spine, = [i for i, n in enumerate(nodes) if n["name"] == "Coil__spindle"]
    z = floats(g, b, tracks[spine, "translation"])[:, 2].astype(float)
    base_height = bounds(g, b, 87)[1]
    require(abs(base_height - 576.004006) < .001, "unexpected original height")
    delta = (600. - base_height) * .001 * (z - z[0]) / (z[87] - z[0])
    require(min(delta) == 0 and np.array_equal(delta, delta[::-1]), "asymmetric motion")
    require(len(set(tracks.values())) == len(tracks), "shared track")
    for j, node in enumerate(nodes):
        weight = gain(node["name"])
        if weight:
            floats(g, b, tracks[j, "translation"])[:, 2] += weight * delta
    return pack(g, b)


def check(raw, saved):
    old, ref = unpack(raw)
    g, b = unpack(saved)
    require(g == old, "only binary translation data may change")
    tracks = parts(g, b)
    names = [n["name"] for n in g["nodes"][1:]]
    weights = np.array([gain(n) for n in names])
    require(np.count_nonzero(weights) == 521, "assembly selection")
    require(set(weights) == {i / 9 for i in range(10)}, "mast ratios")
    saved_copy = b[:]
    shifts = np.zeros((88, len(names)))
    for j in np.flatnonzero(weights):
        i = tracks[j + 1, "translation"]
        z = floats(g, b, i)[:, 2]
        before = floats(old, ref, i)[:, 2]
        require(np.array_equal(z, z[::-1]) and np.all(z[87:118] == z[87]), "not reversible")
        require(np.array_equal(z[:26], before[:26]), "changed a stowed position")
        shifts[:, j] = (z[:88].astype(float) - before[:88]) * 1000
        floats(g, saved_copy, i)[:, 2] = before
    require(saved_copy == ref, "non-lift edits")
    reference = shifts[:, names.index("Coil__spindle")]
    error = np.abs(shifts - reference[:, None] * weights).max()
    require(error < .0001, "incorrect attachment")
    floor, height, _, top = bounds(g, b, 87)
    closed_floor, _, radius, _ = bounds(g, b, 0)
    require(abs(height - 600.) <= .001 and radius <= 175., "dimensions")
    require(max(abs(floor), abs(closed_floor)) < .001, "floor")
    # Open shells are fixed throughout the lift. Use key 76 for both halves and rails.
    clip, = g["animations"]
    for c in clip["channels"]:
        s = clip["samplers"][c["sampler"]]
        if g["accessors"][s["input"]]["count"] == 154:
            node = g["nodes"][c["target"]["node"]]
            node[c["target"]["path"]] = floats(g, b, s["output"])[76].tolist()
    lo, hi = boxes(g, b, tracks)
    # Sweep the correction from zero to the full lift at every changed STEP pose.
    # For each cross-group pair, bound the full relative displacement along Z.
    # Within one group the only possible change is float32 rounding (see error).
    minimum = np.inf
    nearest = None
    checks = 0
    slides = [names.index("Coil__pylon" + str(i)) for i in range(10)]
    faces = {tuple(pair) for pair in zip(slides[1:], slides[:-1])}
    overlap = np.inf
    count = 0
    for k in np.flatnonzero(reference):
        for weight in np.unique(weights)[1:]:
            left = np.flatnonzero(weights == weight)
            right = np.flatnonzero(weights < weight)
            rel = shifts[k, left, None] - shifts[k, right]
            require(rel.min() >= 0., "relative lift direction")
            a = lo[k, left, None] - hi[k, right]
            a[:, :, 2] -= rel
            sep = np.maximum(a, lo[k, right] - hi[k, left, None]).max(axis=2)
            for i, j in zip(*np.where(sep < .0005)):
                x, y = left[i], right[j]
                require((x, y) in faces, f"unresolved pair at {k}: {names[x]} / {names[y]}")
                require(abs(lo[k, x, 0] - hi[k, y, 0]) < .0001, "mast face")
                overlap = min(overlap, hi[k, y, 2] - lo[k, x, 2])
                sep[i, j] = np.inf
                count += 1
            checks += sep.size
            if sep.min() < minimum:
                i, j = np.unravel_index(sep.argmin(), sep.shape)
                minimum = sep[i, j]
                nearest = [int(k), names[left[i]], names[right[j]]]
    require(count == len(faces)*62 and overlap > 5 and minimum > .5, "slide fit")
    return dict(source=digest(raw), output=digest(saved), changed_parts=521,
                open_height_mm=round(height, 6), closed_radius_mm=round(radius, 6),
                top_part=top, lift_mm=round(reference[-1], 6),
                max_joint_shift_error_mm=round(float(error), 9),
                cross_group_checks=checks, slide_face_checks=count,
                min_overlap_mm=round(float(overlap), 6), min_clearance_mm=round(float(minimum), 6),
                closest_key_and_parts=nearest)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path, help="directory created by retime.py")
    args = cli.parse_args()
    raw = (args.out / "72TS4060-CoreDeploy205.glb").read_bytes()
    expected = json.loads(Path(__file__).with_name("results.json").read_bytes())["4060"]["output"]
    require(digest(raw) == expected, "wrong input")
    path = args.out / "72TS4060-CoreDeploy205-lift.glb"
    candidate = lift(raw)
    if not path.exists():
        check(raw, candidate)
        with path.open("xb") as f:
            f.write(candidate)
    saved = path.read_bytes()
    require(saved == candidate, "existing output differs")
    print(json.dumps(check(raw, saved), indent=2))


if __name__ == "__main__":
    main()
