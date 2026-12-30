"""Check Unity's measurements against independent dock and transfer results."""
import sys
from pathlib import Path
import json
import numpy as np

here = Path(__file__).resolve().parent
run = Path(sys.argv[1])
path = here.parent / "72TS-Path-r12"
info = json.loads((run / "inputs.json").read_bytes())["items"]


def audit(item):
    k = item["id"]
    rows = np.loadtxt(run / (k + ".csv"), delimiter=",", skiprows=1)
    assert np.all(np.isfinite(rows))
    assert len(rows) == item["extra"] + 805
    assert np.array_equal(rows[:, 0], np.arange(len(rows)))
    main = rows[:805]
    control, = path.glob(k+"-check-*-control.csv")
    ref = np.loadtxt(control, delimiter=",", skiprows=1)
    assert np.array_equal(main[:, 3], ref[:, 4])
    assert np.max(abs(main[:, 1:3] * 24 - ref[:, 1:3])) < .0001
    world = np.loadtxt(str(control).replace("-control.csv", ".csv"), delimiter=",",
                       skiprows=1, usecols=[1, 2, 3])
    center = (world * [-1, -1, 1])[:, [0, 2, 1]]
    error = abs(center[ref[:, 1].astype(int)]-main[:, 8:11])
    parked = main[300:505, 8:11]
    assert np.max(abs(parked-parked[0])) < .0005
    assert np.max(error) < .002
    assert rows[:, 4].max() <= .01 and rows[:, 5].max() <= .01
    assert abs(rows[:, 6:8]).max() < .002
    # The last three XYZ triples belong to the normal model. Only compare them during handover.
    reverse = abs(main[:, 8:-9]-main[::-1, 8:-9]).max()
    normal = abs(main[300:505, -9:]-main[504:299:-1, -9:]).max()
    assert max(reverse, normal) < .002
    lower = main[:, 11:17]
    assert abs(lower[:98]-lower[:-99:-1]).max() < .002
    normals, = [r for r in info if r["id"] == k+"N"]
    edges = np.loadtxt(run / (k + "-normal-edges.csv"), delimiter=",", skiprows=1)
    assert np.array_equal(edges[:, 0], np.arange(205, 205+normals["extra"]))
    assert np.isfinite(edges).all() and edges[:,2:].max() < .01
    images = sorted(run.glob(k+"-*.png"))
    assert len(images) == 43, len(images)
    record = dict(normalSamples=205+len(edges), normalEdgeMM=edges[:,2].max(), normalEdgeDeg=edges[:,3].max(),
                  samples=len(rows), keys=item["keys"], hidden=item["hidden"], captures=len(images),
                  position_mm=rows[:,4].max(), rotation_deg=rows[:,5].max(),
                  parked_unity_mm=parked[0].tolist(), join_mm=rows[:,6].max(),
                  feed_mm=rows[:,7].max() if k=="4052" else None, center_mm=error.max(),
                  dock_reverse_mm=reverse, normal_reverse_mm=normal)
    print(k, record)
    return record


results = {item["id"]:audit(item) for item in info if item["grid"]==601}
assert len(results) == 2
(run / "results.json").write_text(json.dumps(results, indent=2)+"\n",encoding="utf8")
