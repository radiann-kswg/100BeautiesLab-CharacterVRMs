"""Prepare independent full-node samples for TSDock11Probe in the isolated project."""
import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

here = Path(__file__).resolve().parent
src = here.parent
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
pins = {
    "4060": "0b3a99de4a87451d605f8e1702d7a84e044b8c033accde4d714a1a2f843e6f34",
    "4030": "9c084b01561300706b4b3e47fe82364c35dc35da6b18895342bd185e2b7221ba",
    "4052": "25936060a08a23f18a741b5d0c749439a243e90165a8a9859483117887341dcc",
    "4060N": "7ae52705d336d8061a785aa9a693ea9690fe794dbd49311d8550e204aac0e5f2"
}


def prep(k):
    normal = k == "4060N"
    if normal:
        rel = "72TS4060-Armor-r11/72TS4060-Normal-r11-WIP.vrm"
        marks = ["Landing__pad", "Armor__Coil07", "Head__TS handle", "Head__TS head", "Head__Plaque"]
    else:
        series = "72TS4060-BodyDock-r11e" if k == "4060" else "72TS-BodyDock-r11"
        rel = f"{series}/{k}/72TS{k}-Armored-WIP.vrm"
        marks = ["Transfer__Core"] + (
            ["Ramp__Leaf", "Support__-1", "Support__1", "Ramp__Slide", "Feed__1_0"]
            if k == "4060" else ["Ring", "Hatch__-1", "Shoe_0", "Clamp__1_0", "UpperKeeper__-1"])
    p = src / rel
    if normal and not p.exists():
        p = src.parents[2] / ".cache/72TS-VRM-r11/peer-0f587fd4" / rel
    (out / (k+".path")).write_text(str(p), encoding="utf8")
    b = p.read_bytes()
    sha = hashlib.sha256(b).hexdigest()
    assert sha == pins[k], p
    n = struct.unpack_from("<I", b, 12)[0]
    d = json.loads(b[20:20+n])
    ns = d["nodes"]
    a, = [an for an in d["animations"] if an["name"] == "CoreDeploy"]
    assert len(d["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]) == 19
    assert len({nd["name"] for nd in ns}) == len(ns)
    assert set(marks) <= {nd["name"] for nd in ns}
    tri = sum(d["accessors"][pr["indices"]]["count"]//3 for m in d["meshes"] for pr in m["primitives"])

    def data(ix):
        x = d["accessors"][ix]
        v = d["bufferViews"][x["bufferView"]]
        assert x["componentType"] == 5126 and "byteStride" not in v
        return np.ndarray((x["count"], dict(SCALAR=1, VEC3=3, VEC4=4)[x["type"]]),
                          "<f", b, n+28+v.get("byteOffset", 0)+x.get("byteOffset", 0))

    parents = [-1]*len(ns)
    for i, nd in enumerate(ns):
        assert not {"matrix", "scale"} & nd.keys()
        for child in nd.get("children", []):
            parents[child] = i
    count = 205 if normal else 601
    grid = np.arange(count, dtype="f")/np.float32(24)
    keys = np.unique(np.concatenate([data(j["input"]).ravel() for j in a["samplers"]]))
    if normal:
        edges = np.r_[np.nextafter(keys[1:], np.float32(0)), keys, np.nextafter(keys[:-1], np.float32(9))]
    else:
        assert np.isin(grid, keys).all()
        edges = np.r_[keys, (keys[:-1]+keys[1:])*np.float32(.5)]
    times = np.r_[grid, np.setdiff1d(edges, grid)]
    assert keys.min() == 0 and keys.max() == grid[-1]
    assert np.isin(edges, times).all()
    rest = [nd.get("translation", [0,0,0])+nd.get("rotation", [0,0,0,1]) for nd in ns]
    v = np.broadcast_to(np.array(rest, "<f"), (len(times),len(ns),7)).copy()
    for c in a["channels"]:
        tar = c["target"]
        j = a["samplers"][c["sampler"]]
        t = data(j["input"]).ravel()
        y = data(j["output"])
        assert (np.diff(t) > 0).all()
        if j["interpolation"] == "STEP":
            z = y[np.maximum(0, np.searchsorted(t, times, side="right")-1)]
        else:
            assert j["interpolation"] == "LINEAR"
            if tar["path"] == "rotation":
                z = Slerp(t.astype(float), Rotation.from_quat(y))(times.astype(float)).as_quat()
            else:
                z = np.column_stack([np.interp(times, t, column) for column in y.T])
        v[:,tar["node"],dict(translation=slice(3),rotation=slice(3,None))[tar["path"]]] = z
    assert np.max(np.abs(np.array(rest)-v[102 if normal else 0])) < 1e-6
    v[:,:,[0,4,5]] *= -1
    assert np.isfinite(v).all()
    err = float(np.max(np.abs(v[:count,:,:3]-v[count-1::-1,:,:3]))*1000)
    assert err == 0
    with (out/(k+".bin")).open("wb") as f:
        f.write(struct.pack("<ii", len(ns), len(times)))
        for i, nd in enumerate(ns):
            name = nd["name"].encode()
            f.write(struct.pack("<ii", parents[i], len(name)))
            f.write(name)
        times.astype("<f").tofile(f)
        v.tofile(f)
    print(k, len(ns), len(times), len(keys), tri, flush=True)
    return dict(id=k, sha=sha, tri=tri, file=rel, keys=len(keys), marks=marks, grid=count,
                extra=len(times)-count, nodes=len(ns), channels=len(a["channels"]), reversalMM=err,
                skins=len(d["skins"]), player=hashlib.sha256((here/"TSDock11Player.cs.txt").read_bytes()).hexdigest())


m = dict(items=[prep(k) for k in pins])
(out/"inputs.json").write_text(json.dumps(m, indent=2)+"\n", newline="\n")
