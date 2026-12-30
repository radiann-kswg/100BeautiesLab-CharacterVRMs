"""Place 4030 and 4052 r07 on their own r05c carriers. Original forward direction."""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"72TS4060-Pivot-r07"))
from pivot import store
from station import station, profiles
from carrier import combine, audit
from verify import File, check

H = {
    "4030": "e26561995bcf07ed10d7fcecb1a606b73ec7c3627d9a94f927ca8ccd19943b27",
    "4052": "f791aca8220f9f7ef2958fbb1867182c1a0f06ebd6bdc9e238943015e9c9b351",
}


def build(number, output):
    src = HERE.parent / f"72TS{number}-Detail-r07"
    info = json.loads((src/"checks.json").read_bytes())
    info = info.get("readback", info)
    normal = File(src/f"72TS{number}-Normal-r07-WIP.vrm")
    check(normal.sha == info["vrm"], "wrong input")
    carrier = HERE.parent / f"Armed37-Check-r07/Core350-H-r02/72TS{number}-H-r05c.glb"
    landing_z = {"4030": -850., "4052": -760.4962}[number]
    lift, hardware = station(File(carrier), H[number], landing_z)
    centers, radius, span, radial = profiles(normal)
    boxes = span(np.eye(2))
    lower = np.minimum(boxes[0], centers.min(axis=(0, 1))-radius)
    upper = np.maximum(boxes[1], centers.max(axis=(0, 1))+radius)
    margin = np.stack([lower-lift[0], lift[1]-upper])
    result = dict(h=H[number], landing_z_mm=landing_z, normal=normal.sha, lift_mm=lift.tolist(),
                  hardware_y_mm=float(hardware), shell_bound_radius_mm=radius,
                  non_shell_radius_mm=radial, candidate=dict(yaw_deg=0., margins_mm=margin.tolist(),
                  minimum_mm=float(margin.min()), obstacle_y_mm=float(hardware+lower[1])))
    print(number, result["candidate"], flush=True)
    check(min(margin.min(), hardware+lower[1]) > .01, "outside platform")
    output.mkdir(exist_ok=True, parents=True)
    store(output/"station.json", (json.dumps(result, indent=2)+"\n").encode())
    core = src / f"72TS{number}-CoreDeploy205-r07.glb"
    name = f"72TS{number}-H-Detail-r07.glb"
    combine(output, number=number, carrier=carrier, expected=H[number], core=core, info=info, output=name)
    audit(output, carrier=carrier, core=core, output=name)


if __name__ == "__main__":
    dst = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    for k in H:
        build(k, dst/k)
