"""Build only the approved H4052 test clip using the normal team's r08 inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
sys.path.insert(0, str(W/'72TS4060-Pivot-r07'))
from carrier import audit, combine, digest, pack, store, unpack
from station import station, profiles
from verify import File, check

NORMAL = W/'72TS-Normal-Detail-r08'/'4052'
CORE = NORMAL/'72TS4052-CoreDeploy205-r08.glb'
VRM = NORMAL/'72TS4052-Normal-r08-WIP.vrm'
H = W/'Armed37-Check-r07/Core350-H-r02/72TS4052-H-r05c.glb'
HASH = 'f791aca8220f9f7ef2958fbb1867182c1a0f06ebd6bdc9e238943015e9c9b351'
OUT = '72TS4052-H-Detail-r08.glb'


def build():
    doc = File(VRM)
    info = dict(shell=digest(CORE.read_bytes()), vrm=doc.sha)
    checks = json.loads((NORMAL/'checks.json').read_bytes())['readback']
    check(all(checks[key] == value for key,value in info.items()), 'unverified normal input')
    level = -760.4962
    lift, hardware = station(File(H), HASH, level)
    centres, radius, span, radial = profiles(doc)
    boxes = span(np.eye(2))
    lower = np.minimum(boxes[0], centres.min(axis=(0,1))-radius)
    upper = np.maximum(boxes[1], centres.max(axis=(0,1))+radius)
    margin = np.stack([lower-lift[0], lift[1]-upper])
    check(min(margin.min(), hardware+lower[1]) > .01, 'outside platform')
    result = dict(h=HASH, landing_z_mm=level, normal=doc.sha, lift_mm=lift.tolist(),
                  hardware_y_mm=float(hardware), shell_bound_radius_mm=radius,
                  non_shell_radius_mm=radial, candidate=dict(yaw_deg=0., margins_mm=margin.tolist(),
                  minimum_mm=float(margin.min()), obstacle_y_mm=float(hardware+lower[1])))
    # Use the original composer without touching the source or existing r07 results.
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        store(work/'station.json', (json.dumps(result,indent=2)+'\n').encode())
        combine(work, number='4052', carrier=H, expected=HASH, core=CORE, info=info, output='assembled.glb')
        g,b = unpack((work/'assembled.glb').read_bytes())
        g['nodes'][0]['name'] = '72TS4052_H_Detail_r08'
        g['asset']['generator'] = '72TS4052-H / r08 deployment study'
        store(work/OUT, pack(g,b))
        audit(work, carrier=H, core=CORE, output=OUT)
        for item in ('station.json', OUT, 'carrier.json'):
            store(HERE/item, (work/item).read_bytes())


if __name__ == '__main__':
    build()
