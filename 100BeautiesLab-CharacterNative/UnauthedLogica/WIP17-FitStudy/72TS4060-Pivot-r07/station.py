"""Fit the deployed 4060 to the stationary H r05c lift without editing H or the transfer."""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from pivot import HERE, VRM, store
from clearance import evaluate, norm
from verify import File, check, geometry

H_FILE = HERE.parent/"Armed37-Check-r07/Core350-H-r02/72TS4060-H-r05c.glb"
SHA = "affdc0fc7ccc08d2170da55b0baa2fe4ed20eec36f8b528ead94d4b94df19e79"


def station(source, expected=SHA, landing_z=-395.):
    check(source.sha == expected, "H r05c")
    a, = source.g["animations"]
    tf = [p.copy() for p in source.nodes]
    root = tf[0]["children"]
    for c in a["channels"]:
        target = c["target"]
        i = target["node"]
        if i not in root:
            continue
        s = a["samplers"][c["sampler"]]
        t = source.array(s["input"]).ravel()
        x = source.array(s["output"])
        # Exact endpoints and every knot in the hold.
        first, last = 198/24, 402/24
        key = np.unique(np.r_[first, t[(t > first) & (t < last)], last])
        check(s["interpolation"] == "LINEAR" and target["path"] in ("translation", "rotation"), "carrier")
        if target["path"] == "rotation":
            # Quaternion interpolation is only admitted here on the constant hold.
            before = max(0, np.searchsorted(t, first, "right")-1)
            after = min(len(t)-1, np.searchsorted(t, last, "left"))
            check(np.max(abs(x[before:after+1]-x[before])) < 1.e-7, "turning door")
        y = np.column_stack([np.interp(key, t, v) for v in x.T])
        check(np.max(abs(y-y[0])) < 1.e-6, "moving H at station")
        tf[i][target["path"]] = y[0]
    bounds = {}
    for i in root:
        node = tf[i]
        name = node["name"]
        check(not {"matrix", "scale"}.intersection(node), "matrix")
        if name == "Transfer__Core":
            check("rotation" not in node, "existing orientation")
            base = 1000*np.array(node["translation"])
            continue
        check("children" not in node, "hardware hierarchy")
        ps = source.g["meshes"][node["mesh"]]["primitives"]
        pts = np.concatenate([source.array(p["attributes"]["POSITION"]) for p in ps])
        rot = Rotation.from_quat(node.get("rotation", [0., 0., 0., 1.]))
        w = 1000*(rot.apply(pts)+node.get("translation", [0., 0., 0.]))
        bounds[name] = np.stack([w.min(axis=0), w.max(axis=0)])
    platform = bounds.pop("Study__Lift")
    check(abs(base-[0., 1350., landing_z]).max() < .001, "position")
    check(abs(platform[1, 2]-base[2]) < .001, "lift level")
    return platform[:, :2]-base[:2], base[1]-max(b[1, 1] for b in bounds.values())


def profiles(doc):
    parts, _, _ = geometry(doc)
    ids = sorted(parts)
    names = [doc.nodes[i]["name"] for i in ids]
    times, p, r = evaluate(doc, ids)
    # Axial shells, including the shoe, are bounded by full spheres.
    # For the other parts, use convex support of the moving local boxes.
    shell = [names.index("Shell__"+str(s)) for s in [-1, 1]]
    keep = [i for i in range(len(ids)) if i not in shell]
    xyz = [np.concatenate([x for x, _ in parts[i]]).reshape(-1, 3)*1000 for i in ids]
    radius = max(float(norm(xyz[i]-[0, 0, 174.7]).max()) for i in shell)
    low = np.stack([xyz[i].min(axis=0) for i in keep])
    high = np.stack([xyz[i].max(axis=0) for i in keep])
    centre = p[:, keep] + np.einsum("tnij,nj->tni", r[:, keep], (low+high)/2)
    rot = r[:, keep].transpose(0, 1, 3, 2)
    # Retain the circumscribed radii for comparison with the exact box projections.
    radial = float((norm(centre[:, :, :2])+norm((high-low)*.5)).max())
    def span(profile):
        z = np.zeros((2, 3))
        z[:, :2] = profile
        q = centre @ z.T
        half = np.einsum("tnik,ni->tnk", abs(rot @ z.T), (high-low)*.5)
        return np.stack([(q-half).min(axis=(0, 1)), (q+half).max(axis=(0, 1))])
    return p[:, shell, :2], radius, span, radial


def inspect(folder):
    h = File(H_FILE)
    lift, hardware = station(h)
    doc = File(folder/VRM)
    centres, radius, span, radial = profiles(doc)
    data = []
    for yaw in np.arange(-30., .01, .25):
        rot = Rotation.from_euler("z", float(yaw), degrees=True).as_matrix()[:2, :2]
        q = centres @ rot.T
        shell = np.stack([q.min(axis=(0, 1))-radius, q.max(axis=(0, 1))+radius])
        # The worst travel of a radial shell bounds the attainable margins.
        shell_margin = (shell-lift)*np.array([[1.], [-1.]])
        data.append((float(shell_margin.min()), float(yaw), shell, rot))
    result = dict(h=h.sha, normal=doc.sha, lift_mm=lift.tolist(), hardware_y_mm=float(hardware),
                  shell_bound_radius_mm=radius, non_shell_radius_mm=radial)
    for label, record in (("original", data[-1]), ("candidate", max(data, key=lambda row: row[0]))):
        _, yaw, shell, rot = record
        body = span(rot)
        bounds = np.stack([np.minimum(shell[0], body[0]), np.maximum(shell[1], body[1])])
        margins = (bounds-lift)*np.array([[1.], [-1.]])
        result[label] = dict(yaw_deg=yaw, margins_mm=margins.tolist(),
                             minimum_mm=float(margins.min()), obstacle_y_mm=float(hardware+bounds[0, 1]))
        print(label, result[label])
    check(min(result["candidate"]["minimum_mm"], result["candidate"]["obstacle_y_mm"]) > .01,
          "outside platform")
    store(folder/"station.json", (json.dumps(result, indent=2)+"\n").encode())


if __name__ == "__main__":
    inspect(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE)
