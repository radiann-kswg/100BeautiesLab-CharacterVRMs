"""Check the serialized 4060 VRM and compute conservative shell and guide clearances in mm."""
import json
from pathlib import Path
import sys

import numpy as np
from collections import Counter

from pivot import HERE, NORMAL, VRM, STROKES, SPLIT, TURN, PIVOT, store, verify
from verify import File, check, geometry

SWEEP = HERE.parent / "72TS-Sweep-Normal-r06"
sys.path.insert(0, str(SWEEP))
from sweep import CENTER, TOL, evaluate, norm


def projected_radius(tri):
    mid = tri.mean(axis=1)
    return float(np.einsum("ijk,ik->ij", tri, mid/norm(mid)[:, None]).min())


def bottom_clearance(rmin, sign, origin, normal, corners):
    # The shell is contained in (u >= 0) and outside its inner sphere.
    # Clip every rectangular rail bottom by u=0. The largest radius over
    # that polygon is at a surviving vertex or at a cut edge.
    distance = corners - origin[:, None, None, :]
    u = np.einsum('tnij,tj->tni', distance, sign*normal)
    maximum = np.where(u >= -TOL, norm(distance), 0).max(axis=-1)
    after = np.roll(distance, -1, axis=2)
    un = np.roll(u, -1, axis=2)
    crosses = (u > 0) != (un > 0)
    z = np.divide(u, u-un, out=np.zeros_like(u), where=crosses)
    cut = distance + z[..., None]*(after-distance)
    maximum = np.maximum(maximum, np.where(crosses, norm(cut), 0).max(axis=-1))
    return rmin-maximum

def verify_body(doc, parts, ids, names):
    # Reuse the GPU collision results only for the identical interior pairs.
    source = File(NORMAL/"72TS4060-Normal-r06-WIP.vrm")
    proof = json.loads((SWEEP/"sweep.json").read_bytes())["4060"]
    check(proof["vrm"] == source.sha and proof["overlap_pairs"] == 0, "source certificate")
    base, _, _ = geometry(source)
    n = proof["interior"]
    check(n == 1122 and len(names) == n+40, "inventory")
    for i in ids[:n]:
        check(doc.nodes[i] == source.nodes[i], "changed static interior")
        check(len(parts[i]) == len(base[i]), "primitive count")
        for (x, uv), (y, st) in zip(parts[i], base[i]):
            check(np.array_equal(x, y) and np.array_equal(uv, st), "local mesh or UV")
    tracks = doc.motion()
    old = source.motion()
    internal = set(names[:n])
    check(set(tracks)-set(old) == {("Shell__-1", "rotation")} and not set(old)-set(tracks),
          "unexpected channel")
    for k, (t, y) in old.items():
        check(np.array_equal(t, tracks[k][0]), "key timing")
        if k[0] in internal:
            check(np.array_equal(y, tracks[k][1]), "interior path")
    return n, source.sha


def check_pad(lug, sign):
    # The inside edge of the stamped seat is slightly concave. Find the
    # six outside edges from the original triangulation, including the notch.
    face = lug[lug[:, :, 2].min(axis=1) > 9.4-TOL, :, :2] - [0, sign*PIVOT]
    pts, idx = np.unique(face.reshape(-1, 2), axis=0, return_inverse=True)
    cells = idx.reshape(-1, 3)
    edges = Counter(tuple(sorted((i, j))) for cell in cells for i, j in zip(cell, np.roll(cell, -1)))
    boundary = [edge for edge, count in edges.items() if count == 1]
    check(len(pts) == 6 and len(boundary) == 6 and len(face) == 4, "lug cap")
    # A ray along +X crosses a single outside edge, so the pivot is inside.
    a, b = pts[boundary].transpose(1, 0, 2)
    line = b-a
    ray = (a[:, 1] > 0) != (b[:, 1] > 0)
    cuts = a[ray, 0]-a[ray, 1]*line[ray, 0]/line[ray, 1]
    check(np.sum(cuts > 0) % 2 == 1, "pivot outside contact")
    w = np.clip(-(a*line).sum(axis=1)/(line*line).sum(axis=1), 0, 1)
    return float(norm(a+w[:, None]*line).min())


