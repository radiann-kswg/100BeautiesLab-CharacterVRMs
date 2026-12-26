"""Bake the two weapon transitions, leaving the case, emitters and source unchanged."""

from kinematics import Rotation, Scene, adjust, digest, here, ib, json, m, np, path, route, src, unit, up

out = here / "755IU-LD1"
out.mkdir(exist_ok=True)
settings = json.loads((here / "settings.json").read_bytes())
N = 16
FINE = 128


def rebuild():
    # Extend the straight spans only at design time. End rings keep their dimensions.
    base = Scene("ToTwin", 1)
    for key, spec in settings.items():
        if not spec["ends"] or len(spec["ends"]) < 4:
            continue
        for j, ln in enumerate(spec["ends"][2:]):
            k = key + "_" + str(j)
            length = base.data[key][7 + j]
            M = ib[k]
            Mi = np.linalg.inv(M)
            for nd in m.nodes:
                if not nd.get("name", "").startswith(f"Service {k} "):
                    continue
                for pr in m.doc["meshes"][nd["mesh"]]["primitives"]:
                    at = pr["attributes"]
                    v = m.get(at["POSITION"]).astype(float) * 1000
                    local = v @ M[:3, :3].T + M[:3, 3]
                    if k == "FoldL0_0" and nd["name"].endswith(" 150"):
                        local[:, 2] = 1.6 + (local[:, 2] - 1.6) * (ln - 3.6) / (length - 3.6)
                    else:
                        local[local[:, 2] > (length - 12 if k == "FoldL2_0" else length / 2), 2] += (
                            ln - length
                        )
                    v = local @ Mi[:3, :3].T + Mi[:3, 3]
                    v = v[m.get(pr["indices"]).ravel()].reshape(-1, 3, 3)
                    normal = unit(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]))
                    jj = m.get(at["JOINTS_0"])[0]
                    cnt = v.size // 3
                    at.update(
                        POSITION=m.put(v.reshape(-1, 3) * 0.001, bounds=True),
                        NORMAL=m.put(normal.repeat(3, axis=0)),
                        JOINTS_0=m.put(np.tile(jj, (cnt, 1)), 5123),
                        WEIGHTS_0=m.put(np.tile([1, 0, 0, 0], (cnt, 1))),
                    )
                    pr["indices"] = m.put(np.arange(cnt), 5125)


def turn(p, q, profile, count=12):
    z = unit(q - p)
    x = unit(np.cross(z, np.eye(3)[np.argmin(abs(z))]))
    y = np.cross(z, x)
    a = np.arange(count) * np.pi * 2 / count
    ring = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
    vs = np.concatenate([p + t * z + r * ring for t, r in profile])
    faces = []
    for j in range(len(profile)):
        for i in range(count):
            a = j * count + i
            b = j * count + (i + 1) % count
            c = (b + count) % len(vs)
            d = (a + count) % len(vs)
            faces.extend([[a, b, c], [a, c, d]])
    v = vs[faces]
    return v[np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) > 1.0e-7]


def fitting(key, material, p, q, profile, count=12):
    v = turn(p, q, profile, count)
    norm = unit(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]))
    m.add(key, "IS " + material, v.reshape(-1, 3) / 1000, norm.repeat(3, 0), np.arange(v.size // 3))


def change(key, index, v):
    # The service meshes have independent, flat-shaded triangles and one joint.
    nd = [n for n in m.nodes if n.get("name", "").startswith("Service " + key + " ")][index]
    pr = m.doc["meshes"][nd["mesh"]]["primitives"][0]
    at = pr["attributes"]
    mat = np.linalg.inv(ib[key])
    v = v @ mat[:3, :3].T + mat[:3, 3]
    normal = unit(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]))
    jj = m.get(at["JOINTS_0"])[0]
    cnt = v.size // 3
    at.update(
        POSITION=m.put(v.reshape(-1, 3) * 0.001, bounds=True),
        NORMAL=m.put(normal.repeat(3, axis=0)),
        JOINTS_0=m.put(np.tile(jj, (cnt, 1)), 5123),
        WEIGHTS_0=m.put(np.tile([1, 0, 0, 0], (cnt, 1))),
    )
    pr["indices"] = m.put(np.arange(cnt), 5125)


