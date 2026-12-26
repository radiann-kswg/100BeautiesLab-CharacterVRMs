"""Read-back validation. Distances are measured at joint centres, in millimetres."""

from kinematics import File, Rotation, Slerp, digest, here, ib, json, m, np, path, root, src, sys, up

folder = here / "755IU-LD1"
candidate = folder / src.name
q = File(candidate)
info = json.loads((here / "candidate.json").read_bytes())
settings = json.loads((here / "settings.json").read_bytes())
assert info["candidate"] == digest(candidate) and info["source"] == digest(src)
assert m.doc["materials"] == q.doc["materials"] and m.skin == q.skin
assert m.doc["animations"][:2] == q.doc["animations"][:2]
assert q.bin[: len(m.bin)] == m.bin
assert not any(
    "weights" in obj or any("targets" in p for p in obj["primitives"]) for obj in q.doc["meshes"]
)
assert (
    info["triangles"]
    == sum(
        q.doc["accessors"][p["indices"]]["count"] // 3
        for obj in q.doc["meshes"]
        for p in obj["primitives"]
    )
    <= 250000
)
for i, (a, b) in enumerate(zip(m.nodes, q.nodes)):
    if a == b:
        continue
    assert a["name"].startswith("Fold") and set(a) == set(b)
for a, b in zip(m.doc["meshes"], q.doc["meshes"]):
    if a != b:
        assert a["name"].startswith("Service Fold")
for end in ["lights", "tray", "cycle"]:
    a = src.parent / ("755IU-LD1-Armored-" + end + ".json")
    assert digest(a) == digest(folder / a.name)
summary = dict(
    candidate=info["candidate"],
    joints=len(q.joints),
    materials=len(q.doc["materials"]),
    triangles=info["triangles"],
    clips={},
)


