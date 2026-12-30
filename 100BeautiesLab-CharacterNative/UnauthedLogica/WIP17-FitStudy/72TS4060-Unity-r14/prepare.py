"""Prepare independent full-node samples for TSJoin14Probe in the isolated project."""
import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

here = Path(__file__).resolve().parent
src = here.parent
root = Path(sys.argv[1])
case = sys.argv[2]
assert case in ("feed","view","support","join")
out = root / case
out.mkdir(exist_ok=True, parents=True)
assert not (out/"results.json").exists()
pins = {"4060":"33fbebc4b1f1ab7a6dfa3122c6d543f1ef4172a84df2898fbbe50e38d5965282", "4060N":"1b6301af1ce6fd657f32d63aa960c84493087d4dc7bff4cfca937abf701c8310"}
if case=="join":
    items=[]
    for prefix in ("feed","support"):
        folder=root/prefix
        item,=json.loads((folder/"inputs.json").read_bytes())["items"]
        assert item["sha"]==pins[item["id"]]
        items.append(item)
    (out/"inputs.json").write_text(json.dumps(dict(items=items),indent=2)+"\n",newline="\n")
    sys.exit(0)

def sourcefile(rel):
    path=here.parent/rel
    if rel.startswith("72TS4060-Armor-r12/") and (not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=pins["4060N"]):
        import os
        path=Path(os.environ["TS4060_FIT"])/rel
    return path

def prep(k):
    normal = k.endswith("N")
    unit = k[:4]
    hidden = 0
    if case in ("feed","view"):
        rel="72TS4060-BodyDock-Lite-r13/4060/72TS4060-Armored-WIP.vrm"
        marks=["Transfer__Core","Ramp__Leaf","Support__-1","Support__1","Follower__-1","Follower__1","Feed__-1_3","Feed__1_3"]
        meta=json.loads(((src/rel).parent/"build.json").read_bytes())
        assert meta["vrm"]==pins[k] and meta["supportKeys"]==3525 and meta["feedKeys"]==1667
        assert meta["glb"]==hashlib.sha256(((src/rel).parent/"dock.glb").read_bytes()).hexdigest()
        hidden = meta["triangles"] - 145982
        assert hidden == meta["transferTriangles"] == 103518
        assert meta["inputs"]["normal"]==pins["4060N"] and meta["stage"]=="lite-r13"
        ball=src/"72TS4060-ClosedLite-r13"/"ball.glb"
        assert meta["inputs"]["ball"]==hashlib.sha256(ball.read_bytes()).hexdigest()=="a7866ad648951718a5b10d4eef870fc95824d1a6cf7ebb827a70a3c6269736c8"
        for f,h in meta["files"].items():
            assert hashlib.sha256(((src/rel).parent/f).read_bytes()).hexdigest()==h
    elif case=="support":
        rel="72TS4060-Armor-r12/72TS4060-Normal-r12-WIP.vrm"
        marks=["Landing__pad","Head__TS head","Arm__deck1__a6","Arm__deck1__b0","Bogie__-1__-1__upright1","Armor__Coil07","Arm__deck3__b0","Arm__deck3__base","Arm__deck3__pad",
               "Arm__coilT__b0","Arm__coilB__b0","Arm__coilF__b0"]
        shell=sourcefile(rel).with_name("72TS4060-Armor-r12.glb")
        assert hashlib.sha256(shell.read_bytes()).hexdigest()=="a7aff8ad4c3bbba44f6580d516616c26a22efb0ddbf666820f5477916c2698fc"
        marks += ["Bogie__-1__1__long5"]
    p = sourcefile(rel)
    (out / (k+".path")).write_text(str(p), encoding="utf8")
    b = p.read_bytes()
    sha = hashlib.sha256(b).hexdigest()
    assert sha == pins[k], p
    n = struct.unpack_from("<I", b, 12)[0]
    d = json.loads(b[20:20+n])
    ns = d["nodes"]
    if case=="support":
        assert sum(nd["name"].startswith("Arm__") for nd in ns)>0
        assert sum("__return" in nd["name"] for nd in ns)>=28
    a, = [an for an in d["animations"] if an["name"] == "CoreDeploy"]
    assert len(d["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]) == 19
    assert len({nd["name"] for nd in ns}) == len(ns)
    assert set(marks) <= {nd["name"] for nd in ns}
    tri = sum(d["accessors"][pr["indices"]]["count"]//3 for m in d["meshes"] for pr in m["primitives"])

    assert tri==(258412 if normal else meta["triangles"])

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
    return dict(id=k, hidden=hidden, sha=sha, tri=tri, file=rel, keys=len(keys), marks=marks, grid=count,
                extra=len(times)-count, nodes=len(ns), channels=len(a["channels"]), reversalMM=err,
                skins=len(d["skins"]), player=hashlib.sha256((src/"72TS-Unity-r12"/"TSJoin12Player.cs.txt").read_bytes()).hexdigest())


m = dict(items=[prep("4060N" if case=="support" else "4060")])
(out/"inputs.json").write_text(json.dumps(m, indent=2)+"\n", newline="\n")
