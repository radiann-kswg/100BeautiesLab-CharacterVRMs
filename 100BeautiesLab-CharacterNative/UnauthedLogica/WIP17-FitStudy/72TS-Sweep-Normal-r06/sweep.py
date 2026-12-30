"""Read rigid-joint coordinates directly from the three serialized VRMs."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "72TS-NormalVRM-r06"
sys.path.insert(0, str(SOURCE))
from verify import File, check, geometry

TOL = .0005  # mm
CENTER = np.array([0., 0., 174.7])


def evaluate(v, indices):
    tracks = v.motion()
    times = np.unique(np.concatenate([t for t, x in tracks.values()]))
    check(len(times) == 359 and times[-1] == 8.5, "unexpected clip")
    poses = np.zeros((len(times), len(indices), 7), float)
    for j, i in enumerate(indices):
        node = v.nodes[i]
        for path, section, initial in (("translation", slice(3), [0, 0, 0]),
                                       ("rotation", slice(3, 7), [0, 0, 0, 1])):
            key = node["name"], path
            if key in tracks:
                t, x = tracks[key]
                poses[:, j, section] = x[np.maximum(0, np.searchsorted(t, times, side="right")-1)]
            else:
                poses[:, j, section] = node.get(path, initial)
    changed = np.r_[True, np.any(poses[1:] != poses[:-1], axis=(1, 2))]
    check(np.array_equal(poses[changed], poses[changed][::-1]), "round trip")
    check(changed.sum() == 327, "missing states")
    p = poses[:, :, :3] * 1000.
    r = Rotation.from_quat(poses[:, :, 3:].reshape(-1, 4)).as_matrix()
    return times, p, r.reshape(len(times), len(indices), 3, 3)


def norm(a):
    return np.linalg.norm(a, axis=-1)


def run(folder, k, angle, stroke, detail=False):
    if detail:
        path = HERE.parent / f"72TS{k}-Detail-r07"
        info = json.loads((path/"checks.json").read_bytes())
        expected = info.get("readback", info)["vrm"]
        v = File(path/f"72TS{k}-Normal-r07-WIP.vrm")
    else:
        v = File(SOURCE/f"72TS{k}-Normal-r06-WIP.vrm")
        expected = json.loads((SOURCE/"readback.json").read_bytes())[k]["vrm"]
    check(v.sha == expected, "VRM hash")
    parts, tri, err = geometry(v)
    indices = sorted(parts)
    names = [v.nodes[i]["name"] for i in indices]
    check(all(i in v.nodes[19]["children"] for i in indices), "unexpected parent")
    xyz = [np.concatenate([a for a, _ in parts[i]]).reshape(-1, 3) * 1000 for i in indices]
    times, p, r = evaluate(v, indices)
    count = len(indices)-40
    check(all(n.startswith("Head__") for n in names[:21]) and
          all(n.startswith(("Shell__", "ShellRail__")) for n in names[count:]), "assembly order")
    # The 21 fixed head parts form one rigid unit. Test all interfaces with other parts.
    base_inv = r[:, 0].transpose(0, 2, 1)
    hp = np.einsum("tij,tnj->tni", base_inv, p[:, :21] - p[:, :1])
    hr = np.einsum("tij,tnjk->tnik", base_inv, r[:, :21])
    rigid_error = float(np.max(norm(hp-hp[0])))
    check(rigid_error < TOL and np.max(np.abs(hr-hr[0])) < 1.e-6, "head attachment")
    # Separate the four raised crowns from their wider 3 mm bases. A single
    # box would occupy the space either side of each arch needed by the ankle.
    extra = 0
    if detail and k == "4030":
        boots = [i for i, name in enumerate(names[:count]) if name.endswith("__boot")]
        check(len(boots) == 4, "boot count")
        crowns = []
        for i in boots:
            faces = xyz[i].reshape(-1, 3, 3)
            top = faces[:, :, 2].max(axis=1) > 1.5+TOL
            check(top.any() and not top.all() and faces[top,:,2].min() > 1.5-TOL, "boot seam")
            xyz[i] = faces[~top].reshape(-1, 3)
            crowns.append(faces[top].reshape(-1, 3))
        names[count:count] = [names[i]+"/crown" for i in boots]
        xyz[count:count] = crowns
        order = list(range(count)) + boots + list(range(count, len(indices)))
        p, r = p[:, order], r[:, order]
        extra = len(boots)
        count += extra
    # Local bounds of reconstructed mesh vertices, including the original bevels.
    lo = np.stack([x.min(axis=0) for x in xyz])
    hi = np.stack([x.max(axis=0) for x in xyz])
    half = (hi-lo)/2
    mid = p + np.einsum("tnij,nj->tni", r, (lo+hi)/2)
    table = np.empty((len(times), count, 4, 4), "f")
    table[:, :, 0, :3] = mid[:, :count]
    table[:, :, 0, 3] = norm(half[:count])
    table[:, :, 1:, :3] = r[:, :count].transpose(0, 1, 3, 2)
    table[:, :, 1:, 3] = half[:count]
    # Shell travels outwards only while the mechanism is parked. Check this
    # prerequisite, then the cavity radius and the central hole triangle by triangle.
    basis = Rotation.from_euler("z", angle, degrees=True).as_matrix()
    sh = names.index("Shell__1")
    travel = (p[:, sh] @ basis)[:, 0]
    closed = travel < stroke-TOL
    check(travel.min() >= -TOL and abs(travel.max()-stroke) < TOL, "opening stroke")
    check(np.max(np.abs(table[closed]-table[0])) < TOL, "movement during shell opening")
    check(np.max(np.abs(r[:, count:] - np.eye(3))) < 1.e-7, "shell axis")
    cavity = port = lap = seat = 1.e6
    for sign in (-1, 1):
        i = names.index(f"Shell__{sign}")
        shell = xyz[i].reshape(-1, 3, 3) @ basis
        shell[:, :, 0] *= sign
        check(shell[:, :, 0].min() > -TOL and
              np.max(np.abs(p[:, i] @ basis - np.outer(travel, [sign, 0, 0]))) < TOL, "shell sides")
        # Separate the actual shoe primitive; the adjacent wall shares part of its footprint.
        lengths = [len(a) for a, uv in parts[indices[i-extra]]]
        check(lengths.count(16) == 1, "shoe count")
        lug = np.repeat(np.arange(len(lengths)) == lengths.index(16), lengths)
        shoe = shell[lug].reshape(-1,3)
        check(shoe[:,0].min()>41.4 and shoe[:,0].max()<44.51 and np.max(abs(shoe[:,1]))<3.
              and shoe[:,2].min()>4. and abs(shoe[:,2].max()-9.4)<TOL, "shoe envelope")
        wall = shell[~lug]
        def inner_limit(points):
            axis = np.mean(points, axis=1)
            return np.einsum("tvi,ti->tv", points, axis/norm(axis)[:, None]).min()
        cavity = min(cavity, inner_limit(wall-CENTER))
        port = min(port, inner_limit(wall[wall[:, :, 2].min(axis=1)<4+TOL, :, :2]))
        for j in range(19):
            i = names.index(f"ShellRail__{sign}__{j:02}")
            path = p[:, i] @ basis
            slide = np.outer(travel*sign*j/18, [1, 0, 0])
            check(np.max(np.abs(path-path[0]-slide)) < TOL, "guide travel")
            rail = xyz[i] @ basis + path[0]
            rail[:, 0] *= sign
            a, b = rail.min(axis=0), rail.max(axis=0)
            check(abs(a[0]-7.45)<TOL and abs(a[1]+3)<TOL and abs(b[1]-3)<TOL
                  and abs(a[2]-4-j*.3)<TOL and abs(b[2]-4.3-j*.3)<TOL, "guide envelope")
            if j:
                lap = min(lap, tip-a[0]-stroke/18)
            tip = b[0]
            if j < 18:
                seat = min(seat, shell[lug, :, 0].min()-tip)
            else:
                check(tip > 44.5, "guide length")
    parked = 0.
    opening = guide = 1.e6
    for i, name in enumerate(names[:count]):
        x = xyz[i] @ r[0, i].T + p[0, i]
        if name != "Landing__pad":
            parked = max(parked, norm(x-CENTER).max())
        if name in ("Landing__pad", "Landing__post"):
            check(np.max(abs(table[:, i]-table[0, i])) < TOL, "moving support")
            if name == "Landing__pad":
                check(norm(x[:, :2]).max() < port and x[:, 2].max() < 4+TOL, "landing pad")
            else:
                guide = min(guide, 7.45 - norm(x[:, :2]).max())
            continue
        centre = mid[:, i] @ basis
        extent = np.abs(r[:, i].transpose(0, 2, 1) @ basis).transpose(0, 2, 1) @ half[i]
        a, b = centre-extent, centre+extent
        far = np.maximum(-a[:, 0], b[:, 0])
        opening = min(opening, stroke-far.max())
        guide = min(guide, np.maximum.reduce((a[:, 2]-9.7, a[:, 1]-3., -3.-b[:, 1], 7.45-far)).min())
    check(min(opening, guide, lap, seat, cavity-parked) > TOL, "shell clearance")
    info = dict(vrm=v.sha, keys=len(times), states=327, interior=count, triangles=tri,
                head_local_mm=rigid_error, opening_mm=opening, rail_mm=guide, socket_mm=seat,
                overlap_mm=lap, closed_mm=cavity-parked, port_mm=port-9.)
    if detail:
        info.update(parts_inside=count-extra, split_crowns=extra)
    print(k, info, flush=True)
    np.savez(folder/(k+".npz"), table=table, names=names[:count], times=times,
             info=json.dumps(info))


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    detail = sys.argv[2:] == ["--detail"]
    check(detail or len(sys.argv) == 2, "use --detail for r07 feet and wheels")
    tests = [("4030", 22, 252), ("4052", -23, 272)]
    if not detail:
        tests.append(("4060", 90, 320))
    for params in tests:
        run(target, *params, detail=detail)
