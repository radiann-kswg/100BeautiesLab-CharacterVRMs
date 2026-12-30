"""Join the r07 mechanisms to the existing H rigs. No files in Assets are written."""
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
import h_rig as h

PINS = {
    "4030": "c8445a65d2a95127ae2b07fccc328ebbbcfc8b5ead0030e09a6300e9120c603a",
    "4052": "8aafbda83c1ae295e6e672df208420fde8a680779b692fe8d1a66f8e53c5bb8d",
    "4060": "519b574d67a86c2d732539783028a47d2cbe3910a7a0e2178f2a9ac2e86df17f",
}


def carrier(k):
    if k == "4060":
        return HERE.parent/"72TS4060-Pivot-r07/72TS4060-H-Pivot-r07.glb"
    return HERE.parent/"72TS-Check-Detail-r07"/k/f"72TS{k}-H-Detail-r07.glb"


def target(k, root=HERE):
    return root/("72TS"+k)/f"72TS{k}-Armored-WIP.vrm"


def save(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError(path)
    else:
        with path.open("xb") as stream:
            stream.write(data)


def make(k, root):
    base, source = h.base(k), carrier(k)
    assert h.sha(source) == PINS[k] == h.read(source.parent/"carrier.json")["sha"]
    original, raw = h.unpack(base)
    payload, src = h.unpack(source)
    model = h.exterior(k, original)
    writer = h.Writer(model)
    removed = h.armor(k, original, raw, writer)
    nodes, ids, mats = h.insert(k, writer, payload, src)
    dropped = {}
    batches = h.mechanism(k, payload, src, writer, nodes, ids, mats, dropped)
    h.motion(k, original, raw, payload, src, writer, nodes)
    model["asset"]["generator"] = "72TS H / normal r07"
    model["extensions"]["VRMC_vrm"]["meta"]["version"] = "WIP-TS350-H-r07"
    model["nodes"][nodes[0]]["extras"] = dict(clip="CoreDeploy", fps=24, end=600,
                                              source=PINS[k], carrier=h.read(base.parent/"audit.json")["base"])
    assert len(h.names(model)) == len(model["nodes"])
    assert h.count(model) + sum(p["total"] for p in dropped.values()) == h.count(payload)
    file = target(k, root)
    file.parent.mkdir(exist_ok=True, parents=True)
    save(file, h.pack(model, writer.b))
    files = {}
    for key in ("cycle", "lights"):
        side = base.with_name(base.name.replace("WIP.vrm", key+".json"))
        dest = file.parent/side.name
        save(dest, side.read_bytes())
        files[dest.name] = h.sha(dest)
    saved, _ = h.unpack(file)
    assert len(saved["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]) == 19
    assert [a["name"] for a in saved["animations"]] == ["CoreDeploy", "cycle"]
    info = dict(id=k, file=file.name, sha=h.sha(file), rig=h.sha(base), base=h.read(base.parent/"audit.json")["base"], carrier=PINS[k],
                tri=h.count(saved), nodes=len(saved["nodes"]), materials=len(saved["materials"]),
                batches=batches, tracks=len(saved["animations"][0]["channels"]), removed=removed,
                files=files, collapsed=dropped)
    save(file.parent/"build.json", (json.dumps(info, indent=2)+"\n").encode())
    print(k, info["sha"], info["tri"], info["tracks"], len(dropped), flush=True)


if __name__ == "__main__":
    for key in PINS:
        make(key, Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