def check(name, tag):
    a = next(a for a in q.doc["animations"] if a["name"] == name)
    js = json.loads((folder / ("755IU-LD1-Armored-" + tag + ".json")).read_bytes())
    data = {(t["bone"], t["rotation"]): t["data"] for t in js["tracks"]}
    assert js["fps"] == 24 and js["frames"] == 145
    original = next(t for t in m.doc["animations"] if t["name"] == name)
    assert original["channels"] == a["channels"]
    ed = 0.0
    tr = {}
    changes = set()
    for ch in a["channels"]:
        i = ch["target"]["node"]
        k = q.nodes[i]["name"]
        p = ch["target"]["path"]
        assert p in ("translation", "rotation")
        s = a["samplers"][ch["sampler"]]
        t = q.get(s["input"]).ravel().astype(float)
        v = q.get(s["output"]).astype(float)
        assert len(t) == len(v) and np.diff(t).min() > 0 and abs(t[-1] - 6) < 1e-7
        assert np.max(abs(t - np.linspace(0, 6, len(t)))) < 5e-7
        if s != original["samplers"][ch["sampler"]]:
            changes.add(k)
            assert k.startswith("Fold") or (k, p, name) == ("GunSpinR", "translation", "ToGatling")
        r = p == "rotation"
        external = np.array(data[k, r]).reshape(145, -1) * ([1, -1, -1, 1] if r else [-1, 1, 1])
        ed = max(ed, float(abs(v[:: (len(t) - 1) // 144] - external).max()))
        tr[i, p] = (t, v)
    assert ed < 1e-5 and len(data) == len(tr)
    T = np.arange(144 * 256 + 1) / 24 / 256
    W = {}

    def world(i):
        if i not in W:
            M = np.tile(np.eye(4), (len(T), 1, 1))
            a = q.nodes[i]
            if (i, "rotation") in tr:
                t, r = tr[i, "rotation"]
                M[:, :3, :3] = Slerp(t, Rotation.from_quat(r))(T).as_matrix()
            else:
                M[:, :3, :3] = Rotation.from_quat(a.get("rotation", [0, 0, 0, 1])).as_matrix()
            if (i, "translation") in tr:
                t, x = tr[i, "translation"]
                M[:, :3, 3] = np.stack([np.interp(T, t, c) for c in x.T], axis=1) * 1000
            else:
                M[:, :3, 3] = np.array(a.get("translation", [0, 0, 0])) * 1000
            W[i] = world(up[i]) @ M if i in up else M
        return W[i]

    d = {}
    for k, v in path.items():
        p = []
        for e in ("start", "end"):
            anchor = info["mounts"].get(k + " " + e, v[e])
            key = anchor.get("anchor", anchor.get("bone"))
            p.append((world(q.lut[key]) @ ib[key] @ np.r_[anchor["point"], 1])[:, :3])
        A, B = [world(q.lut[k + x]) for x in ("_0", "_1")]
        l1, l2 = info["links"][name][k]
        gaps = np.array(
            [
                A[:, :3, 3] - p[0],
                A[:, :3, 3] + l1 * A[:, :3, 2] - B[:, :3, 3],
                B[:, :3, 3] + l2 * B[:, :3, 2] - p[1],
            ]
        )
        g = np.linalg.norm(gaps, axis=2)
        d[k] = dict(
            peakMm=np.round(g.max(1), 6).tolist(),
            integerMm=np.round(g[:, ::256].max(1), 6).tolist(),
            peakAt=(1 + g.argmax(1) / 256).tolist(),
        )
    worst = max(max(x["peakMm"]) for x in d.values())
    print(name, ed, worst, [(k, x["peakMm"]) for k, x in d.items() if max(x["peakMm"]) > 0.02])
    assert worst < 0.05
    summary["clips"][name] = dict(
        changed=sorted(changes),
        samples=len(T),
        frames=145,
        jsonTracks=len(data),
        jsonError=ed,
        maxGapMm=worst,
        joints=d,
    )


for name, tag in [("ToGatling", "gatling"), ("ToTwin", "twin")]:
    check(name, tag)
(here / "readback.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf8")


def verify_results():
    def read(p):
        return json.loads(p.read_bytes())

    sha = info["candidate"]
    for name, n in [("surfaces", 64), ("detail", 512)]:
        rep = read(here / (name + ".json"))
        assert rep["candidate"] == sha and rep["subdivision"] == n
        for clip in ("ToGatling", "ToTwin"):
            v = rep["clips"][clip]
            assert v["frames"] == (9217 if n == 64 else 6151)
            assert v["pairChecks"] >= (2000 if n == 64 else 8)
            assert not v["hits"] and v["linkFloorMm"] > 0
    a, b = [read(here / f) for f in ("belt.json", "belt-before.json")]
    assert a["candidate"] == sha and b["candidate"] == info["source"] and a["clips"] == b["clips"]
    drivers = [root / "GripGate.cs", root / "Receiver/LD1Docking.cs", root / "Clearance/LD1Test.cs"]
    for unit in ("LE2", "LR1", "LR3"):
        rec = read(here / "Unity" / (unit + "-vs-LD1.json"))
        pair = unit == "LR3"
        host = (
            root.parent / "Armed-27-r3" / ("Paired" if pair else "Stance/Selected") / ("755IU-" + unit)
        )
        assert rec["guestSha256"] == sha and rec["hostSha256"] == digest(next(host.glob("*-WIP.vrm")))
        assert rec["surfaceClear"] and rec["samples"] == (370 if pair else 366)
        log = rec["playMode"]
        assert all(log[v] for v in ["play", "ok", "waitCore", "waitHands", "attached"])
        assert log["firstRelease"] == (121 if pair else -1) and log["split"] == pair
        assert log["scale"] < 1e-5 and log["wristError"] < 0.001
        for name, h in rec["motionAndDriverSha256"].items():
            (f,) = [p for p in [*drivers, host / name, folder / name] if p.is_file() and p.name == name]
            assert digest(f) == h, f
        for f in (36, 120, 145):
            assert (here / "Unity" / f"{unit}-{f}.png").read_bytes().startswith(b"\x89PNG")
        print(unit, log["gpu"], rec["samples"], log["firstRelease"], log["wristError"])


if "--all" in sys.argv:
    verify_results()