def ball(key, h, L):
    # Brass spherical journal and tapered neck, on the moving side.
    k = key + "_" + str(h)
    o = np.array([0.0, 0.0, L if h else 0.0])
    z = np.array([0.0, 0.0, 1.0 - 2 * h])
    a = np.linspace(-np.pi / 2, np.pi / 2, 9)
    change(k, 1 + h, turn(o, o + z, list(zip(3.3 * np.sin(a), 3.3 * np.cos(a)))))
    if h:
        change(
            k,
            3,
            turn(o, o + z, [(3.24, 0.92), (3.72, 0.92), (3.95, 0.77), (3.95, 0.51), (3.24, 0.51)], 10),
        )
    slim = not h and key.endswith("0")
    offset = -0.83 if slim else (h - 0.5) * 3.4
    w, r = (0.59, 1.1) if slim else (1.0, 1.8)
    sections = [(2.6, 0, 0, 0.5, 0.55), (5.1, 0, 0, 0.5, 0.55), (12.0, offset, 0, w, r)]
    if k == "FoldL0_0":
        sections[2:] = [(12.0, offset + 0.28, 1.49, w, r)] + [
            (1.6 + u * (L - 3.6), offset + 1.7365, 9.8481, w, r) for u in (0.21, 0.79)
        ]
    sections.append((L - (2 if slim else 3.6), offset, 0, w, r))
    v = np.vstack(
        [
            np.array([[x - w, y - r, t], [x + w, y - r, t], [x + w, y + r, t], [x - w, y + r, t]])
            for t, x, y, w, r in sections
        ]
    )
    j = len(v) - 4
    quads = [(3, 2, 1, 0), (j, j + 1, j + 2, j + 3)]
    for a in range(j):
        b = (a // 4) * 4 + (a + 1) % 4
        quads.append((a, b, b + 4, a + 4))
    f = [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]
    v = v[f]
    if h:
        v[:, :, 2] = L - v[:, :, 2]
        v = v[:, ::-1]
    change(k, 0, v)


def mounts(lengths):
    rows = {}
    for k, s in settings.items():
        if not s["ends"] or k == "FoldL2":
            continue
        for h, (e, a) in enumerate(zip(("start", "end"), s["ends"])):
            b = "LatchL" if k == "FoldL0" and h else path[k][e]["bone"]
            p, q = np.asarray(a[3:]), np.asarray(a[:3])
            d = np.linalg.norm(q - p)
            ball(k, h, lengths[k][h])
            # The sector facing the swept bar is open. Keep the brass sphere concentric.
            key = k + "_" + str(h)
            opening = {"FoldR3_0": 31, "FoldR3_1": 17, "FoldR0_1": 31}.get(key, 53)
            t = np.radians(opening)
            u = d - 3.62 * np.cos(t)
            r = 3.62 * np.sin(t)
            base = min(3.65, r + 0.9)
            fitting(
                b,
                "Graphite",
                p,
                q,
                [
                    (-1.8, base - 0.6),
                    (-0.8, base),
                    (0.66, base),
                    (1.2, base - 0.45),
                    (d - 4.55, r * 0.7 + 0.26),
                    (d - 4.1, r * 0.7 + 0.26),
                    (d - 4.1, 0.35),
                    (-1.8, 0.35),
                ],
            )
            fitting(
                b,
                "Black ceramic",
                p,
                q,
                [
                    (d - 4.1, r * 0.7 + 0.26),
                    (u - 0.35, r + 0.38),
                    (u, r + 0.19),
                    (u, r),
                    (d - 3.62 * np.cos(t / 2), 3.62 * np.sin(t / 2)),
                    (d - 3.62, 0.35),
                    (d - 4.1, 0.35),
                ],
            )
            rows[k + " " + e] = {
                "anchor": b,
                "reachMm": round(d, 4),
                "point": a[:3],
                "foot": a[3:],
                "seatAngleDeg": opening,
            }
    return rows


def animate():
    report = {}
    for p in src.parent.glob("*-Armored-*.json"):
        (out / p.name).write_bytes(p.read_bytes())
    for j, (clip, suffix) in enumerate([("ToGatling", "gatling"), ("ToTwin", "twin")]):
        dst = out / ("755IU-LD1-Armored-" + suffix + ".json")
        js = json.loads(dst.read_bytes())
        rate = FINE if not j else N
        s = Scene(clip, rate)
        adjust(s)
        for k, c in settings.items():
            if "angle" not in c:
                continue
            p, q, l1, l2 = c["ends"] or [path[k][u]["point"] for u in ("start", "end")] + list(
                s.data[k][-2:]
            )
            route(s, k, p[:3], q[:3], l1, l2)
            z = c["angle"][j]
            s.pose(k, np.interp(s.ts, np.linspace(1, 145, len(z)), z))
        anim = next(a for a in m.doc["animations"] if a["name"] == clip)
        sam = {
            (ch["target"]["node"], ch["target"]["path"]): anim["samplers"][ch["sampler"]]
            for ch in anim["channels"]
        }
        times = {step: m.put((s.ts[::step] - 1) / 24, bounds=True) for step in {1, rate // N}}
        report[clip] = {}
        for key in list(b for b in s.S if b.startswith("Fold")) + (["GunSpinR"] if not j else []):
            node = m.lut[key]
            world = s.S[key] @ np.linalg.inv(ib[key])
            T = np.linalg.inv(s.W[up[node]]) @ world
            q = Rotation.from_matrix(T[:, :3, :3]).as_quat()
            q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]
            for prop, v, sign in [
                ("translation", T[:, :3, 3] / 1000, [-1, 1, 1]),
                ("rotation", q, [1, -1, -1, 1]),
            ]:
                if key == "GunSpinR" and prop == "rotation":
                    continue
                stride = 1 if key.startswith("FoldR3_") or key == "GunSpinR" else rate // N
                a = sam[node, prop]
                a.update(input=times[stride], output=m.put(v[::stride]))
                (t,) = [
                    t for t in js["tracks"] if (t["bone"], t["rotation"]) == (key, prop == "rotation")
                ]
                t["data"] = (v[::rate].astype("f") * sign).round(9).ravel().tolist()
                if not j and key != "GunSpinR":
                    m.nodes[node][prop] = v[0].tolist()
        dst.write_text(json.dumps(js, separators=(",", ":")), encoding="utf8")
        report[clip] = {k: [round(float(t), 5) for t in v[-2:]] for k, v in s.data.items()}
    return report


if __name__ == "__main__":
    rebuild()
    lengths = animate()
    rows = mounts(lengths["ToTwin"])
    target = out / src.name
    m.write(target)
    total = sum(
        m.doc["accessors"][p["indices"]]["count"] // 3
        for obj in m.doc["meshes"]
        for p in obj["primitives"]
    )
    print(total, digest(target), flush=True)
    assert total <= 250000
    report = dict(
        source=digest(src),
        candidate=digest(target),
        triangles=total,
        subdivision=N,
        rotorSubdivision=FINE,
        links=lengths,
        mounts=rows,
    )
    (here / "candidate.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
