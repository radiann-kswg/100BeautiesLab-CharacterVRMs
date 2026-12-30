"""Prepare independent full-node samples for TSJoin13Probe in the isolated project."""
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
assert case in ("full","smooth","lite","serial","feed","view","support")
out = root / case
out.mkdir(exist_ok=True, parents=True)
assert not (out/"results.json").exists()
base_run = case == "full"
normal_dir = "72TS-NormalVRM-r12" if base_run else "72TS-Smooth-r13"
rev = "r12" if base_run else "r13"
if case=="serial":
    normal_dir,rev="72TS-Serial-r14","r14"
light = case in ("lite","serial")
armed_dir = sys.argv[3] if light else "72TS-BodyDock-r12b"
assert Path(armed_dir).name==armed_dir and armed_dir.startswith("72TS-")
pins = {
    "4030":"e4a4a923d24f7c270db9db58b3086ee925f10ef207db56bbec1764101d5e0e98",
    "4052":"c23555dc44263cf54ac7c3a7e402b8661c39ecc8adc2095b99e53676b96ac5f4",
}

if case in ("feed","view"):
    pins={"4060":"7e75beebce98c6a959e4b62db853dbf2f566ad1a7c8115e7549791ef9368782c"}
if case=="support":
    pins={"4060N":"3e6942e1d19af592a20cb153b558d5ca2e3e1844e14a7c4cd484f3c3c4452e9d"}
for unit in (() if case in ("feed","view","support") else ("4030", "4052")):
    loc = src / normal_dir / unit
    support = json.loads((loc / "support.json").read_bytes())
    stats = json.loads((loc / "readback.json").read_bytes())
    assert support["motion"] == stats["shell"] and support["vrm"] == stats["vrm"]
    assert stats["input_revision"] == rev and stats["triangles"] <= 300000
    assert support["rigidSupports"] > 0
    original=json.loads((src/"72TS-NormalVRM-r12"/unit/"support.json").read_bytes())
    if case=="serial":
        assert support["source_ball"]==original["ball"] and support["serial"]=="Dial__Serial"
        assert support["ball"]==hashlib.sha256((loc/"ball.glb").read_bytes()).hexdigest()
        assert support["vrm"]=={"4030":"2bb75b7b684be3f940be62d493163b2dbc31c6b1d62236c397abd2f19502f044",
                               "4052":"39e0e1ef41004d0a37d1bb9013770a261b8441ed1fb9d46b894f8e4866b531f7"}[unit]
    else:
        assert support["ball"] == original["ball"]
    meta=json.loads((src/armed_dir/unit/"build.json").read_bytes())
    if light:
        pins[unit]={"4030":"71210b3c3d3b3ecf93cf9c15800c9a14864505e37dc01741f146e9938d052342",
                    "4052":"63d75cbad231ab66ae0ba12e634a2866e012f90f4e468227a07ca2bf475520a6"}[unit]
        assert meta["stage"]=="lite-r12"
        assert meta["inputs"]["ball"]==hashlib.sha256((src/"72TS-ClosedLite-r12"/unit/"ball.glb").read_bytes()).hexdigest()
        assert meta["triangles"]<=250000 and meta["inputs"]["ball"]!=original["ball"]
    else:
        assert meta["inputs"]["ball"]==original["ball"] and meta["inputs"]["normal"]==original["vrm"]
        assert meta["rigidSupports"]==original["rigidSupports"]
    assert meta["vrm"]==pins[unit]
    pins[unit+"N"] = support["vrm"]


def sourcefile(rel):
    path=here.parent/rel
    if rel.startswith("72TS4060-Armor-r12/") and not path.is_file():
        import os
        path=Path(os.environ["TS4060_FIT"])/rel
    return path

def prep(k):
    normal = k.endswith("N")
    unit = k[:4]
    hidden = 0
    if case in ("feed","view"):
        rel="72TS4060-BodyDock-r12/4060/72TS4060-Armored-WIP.vrm"
        marks=["Transfer__Core","Ramp__Leaf","Support__-1","Support__1","Follower__-1","Follower__1","Feed__-1_3","Feed__1_3"]
        meta=json.loads(((src/rel).parent/"build.json").read_bytes())
        assert meta["vrm"]==pins[k] and meta["supportKeys"]==3525 and meta["feedKeys"]==1667
        assert meta["glb"]==hashlib.sha256(((src/rel).parent/"dock.glb").read_bytes()).hexdigest()
    elif case=="support":
        rel="72TS4060-Armor-r12/72TS4060-Normal-r12-WIP.vrm"
        marks=["Landing__pad","Head__TS head","Arm__deck1__a6","Arm__deck1__b0","Bogie__-1__-1__upright1","Armor__Coil07","Arm__deck3__b0","Arm__deck3__base","Arm__deck3__pad",
               "Arm__coilT__b0","Arm__coilB__b0","Arm__coilF__b0"]
    elif normal:
        rel = f"{normal_dir}/{unit}/72TS{unit}-Normal-{rev}-WIP.vrm"
        marks = ["Landing__pad", "Armor__Crown", "Head__Plaque"]
    else:
        rel = f"{armed_dir}/{k}/72TS{k}-Armored-WIP.vrm"
        marks = ["Transfer__Core", "LowerKeeper__-1", "LowerKeeper__1", "Ring"]
        if k=="4052":
            for side in ["-1","1"]:
                marks += ["Send__"+side+"_4", "Hang__"+side+"_0", "Hang__"+side+"_4"]
        base = (src / rel).parent
        meta = json.loads((base/"build.json").read_bytes())
        dock = (base/"dock.glb").read_bytes()
        assert (light or meta["stage"]=="r12b") and meta["glb"] == hashlib.sha256(dock).hexdigest()
        doc = json.loads(dock[20:20+struct.unpack_from("<I",dock,12)[0]])
        node, = [n for n in doc["nodes"] if n["name"]=="Transfer__Core"]
        hidden = sum(doc["accessors"][pr["indices"]]["count"]//3 for pr in doc["meshes"][node["mesh"]]["primitives"])
        hidden -= meta["collapsed"].get("Transfer__Core",{}).get("total",0)
        assert hidden==meta["triangles"]-{"4030":160413,"4052":149878}[k]
        if not light:assert hidden == {"4030":219842,"4052":268526}[k]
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
    if case=="serial" and normal:
        marks.append("Dial__Serial")
        assert sum(nd["name"]=="Dial__Serial" for nd in ns)==1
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
    return dict(id=k, hidden=hidden, sha=sha, tri=tri, file=rel, keys=len(keys), marks=marks, grid=count,
                extra=len(times)-count, nodes=len(ns), channels=len(a["channels"]), reversalMM=err,
                skins=len(d["skins"]), player=hashlib.sha256((src/"72TS-Unity-r12"/"TSJoin12Player.cs.txt").read_bytes()).hexdigest())


m = dict(items=[prep(k) for k in pins])
(out/"inputs.json").write_text(json.dumps(m, indent=2)+"\n", newline="\n")
