"""Independent CSV checks for the UniVRM Play Mode test."""
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parent
REV = sys.argv[2] if len(sys.argv) > 2 else "r06"
DATA = ROOT.parent / {"r06": "72TS-NormalVRM-r06", "r07": "72TS4060-Pivot-r07", "detail": "."}[REV]
OUT = Path(sys.argv[1])
SHOTS = (0, 6, 12, 34, 56, 80, 102, 124, 148, 170, 192, 198, 204)
if REV == "r07":
    SHOTS = tuple(sorted((*SHOTS, 8, 9, 10, 11, 193, 194, 195, 196)))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify(item):
    k = item["id"]
    assert item["sha"] == sha(DATA / item["file"])
    assert item["player"] == sha(ROOT / "TSNormalPlayer.cs.txt")
    with (OUT / (k + ".bin")).open("rb") as f:
        n, nt = struct.unpack("<ii", f.read(8))
        assert n == item["nodes"] and nt == item["extra"] + 205
        parents = []
        names = []
        for _ in range(n):
            parent, length = struct.unpack("<ii", f.read(8))
            parents.append(parent)
            names.append(f.read(length).decode())
        times = np.fromfile(f, "<f4", nt)
        data = np.fromfile(f, "<f4").reshape(nt, n, 7).astype(float)
    rows = np.loadtxt(OUT / (k + ".csv"), delimiter=",", skiprows=1)
    assert rows.shape == (nt, 23) and np.isfinite(rows).all(), rows.shape
    assert np.array_equal(rows[:, 0], np.arange(nt))
    assert np.array_equal(rows[:, 1].astype("<f4"), times)
    assert not rows[:, 6].any() and rows[:, 2].max() < .01 and rows[:, 4].max() < .01
    indices = [names.index(t) for t in ("Landing__pad", "Shell__-1", "Shell__1", "Head__TS head",
                                        "Head__Plaque", "Head__TS handle")]
    positions = []
    for i in indices:
        p = data[:, i, :3]
        i = parents[i]
        while i != -1:
            p = Rotation.from_quat(data[:, i, 3:]).apply(p) + data[:, i, :3]
            i = parents[i]
        positions.append(p*1000)
    reference = np.column_stack([positions[0][:, 1]]+positions[1:])
    measured = rows[:, 7:]
    deviation = float(np.max(np.abs(measured - reference)))
    reverse = float(np.max(np.abs(measured[:205] - measured[204::-1])))
    assert max(deviation, reverse) < .01, (k, deviation, reverse)
    assert np.max(np.abs(measured[:, 0]-2.)) < .01
    baked = np.loadtxt(OUT / (k + "-baked.csv"), delimiter=",", skiprows=1)
    assert baked.shape == (4, 5) and np.isfinite(baked).all()
    assert np.array_equal(baked[:, 0], [-1, 0, 102, 204]) and np.all(baked[:, 1] == baked[0, 1])
    assert np.max(np.abs(baked[:, 2])) < .01
    assert np.max(np.abs(baked[[0, 2], 3] - (610 if k=="4030" else 600))) < .01
    assert np.max(np.abs(baked[[1, 3], 4] - 174.931673)) < .01
    images = {}
    details = ["102-detail", "102-close"] if REV == "detail" else []
    for label in [f"{i:03}" for i in SHOTS] + ["000-number", "204-number", "102-plate",
                                                "102-inspect", "102-front", "102-back", "102-side"] + details:
        path = OUT / f"{k}-{label}.png"
        im = np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)
        assert im.shape == (720, 960, 3)
        y, x = np.where(np.max(np.abs(im-im[0, 0]), axis=2) > 10)
        assert x.size > 1000, path
        border = int(min(x.min(), y.min(), 959-x.max(), 719-y.max()))
        if "-" not in label:
            assert border >= 5, (path, border)
        images[label] = dict(sha256=sha(path), border=border)
    return dict(id=k, vrm=item["sha"], nodes=n, samples=nt, keys=item["keys"], tracks=item["channels"],
                skins=item["skins"], triangles=item["tri"], rest_top_mm=float(baked[0,3]),
                deployed_top_mm=float(baked[2,3]), closed_radius_mm=baked[[1,3],4].tolist(),
                baked_vertices=int(baked[0,1]), floor_mm=baked[:,2].tolist(),
                max_local_mm=float(rows[:,2].max()), max_angle_deg=float(rows[:,4].max()),
                max_world_mm=deviation, reverse_mm=reverse, images=images)


if __name__ == "__main__":
    reports = []
    for entry in json.loads((OUT / "inputs.json").read_bytes())["items"]:
        r = verify(entry)
        print(r["id"], r["samples"], r["max_world_mm"], r["deployed_top_mm"], r["closed_radius_mm"])
        reports.append(r)
    assert [r["id"] for r in reports] == {"r07":["4060"], "detail":["4030","4052"], "r06":["4030","4052","4060"]}[REV]
    (OUT / "results.json").write_text(json.dumps(reports, indent=2)+"\n", "utf8", newline="\n")