def inspect(folder):
    verify.GLB = folder
    path = folder/VRM
    meta = verify.inspect(path, "4060")
    check(meta["vrm"] == json.loads((folder/"readback.json").read_bytes())["4060"]["vrm"], "input hash")
    v = File(path)
    parts, _, _ = geometry(v)
    ids = sorted(parts)
    names = [v.nodes[i]["name"] for i in ids]
    n, previous = verify_body(v, parts, ids, names)
    times, p, r = evaluate(v, ids)
    check(np.allclose(r[:, n:, 2], [0, 0, 1], atol=1.e-7), "horizontal rotations")
    xyz = [np.concatenate([x for x, _ in parts[i]]).reshape(-1, 3)*1000 for i in ids]
    lo = np.stack([x.min(axis=0) for x in xyz])
    hi = np.stack([x.max(axis=0) for x in xyz])
    half = (hi-lo)/2
    centre = p + np.einsum("tnij,nj->tni", r, (lo+hi)/2)
    width = np.abs(r) @ half[..., None]
    vl, vh = centre-width[..., 0], centre+width[..., 0]
    mid = len(times)//2
    axis = p[mid, names.index("Shell__1")]/STROKES[1]
    angle = np.degrees(np.arctan2(axis[1], axis[0]))
    check(abs(angle-SPLIT) < .0001 and abs(norm(axis)-1.) < 1.e-6, "rail axis")
    axis = axis/norm(axis)
    basis = np.stack([axis, [-axis[1], axis[0], 0], [0, 0, 1]])
    # Prove clearance to the complete travel strip, including yawing shoes.
    def span(direction):
        q = centre @ direction
        a = (np.abs(r.transpose(0, 1, 3, 2) @ direction)*half).sum(axis=-1)
        return q-a, q+a
    u0, u1 = span(axis)
    v0, v1 = span(basis[1])
    keep = [i for i in range(n) if names[i] not in ("Landing__post", "Landing__pad")]
    gaps = np.maximum.reduce([vl[:, :, 2]-9.7, v0-3., -3.-v1, 7.45-np.maximum(-u0, u1)])
    track_gap = float(gaps[:, keep].min())
    for key in ("Landing__post", "Landing__pad"):
        i = names.index(key)
        check(norm(p[:, i]-p[0, i]).max() < TOL and abs(r[:, i]-r[0, i]).max() < 1.e-7, key)
        points = xyz[i] @ r[0, i].T + p[0, i]
        if key.endswith("post"):
            post_gap = float(7.45-norm(points[:, :2]).max())
        else:
            check(points[:, 2].max() < 4+TOL, "pad height")
            pad = norm(points[:, :2]).max()
    parked = max(norm(xyz[i] @ r[0, i].T+p[0, i]-CENTER).max()
                 for i in range(n) if names[i] != "Landing__pad")
    guide_bottom = []
    reports = {}
    for sign in [-1, 1]:
        idx = names.index("Shell__"+str(sign))
        faces = [x*1000 for x, _ in parts[ids[idx]]]
        lug, = [x for x in faces if len(x) == 16]
        wall = np.concatenate([x for x in faces if len(x) != 16])
        check((sign*wall[:, :, 1]).min() >= -TOL and norm(wall-CENTER).max() < 175, "hemisphere")
        inside = projected_radius(wall-CENTER)
        port = projected_radius(wall[wall[:, :, 2].min(axis=1) <= 4+TOL, :, :2])
        normal = r[:, idx, :, 1]
        shoe = p[:, idx] + sign*PIVOT*normal
        dist = sign*(shoe @ axis)-PIVOT
        check(abs(shoe @ basis[1]).max() < TOL and abs(shoe[:, 2]).max() < TOL, "pivot axis")
        check(dist.min() >= -TOL and abs(dist.max()-STROKES[sign]) < TOL and
              np.diff(dist[:mid+1]).min() >= -TOL, "stroke")
        linear = norm(normal-axis) < 1.e-6
        check(np.all(abs(dist[~linear]-STROKES[sign]) < TOL), "turn before full extension")
        if sign > 0:
            check(linear.all(), "rear shell yaw")
        else:
            yaw = np.degrees(np.arctan2(normal[:, 1], normal[:, 0]))-angle
            check(abs(yaw.min()+TURN) < .0001 and yaw.max() < .0001 and
                  np.diff(yaw[:mid+1]).max() < .0001, "turn")
        fixed = (norm(p[:, idx]-p[mid, idx]) < TOL) & (norm(normal-normal[mid]) < 1.e-6)
        check(norm(p[~fixed, :n]-p[0, :n]).max() < TOL and
              abs(r[~fixed, :n]-r[0, :n]).max() < 1.e-6, "shell moved with moving interior")
        # During axial travel a hemisphere cannot approach the centre. During
        # yaw the whole bounding sphere is outside the parked interior.
        check(np.max(norm(p[linear, idx]-sign*dist[linear, None]*axis)) < TOL, "slide direction")
        if not linear.all():
            yaw_margin = float(norm(p[~linear, idx]).min()-175-parked)
            check(yaw_margin > TOL, "pivot envelope")
        # With the shell parked, separate via its rim plane OR a sphere
        # enclosing the entire wall. Both are sufficient tests on their own.
        d = p[mid, idx]
        height = d+CENTER
        out = sign*normal[mid]
        plane = d@out-span(out)[1][:, :n]
        sphere = norm(np.maximum(0., np.maximum(vl[:, :n]-height, height-vh[:, :n])))-175.
        clearance = np.maximum(plane, sphere)
        key, part = np.unravel_index(clearance.argmin(), clearance.shape)
        shoe_xy = lug[:, :, :2]-[0., sign*PIVOT]
        check(norm(shoe_xy).max() < 3 and lug[:, :, 2].min() > 4. and
              abs(lug[:, :, 2].max()-9.4) < TOL, "seat profile")
        radius = check_pad(lug, sign)
        # Rail sections are planar strips. Their bottom planes bound the
        # greatest radius below the shell centre. No profile is extrapolated.
        overlap = seat = 1.e6
        for stage in range(19):
            i = names.index(f"ShellRail__{sign}__{stage:02}")
            check(abs(r[:, i, :, 1]-axis).max() < 1.e-6, "rotating rail")
            check(np.max(abs(v0[:, i]+3.)) < TOL and np.max(abs(v1[:, i]-3.)) < TOL,
                  "guide width")
            low, high = (u0[:, i], u1[:, i]) if sign == 1 else (-u1[:, i], -u0[:, i])
            z = vl[:, i, 2]
            check(abs(low[0]-7.45) < TOL and np.max(abs(z-(4.+.3*stage))) < TOL and
                  np.max(abs(vh[:, i, 2]-(4.3+.3*stage))) < TOL, "step geometry")
            if stage:
                overlap = min(overlap, float((tip-low).min()))
            else:
                check(np.max(abs(low-7.45)) < TOL, "fixed base")
            tip = high
            if stage < 18:
                # The seat radius provides a bound over the whole turn.
                seat = min(seat, float((dist+PIVOT-tip).min()-norm(shoe_xy).max()))
            else:
                check(abs(low-7.45-dist).max() < TOL, "shoe alignment")
                radius = min(radius, float((tip-dist-PIVOT).min()))
            corners = np.zeros((len(times), 4, 3))
            corners[:, :, 0] = sign*np.column_stack([low, high, high, low])
            corners[:, :, 1] = [-3., -3., 3., 3.]
            corners[:, :, 2] = z[:, None]
            guide_bottom.append(corners @ basis)
        report = dict(cavity_mm=inside-parked, port_mm=port-pad, guide_lap_mm=overlap,
                      shoe_gap_mm=seat, pivot_contact_radius_mm=radius, body_mm=float(clearance.min()),
                      limit=names[part], key=int(key), stroke_mm=float(dist.max()))
        if sign < 0:
            report["parked_yaw_mm"] = yaw_margin
            x = (xyz[idx] @ r[mid, idx].T+d)[:, 0]
            plate = names.index("Head__Plaque")
            face = [i for i, k in enumerate(names) if k.startswith("Head__")]
            report.update(plate_projection_mm=float(vl[mid, plate, 0]-x.max()),
                          head_projection_mm=float(vl[mid, face, 0].min()-x.max()))
        reports[sign] = report
    corners = np.stack(guide_bottom, axis=1)
    for sign in [-1, 1]:
        i = names.index("Shell__"+str(sign))
        wall = np.concatenate([x*1000 for x, _ in parts[ids[i]] if len(x) != 16])
        bottom = bottom_clearance(projected_radius(wall-CENTER), sign, p[:, i]+CENTER,
                                  r[:, i, :, 1], corners)
        reports[sign]["rail_wall_mm"] = float(bottom.min())
    # The two halves separate along one axis. For the yaw portion their full
    # spheres stay apart, including both feet.
    a, b = (names.index(f"Shell__{s}") for s in [-1, 1])
    turned = norm(r[:, a, :, 1]-axis) > 1.e-6
    check(norm(p[turned, a]-p[turned, b]).min() > 350, "spheres")
    check(reports[-1]["plate_projection_mm"] > 0, "obscured plaque")
    print(reports, post_gap, track_gap, flush=True)
    margins = [value for report in reports.values() for k, value in report.items()
               if k.endswith("_mm") and k != "head_projection_mm"]
    check(min(*margins, post_gap, track_gap) > TOL, "clearance")
    results = dict(source=previous, vrm=v.sha, keys=len(times), unchanged_interior=n,
                   tolerance_mm=TOL, guide_to_post_mm=post_gap, guide_to_body_mm=track_gap,
                   front=reports[-1], rear=reports[1])
    store(folder/"clearance.json", (json.dumps(results, indent=2)+"\n").encode())


if __name__ == "__main__":
    inspect(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE)
