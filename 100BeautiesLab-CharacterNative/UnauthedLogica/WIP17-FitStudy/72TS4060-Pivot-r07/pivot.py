"""72TS4060 r07. Reuse the r06 rig, meshes, keys, stamps and the existing rail seats."""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "72TS-CoreDeploy205-r06"
NORMAL = HERE.parent / "72TS-NormalVRM-r06"
sys.path.insert(0, str(NORMAL))
import build
import verify
from retime import clocks, digest, floats, pack, require, unpack

BASE = "5cef244a67fac89af4e078cf3e41833f2c43c3c53949ba57912a4b3e668d8dab"
SPLIT = 64.5
TURN = 45.
STROKES = {-1: 412., 1: 320.}
PIVOT = 43.
SLIDE_KEYS = 54
VRM = "72TS4060-Normal-r07-WIP.vrm"
GLB = "72TS4060-Pivot-r07.glb"


def store(path, data):
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    require(path.read_bytes() == data, "output exists and differs: " + path.name)


def mirror(a):
    return np.concatenate([a, a[-2::-1], a[:1]], axis=0)


def smooth(v):
    u = np.clip(v, 0., 1.)
    return u*u*(3.-2.*u)


def mechanism():
    raw = (SOURCE/"72TS4060-CoreDeploy205-lift.glb").read_bytes()
    require(digest(raw) == BASE, "r06 source")
    g, b = unpack(raw)
    a, = g["animations"]
    sclk = clocks(g)[154]
    tracks = {}
    for ch in a["channels"]:
        samp = a["samplers"][ch["sampler"]]
        if samp["input"] == sclk:
            require(ch["target"]["path"] == "translation", "unexpected shell rotation")
            tracks[ch["target"]["node"]] = samp["output"]
    require(len(tracks) == 38 and len(set(tracks.values())) == 38, "shared shell paths")
    # Original meshes were built with a +Y split. Keep the mesh data, including UVs.
    axis = Rotation.from_euler("z", SPLIT-90, degrees=True)
    direction = axis.apply([0., 1., 0.])
    clock = np.arange(77, dtype=float)
    progress = smooth(clock/SLIDE_KEYS)
    yaw = -TURN*smooth((clock-SLIDE_KEYS)/(76-SLIDE_KEYS))
    pivot_turn = Rotation.from_euler("z", yaw[:, None], degrees=True)
    # Unequal guide lengths permit equal engagement at full travel.
    # 18 interfaces, followed by the wider terminal shoe seat.
    lengths = np.array([22.55 + .55*j for j in range(18)])
    for i, p in enumerate(g["nodes"]):
        name = p["name"]
        if not name.startswith(("Shell__", "ShellRail__")):
            require(i not in tracks, "foreign shell track")
            continue
        kind, sign, *rail = name.split("__")
        sign = int(sign)
        stroke = STROKES[sign]
        p["rotation"] = axis.as_quat().tolist()
        rest = axis.apply(p["translation"])
        p["translation"] = rest.tolist()
        if rail:
            stage = int(rail[0])
            overlap = (lengths.sum()-stroke)/18.
            stroke = float((lengths[:stage]-overlap).sum())
        if stroke == 0:
            require(i not in tracks, "moving foot")
            continue
        delta = sign*stroke*.001*progress[:, None]*direction
        pos = rest + delta
        if kind == "Shell" and sign < 0:
            # The front shell can yaw only once the last rail stops. Its shoe centre
            # stays on the same point of that rail. The back shell stays aligned.
            lever = sign*PIVOT*.001*direction
            pos = pos + lever - pivot_turn.apply(lever)
            hinge = i
        values = floats(g, b, tracks[i])
        require(values.shape == (154, 3), "shell clock")
        values[:] = mirror(pos)
        accessor = g["accessors"][tracks[i]]
        if "min" in accessor:
            accessor.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
    del values
    # Append exactly one rotation track; do not rewrite an internal joint.
    q = mirror((pivot_turn*axis).as_quat()).astype("<f4")
    view = len(g["bufferViews"])
    g["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=q.nbytes))
    g["accessors"].append(dict(bufferView=view, componentType=5126, count=len(q), type="VEC4"))
    a["channels"].append(dict(sampler=len(a["samplers"]), target=dict(node=hinge, path="rotation")))
    a["samplers"].append(dict(input=sclk, output=len(g["accessors"])-1, interpolation="STEP"))
    g["asset"]["generator"] = "72TS4060 r07 / front shell pivot"
    g["nodes"][0]["extras"]["pivotSource"] = BASE
    buf = bytes(b) + q.tobytes()
    g["buffers"][0]["byteLength"] = len(buf)
    return pack(g, buf)


def make(output):
    output.mkdir(exist_ok=True, parents=True)
    blob = mechanism()
    store(output/GLB, blob)
    d, b = unpack(blob)
    actor = "72TS4060-Normal-A"
    src = HERE.parent / "72TS-Unity-r01" / "Models" / actor / (actor+"-WIP.vrm")
    template = src.read_bytes()
    require(digest(template) == build.TEMPLATES["4060"], "VRM source")
    w, bind = build.skeleton(unpack(template)[0], d, b)
    build.skinned(w, d, b, bind)
    w.g["extensions"]["VRMC_vrm"]["meta"]["version"] = "WIP-TS350-r07"
    w.g["asset"]["generator"] = "72TS4060 r07 / CoreDeploy205"
    w.g["buffers"] = [dict(byteLength=len(w.buf))]
    store(output/VRM, pack(w.g, w.buf))
    verify.GLB = output
    r = verify.inspect(output/VRM, "4060")
    require(r["parts"] == 1162 and r["triangles"] == 104342 and r["tracks"] == 1380, "inventory")
    r.update(base=BASE, split_deg=SPLIT, turn_deg=TURN, front_mm=STROKES[-1], rear_mm=STROKES[1],
             pivot_mm=PIVOT, slide_keys=SLIDE_KEYS)
    store(output/"readback.json", (json.dumps({"4060": r}, indent=2)+"\n").encode())
    print(r)


if __name__ == "__main__":
    make(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE)
