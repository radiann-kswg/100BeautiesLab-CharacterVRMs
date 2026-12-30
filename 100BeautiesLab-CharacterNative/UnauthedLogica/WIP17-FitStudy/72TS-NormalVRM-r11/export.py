"""Bind the accepted 72TS armour and measure the eight contacts on the closed geometry."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np

HERE = Path(__file__).resolve().parent
FIT = HERE.parent
sys.path[:0] = [str(FIT / "72TS-NormalVRM-r06"), str(FIT / "72TS-Review-r10")]
import build
import verify
import engage
from build import digest, pack, require, unpack

COUNTS = {"4030": 33, "4052": 37}
OLD = FIT / "72TS-ArmorCore-r10"
NEW = FIT / "72TS-ArmorCore-r11"


def store(path, data):
    if isinstance(data, dict):
        data = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if path.exists():
        require(path.read_bytes() == data, "refusing to replace " + str(path))
    else:
        with path.open("xb") as f:
            f.write(data)


def check_armor(g, number):
    nodes = g["nodes"]
    require(sorted(nodes[0]["children"]) == list(range(1, len(nodes))), "assembly hierarchy")
    names = [n["name"] for n in nodes[1:]]
    require(len(names) == len(set(names)), "ambiguous joint names")
    require(not any(n.startswith(("Shell__", "Rail__")) for n in names), "obsolete parts")
    require(sum(n.startswith("Armor__") for n in names) == COUNTS[number], "armour count")
    require("Armor__Crown" in names and "Head__Plaque" in names, "marking plates")
    return names


def bind_gpu_buffers(g):
    """Give GPU loaders an unambiguous target without changing a single vertex."""
    for mesh in g["meshes"]:
        for primitive in mesh["primitives"]:
            for code, indices in ((34962, primitive["attributes"].values()), (34963, [primitive["indices"]])):
                for i in indices:
                    view = g["bufferViews"][g["accessors"][i]["bufferView"]]
                    require(view.setdefault("target", code) == code, "incompatible buffer use")


def check_pair(number, motion, sphere):
    """The weapon and the normal form must start from the same packed surface."""
    moving, closed = verify.File(motion), verify.File(sphere)
    g, ball = moving.g, closed.g
    check_armor(ball, number)
    require(not ball.get("animations") and not ball.get("skins"), "expected rigid closed geometry")
    for field in ("nodes", "materials", "textures", "samplers"):
        require(ball[field] == g[field], "closed model mismatch: " + field)
    def textures(f):
        return [(a["mimeType"], f.view(a["bufferView"])) for a in f.g["images"]]
    require(textures(moving) == textures(closed), "different printed numbering")
    by_name = {n["name"]: n for n in closed.nodes}
    for (name, channel), (_, values) in moving.motion().items():
        default = (0, 0, 0, 1) if channel == "rotation" else (0, 0, 0)
        rest = np.asarray(by_name[name].get(channel, default))
        first = values[0]
        if channel == "rotation" and first @ rest < 0:
            first = -first
        require(np.max(np.abs(first - rest)) < 1e-6, "initial pose: " + name)
    for node in ball["nodes"][1:]:
        def triangles(file):
            mesh = file.g["meshes"][node["mesh"]]
            groups = {}
            for p in mesh["primitives"]:
                indices = file.array(p["indices"]).ravel()
                for key, offset in p["attributes"].items():
                    groups.setdefault((p["material"], key), []).append(file.array(offset)[indices])
            return {key: np.concatenate(values) for key, values in groups.items()}
        a, b = triangles(moving), triangles(closed)
        require(a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) for k in a),
                "different closed surfaces: " + node["name"])


def make_vrm(number, path, out, revision):
    raw = path.read_bytes()
    g, buf = unpack(raw)
    names = check_armor(g, number)
    prefix = f"72TS{number}-Normal-A"
    template = (FIT / "72TS-Unity-r01" / "Models" / prefix / (prefix + "-WIP.vrm")).read_bytes()
    require(digest(template) == build.TEMPLATES[number], "template revision")
    writer, bind = build.skeleton(unpack(template)[0], g, buf)
    counts = build.skinned(writer, g, buf, bind)
    require(not counts["source_zero"] and not counts["bind_zero"], "collapsed faces")
    bind_gpu_buffers(writer.g)
    writer.g["buffers"] = [dict(byteLength=len(writer.buf))]
    writer.g["extensions"]["VRMC_vrm"]["meta"]["version"] = "WIP-TS350-" + revision
    writer.g["asset"]["generator"] = "72TS normal / spherical armour / " + revision
    dest = out / f"72TS{number}-Normal-{revision}-WIP.vrm"
    store(dest, pack(writer.g, writer.buf))
    stats = verify.inspect(dest, number, source=path, serial_nodes=("Armor__Crown",))
    require(stats["shell"] == digest(raw), "motion source changed")
    require(stats["parts"] == len(names), "lost rigids")
    saved = verify.File(dest)
    require([n["name"] for n in saved.nodes[20:20+len(names)]] == names, "joint order")
    require(sum(counts.values()) == stats["triangles"], "unexpected triangle count")
    stats.update(input_revision=revision, armor=COUNTS[number], material_triangles=counts,
                 unity_checked=False)
    store(out / "readback.json", stats)
    print(number, revision, stats["vrm"][:12], stats["parts"], stats["triangles"],
          stats["height_mm"], stats["closed_radius_mm"], flush=True)


def make_seat(number, source, out, baseline):
    check_armor(unpack(source.read_bytes())[0], number)
    contact = engage.measure(number, source)
    for axis in contact["contacts"]:
        for pad in axis["surfaces"][1:]:
            require(0 < pad["inset_mm"] < 2, "pad reach")
    store(out / "fit.json", {number: contact})
    engage.make(number, src=source, fit=contact, out=out)
    name = f"72TS{number}-SeatRelease.glb"
    report = json.loads((out / f"{number}-seat.json").read_bytes())
    require(report["ball"] == digest(source.read_bytes()), "closed plate changed")
    require(len(report["pads"]) == 8 and report["samples_96fps"] == 865, "missing contact")
    if baseline:
        require(digest((out / name).read_bytes()) == digest((FIT / "72TS-Review-r10" / name).read_bytes()),
                "r10 release geometry regression")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("number", choices=COUNTS)
    cli.add_argument("--baseline", type=Path, help="dry run using r10, output under .cache")
    cli.add_argument("--part", choices=("all", "seat", "model"), default="all")
    cli.add_argument("--output", type=Path, help="optional isolated output folder")
    args = cli.parse_args()
    n = args.number
    dry = args.baseline is not None
    source = (OLD if dry else NEW) / n
    motion = source / ("rolling" if dry and n == "4052" else ".") / "CoreDeploy.glb"
    sphere = source / "ball.glb"
    output = ((args.baseline or args.output or HERE) / n).resolve()
    if dry:
        require(output.is_relative_to((FIT.parents[2] / ".cache").resolve()), "baseline under .cache only")
    require("assets" not in [p.lower() for p in output.parts], "native files only")
    if args.part != "seat":
        require(motion.is_file(), "missing CoreDeploy")
    if args.part != "model":
        require(sphere.is_file(), "missing closed model")
    if args.part == "all":
        check_pair(n, motion, sphere)
    if not dry:
        study = json.loads((source / "study.json").read_bytes())
        require(study["frames"] == 205 and study["fps"] == 24, "source clock")
        tested = {**study["boundary_pairs"], **study["travel_samples"]}
        require(len(tested) == 103 and not any(tested.values()), "unverified armour travel")
        if args.part != "seat":
            require(study["sha256"] == digest(motion.read_bytes()), "unexpected deployment")
        if args.part != "model":
            require(study["ball"] == digest(sphere.read_bytes()), "unexpected static source")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output, prefix="check-") as temp:
        tmp = Path(temp)
        if args.part != "model":
            make_seat(n, sphere, tmp, dry)
        if args.part != "seat":
            make_vrm(n, motion, tmp, "r10-test" if dry else "r11")
        for result in tmp.iterdir():
            dest = output / result.name
            require(not dest.exists() or dest.read_bytes() == result.read_bytes(), str(dest))
        for result in tmp.iterdir():
            store(output / result.name, result.read_bytes())


if __name__ == "__main__":
    main()
