"""Check the r11-to-r12 attachment handoff and export the paired normal VRM."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import numpy as np

here = Path(__file__).resolve().parent
fit = here.parent
sys.path.insert(0, str(fit / "72TS-NormalVRM-r11"))
from export import check_pair, make_vrm, store, verify, require, digest, COUNTS


def export_supported(k):
    src = fit / "72TS-ArmorCore-r12" / k
    report = json.loads((src / "study.json").read_bytes())
    motion = src / "CoreDeploy.glb"
    ball = src / "ball.glb"
    old = verify.File(fit / "72TS-ArmorCore-r11" / k / "CoreDeploy.glb")
    new = verify.File(motion)
    require(old.sha == report["base"] and new.sha == report["sha256"], "assembly revision")
    require(digest(ball.read_bytes()) == report["ball"], "closed revision")
    require(report["fps"] == 24 and report["frames"] == 205, "clock")
    counts, gpu = report["counts"], report["audit"]
    require(gpu["frame_count"] == 103 and not gpu["crossings"], "outbound collision report")
    require(gpu["arm_triangle_tests"] == 103*counts["arm_triangles"], "coverage")
    require(report["min_overlap_mm"] > 0 and report["arms_closed_mm"] <= 175, "supports")
    require(counts["triangles"] <= 300000, "normal VRM budget")
    require(len(new.nodes)-len(old.nodes) == counts["arm_nodes"], "arm bone inventory")
    require([p["name"] for p in old.nodes[1:]] ==
            [p["name"] for p in new.nodes[1:len(old.nodes)]], "prior bone order")
    arms = report["arms"]
    plates = {n["name"] for n in old.nodes if n["name"].startswith("Armor__")}
    require({a["plate"] for a in arms} == plates and len(arms)==COUNTS[k], "plate coverage")
    require([i for a in arms for i in range(a["first"],a["last"]+1)]
            == list(range(len(old.nodes), len(new.nodes))), "support assignment")
    prev, current = old.motion(), new.motion()
    for key, (times, values) in prev.items():
        t, v = current[key]
        require(np.array_equal(t, times) and np.array_equal(v, values), "prior key " + str(key))
    extra = {n["name"] for n in new.nodes[len(old.nodes):]}
    require(all(n.startswith("Arm__") for n in extra), "non-arm addition")
    require(current.keys() - prev.keys() == {(n,c) for n in extra for c in ("translation","rotation")},
            "expected rigid motion pairs")
    for name in extra:
        t, _ = current[name, "translation"]
        q, _ = current[name, "rotation"]
        require(np.array_equal(t, q), "different arm clocks")
    check_pair(k, motion, ball)
    dest = here / k
    dest.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=dest) as work:
        tmp = Path(work)
        make_vrm(k, motion, tmp, "r12")
        readback = json.loads((tmp / "readback.json").read_bytes())
        require(readback["triangles"] == counts["triangles"] and
                readback["tracks"] == len(current), "export inventory")
        check = dict(base=old.sha, motion=new.sha, ball=report["ball"], vrm=readback["vrm"],
                     report=digest((src/"study.json").read_bytes()),
                     mounts=digest((src/"mounts.json").read_bytes()),
                     panels=len(plates), rigidSupports=len(extra), previousTracks=len(prev),
                     appendedTracks=len(current)-len(prev), triangles=readback["triangles"],
                     armRadiusMM=report["arms_closed_mm"], overlapMM=report["min_overlap_mm"],
                     gpuTests=gpu["arm_triangle_tests"], gpuToleranceMM=gpu["mm_tolerance"])
        store(tmp/"support.json", check)
        for f in tmp.iterdir():
            target = dest / f.name
            require(not target.exists() or target.read_bytes()==f.read_bytes(), "output conflict")
        for f in tmp.iterdir():
            store(dest/f.name, f.read_bytes())


if __name__ == "__main__":
    if len(sys.argv)!=2 or sys.argv[1] not in COUNTS:
        raise SystemExit("Supply 4030 or 4052")
    export_supported(sys.argv[1])
