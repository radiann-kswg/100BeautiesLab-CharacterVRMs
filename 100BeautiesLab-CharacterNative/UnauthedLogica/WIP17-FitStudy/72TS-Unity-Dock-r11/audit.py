"""Independent checks of Unity Play Mode measurements. Units are millimetres."""
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parent
OUT = Path(sys.argv[1])
SHOTS = (0, 6, 12, 34, 56, 80, 102, 124, 148, 170, 192, 198, 204)
ARMED = (0,90,150,151,192,202,217,245,265,300,335,355,383,398,408,449,450,510,600)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify(item):
    k = item["id"]
    count = item["grid"]
    normal = k == "4060N"
    assert item["sha"] == sha(Path((OUT/(k+".path")).read_text("utf8")))
    assert item["player"] == sha(ROOT / "TSDock11Player.cs.txt")
    with (OUT / (k + ".bin")).open("rb") as f:
        n, nt = struct.unpack("<ii", f.read(8))
        assert n == item["nodes"] and nt == item["extra"] + count
        parents = []
        names = []
        for _ in range(n):
            parent, length = struct.unpack("<ii", f.read(8))
            parents.append(parent)
            names.append(f.read(length).decode())
        times = np.fromfile(f, "<f4", nt)
        data = np.fromfile(f, "<f4").reshape(nt, n, 7).astype(float)
    rows = np.loadtxt(OUT / (k + ".csv"), delimiter=",", skiprows=1)
    assert rows.shape == (nt, 7+len(item["marks"])*3) and np.isfinite(rows).all(), rows.shape
    assert np.array_equal(rows[:, 0], np.arange(nt))
    assert np.array_equal(rows[:, 1].astype("<f4"), times)
    assert not rows[:, 6].any() and rows[:, 2].max() < .01 and rows[:, 4].max() < .01
    positions = []
    for name in item["marks"]:
        i = names.index(name)
        p = data[:, i, :3]
        i = parents[i]
        while i != -1:
            p = Rotation.from_quat(data[:, i, 3:]).apply(p) + data[:, i, :3]
            i = parents[i]
        positions.append(p*1000)
    reference = np.column_stack(positions)
    measured = rows[:, 7:]
    deviation = float(np.max(np.abs(measured - reference)))
    reverse = float(np.max(np.abs(measured[:count] - measured[count-1::-1])))
    assert max(deviation, reverse) < .01, (k, deviation, reverse)
    baked = np.loadtxt(OUT / (k + "-baked.csv"), delimiter=",", skiprows=1)
    assert baked.shape == (4, 5) and np.isfinite(baked).all()
    assert np.array_equal(baked[:, 0], [-1, 0, count//2, count-1]) and np.all(baked[:, 1] == baked[0, 1])
    assert np.max(np.abs(baked[1][1:]-baked[3][1:])) < .01
    if normal:
        assert np.max(np.abs(measured[:, 1]-2.)) < .01
        assert np.max(np.abs(baked[:, 2])) < .01
        assert np.max(np.abs(baked[[0, 2], 3] - 600)) < .01
        assert np.max(np.abs(baked[[1, 3], 4] - 174.931673)) < .01
    images = {}
    shots = SHOTS if normal else ARMED
    details = (["000-number","204-number","102-plate","102-inspect","102-front","102-back","102-side"] if normal
               else ["000-front","151-dock","202-dock","265-dock","300-dock"])
    if k == "4060":
        details += ["202-tread","202-rear"]
    for label in [f"{i:03}" for i in shots] + details:
        path = OUT / f"{k}-{label}.png"
        with Image.open(path) as img:
            assert img.size == (1680, 1260)
            im = np.asarray(img.convert("RGB"), dtype=np.int16)
        y, x = np.where(np.max(np.abs(im-im[0, 0]), axis=2) > 10)
        assert x.size > 1000, path
        border = int(min(x.min(), y.min(), 1679-x.max(), 1259-y.max()))
        if "-" not in label:
            assert border >= 5, (path, border)
        images[label] = dict(sha256=sha(path), border=border)
    for i in shots:
        assert images[f"{i:03}"]["sha256"] == images[f"{count-1-i:03}"]["sha256"], (k, i)
    if normal:
        assert images["000-number"]["sha256"] == images["204-number"]["sha256"]
    return dict(id=k, vrm=item["sha"], nodes=n, samples=nt, keys=item["keys"], tracks=item["channels"],
                skins=item["skins"], triangles=item["tri"], rest_top_mm=float(baked[0,3]),
                deployed_top_mm=float(baked[2,3]), closed_radius_mm=baked[[1,3],4].tolist() if normal else None,
                baked_vertices=int(baked[0,1]), floor_mm=baked[:,2].tolist(), mid_position_mm=measured[count//2,:3].tolist(),
                max_local_mm=float(rows[:,2].max()), max_angle_deg=float(rows[:,4].max()),
                max_world_mm=deviation, reverse_mm=reverse, images=images)


if __name__ == "__main__":
    reports = []
    for entry in json.loads((OUT / "inputs.json").read_bytes())["items"]:
        r = verify(entry)
        print(r["id"], r["samples"], r["max_world_mm"], r["deployed_top_mm"], r["closed_radius_mm"])
        reports.append(r)
    assert [r["id"] for r in reports] == ["4060","4030","4052","4060N"]
    (OUT / "results.json").write_text(json.dumps(reports, indent=2)+"\n", "utf8", newline="\n")
