"""Build 4030 and 4060 H test clips using the normal team's r08 inputs."""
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

INPUTS = {
    '4030': ('e26561995bcf07ed10d7fcecb1a606b73ec7c3627d9a94f927ca8ccd19943b27', -850., 0.),
    '4060': ('affdc0fc7ccc08d2170da55b0baa2fe4ed20eec36f8b528ead94d4b94df19e79', -395., -15.5),
}


def build(number):
    expected, level, yaw = INPUTS[number]
    source = W/'72TS-Normal-Detail-r08'
    if number=='4060':
        source = source/number
    core = source/('72TS4060-Pivot-r08.glb' if number=='4060' else '72TS4030-CoreDeploy205-r08.glb')
    doc = File(source/f'72TS{number}-Normal-r08-WIP.vrm')
    h = W/f'Armed37-Check-r07/Core350-H-r02/72TS{number}-H-r05c.glb'
    out = HERE/number
    out.mkdir(exist_ok=True)
    name = f'72TS{number}-H-Detail-r08.glb'
    info = dict(shell=digest(core.read_bytes()), vrm=doc.sha)
    checks = json.loads((source/'checks.json').read_bytes())
    verified = checks.get('readback',checks)
    check(all(verified[key] == value for key,value in info.items()), 'unverified normal input')
    lift, hardware = station(File(h), expected, level)
    centres, radius, span, radial = profiles(doc)
    a = np.radians(yaw)
    rot = np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    centres = centres@rot.T
    boxes = span(rot)
    lower = np.minimum(boxes[0], centres.min(axis=(0,1))-radius)
    upper = np.maximum(boxes[1], centres.max(axis=(0,1))+radius)
    margin = np.stack([lower-lift[0], lift[1]-upper])
    check(min(margin.min(), hardware+lower[1]) > .01, 'outside platform')
    result = dict(h=expected, landing_z_mm=level, normal=doc.sha, lift_mm=lift.tolist(),
                  hardware_y_mm=float(hardware), shell_bound_radius_mm=radius,
                  non_shell_radius_mm=radial, candidate=dict(yaw_deg=yaw, margins_mm=margin.tolist(),
                  minimum_mm=float(margin.min()), obstacle_y_mm=float(hardware+lower[1])))
    # Use the original composer without touching the source or existing r07 results.
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        store(work/'station.json', (json.dumps(result,indent=2)+'\n').encode())
        combine(work, number=number, carrier=h, expected=expected, core=core, info=info, output='assembled.glb')
        g,b = unpack((work/'assembled.glb').read_bytes())
        g['nodes'][0]['name'] = f'72TS{number}_H_Detail_r08'
        g['asset']['generator'] = f'72TS{number}-H / r08 deployment study'
        store(work/name, pack(g,b))
        audit(work, carrier=h, core=core, output=name)
        for item in ('station.json', name, 'carrier.json'):
            store(out/item, (work/item).read_bytes())


if __name__ == '__main__':
    build(sys.argv[1])
