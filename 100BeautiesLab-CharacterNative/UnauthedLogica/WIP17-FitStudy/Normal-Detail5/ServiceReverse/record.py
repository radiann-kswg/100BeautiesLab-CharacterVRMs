"""Verify old playback or record the selected 30_A_3 reverse run after both paired tests."""
import argparse
import hashlib
import struct
import sys

from evaluate import HERE, SRC, WORK, audit, check, read, save, sha, np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R, Slerp

sys.path.insert(0, str(HERE.parents[1] / "Ground-5"))
from rig import C, File, Rig, path

MODEL = path("30", SRC / "Models")
TAG = "7274IS30"


def continuous(rot):
    q = rot.as_quat()
    flip = np.where((q[1:]*q[:-1]).sum(axis=1) < 0, -1, 1)
    return q*np.cumprod(np.r_[1, flip])[:, None]


def motion(rig, raw):
    # Contact5/ride.py projection, evaluated on the supplied F1 envelope in CPU batches.
    check(raw.shape == (2970, 7) and np.isfinite(raw).all(), "Expected 360 Hz, 8.25 s")
    hull, = [x for x in read(SRC/"Calibrate/hulls.json")["hulls"] if x["id"] == "30_A_3"]
    sn, cs = np.sin(np.deg2rad(hull["phi"])), np.cos(np.deg2rad(hull["phi"]))
    basis = np.array([[sn, 0, cs], [0, 1, 0], [-cs, 0, sn]])
    skin = rig.skin({k: v[:1] for k, v in rig.raw.items()})
    body = rig.hull(skin, 0) - C
    vertices = body[ConvexHull(body).vertices] @ basis.T

    def height(axes):
        return np.concatenate([(axes[i:i+256] @ vertices.T).max(axis=1)
                               for i in range(0, len(axes), 256)])

    native = np.vstack(([0., raw[0, 1], 0., 0., 0., 0., 1.], raw))
    clock = np.arange(len(native))
    t = np.arange(4*len(raw)+1)/4
    roll = Slerp(clock, R.from_quat(native[:, 3:]))(t)
    actual = height(-roll.as_matrix()[:, 1, :])
    xyz = np.stack([np.interp(t, clock, x) for x in native[:, :3].T], axis=1)
    seconds = np.arange(721)/720
    ease = seconds**3*(10+seconds*(-15+6*seconds))
    center = np.zeros((12601, 3))
    center[:721, 1] = C[1] + (actual[0]+.004-C[1])*ease
    center[721:] = xyz[1:] @ basis * 1000
    center[721:, 1] = actual[1:] + .004
    q = R.from_matrix(np.concatenate((np.repeat(np.eye(3)[None], 720, 0), basis.T@roll.as_matrix()@basis)))
    offset = center - q.apply(C)
    node = rig.nodes[rig.root]
    base = np.array(rig.raw.get((rig.root, "translation"), [node.get("translation", [0., 0., 0.])])[0])*1000
    rotation = R.from_quat(rig.raw.get((rig.root, "rotation"), [node.get("rotation", [0, 0, 0, 1])])[0])
    tracks = dict(translation=np.asarray((q.apply(base)+offset)*.001, dtype="<f4"),
                  rotation=np.asarray(continuous(q*rotation), dtype="<f4"))
    ride = dict(position=(offset*[-.001, .001, .001]).round(10).ravel().tolist(),
                rotation=(continuous(q)*[1,-1,-1,1]).round(10).ravel().tolist())

    encoded = R.from_quat(tracks["rotation"])*rotation.inv()
    tr = tracks["translation"].astype(float)*1000
    check((encoded*q.inv()).magnitude().max() < 1e-6 and
          abs(tr-encoded.apply(base)-offset).max() < .001, "Encoding drift")
    mid = Slerp(np.arange(len(encoded)), encoded)(np.arange(len(encoded)-1)+.5)
    y = ((tr[1:]+tr[:-1])*.5 + mid.apply(C-base))[720:, 1]
    diff = y - height(-(mid.as_matrix()[720:, 1, :] @ basis.T))
    check(diff.min() >= 0, "Interpolated reverse clip penetrates floor")
    return tracks, ride, dict(samples=len(encoded), minMidMm=float(diff.min()), maxMidMm=float(diff.max()),
                              maxYCorrectionMm=float(abs(actual[1:]+.004-1000*xyz[1:, 1]).max()))


def root_outputs(file, root):
    clip, = [x for x in file.doc["animations"] if x["name"] == "CoreReverse"]
    outputs = {}
    for ch in clip["channels"]:
        if ch["target"]["node"] != root:
            continue
        sample = clip["samplers"][ch["sampler"]]
        check(sample["interpolation"] == "LINEAR" and
              np.array_equal(file.get(sample["input"]).ravel(), (np.arange(12601)/1440).astype("f4")),
              "Unexpected time base")
        outputs[ch["target"]["path"]] = sample["output"]
    check(set(outputs) == {"rotation", "translation"}, "Unexpected reverse root")
    return outputs


def patch_reverse(src, raw, verify_only=False, output=HERE):
    rig, file = Rig(src), File(src)
    check("VRMC_vrm" in file.doc["extensions"], "Not VRM 1.0")
    tracks, ride, log = motion(rig, raw)
    outputs = root_outputs(file, rig.root)
    doc = file.doc
    source_ride = read(src.with_name(TAG+"-ride.json"))
    check(source_ride["trial"] == rig.sha, "Playback/model mismatch")
    if verify_only:
        for prop, index in outputs.items():
            log[prop+"Error"] = float(abs(file.get(index)-tracks[prop]).max())
            check(log[prop+"Error"] < 1e-6, prop)
        for prop in ride:
            diff = abs(np.array(ride[prop])-source_ride["reverse"][prop]).max()
            check(diff < 1e-6, prop)
        return log

    # Only patch the two private, fixed-size binary views. Preserve original JSON bytes.
    source = src.read_bytes()
    start = 28 + struct.unpack_from("<I", source, 12)[0]
    data = bytearray(source)
    for prop, index in outputs.items():
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        values = tracks[prop]
        check(a["componentType"] == 5126 and not a.get("byteOffset") and not v.get("byteStride")
              and a["count"] == 12601 and not ({"min","max"} & a.keys())
              and v["byteLength"] == values.nbytes and v["buffer"] == 0, "Nonstandard accessor")
        check(sum(s["output"] == index for c in doc["animations"] for s in c["samplers"]) == 1
              and sum(other.get("bufferView") == a["bufferView"] for other in doc["accessors"]) == 1,
              "Shared animation data")
        at = start + v["byteOffset"]
        check(source[at:at+values.nbytes] == file.get(index).tobytes(), "Binary offset mismatch")
        data[at:at+values.nbytes] = values.tobytes()
    uid = hashlib.sha256(data).hexdigest()
    sidecars = {}
    for key in ("balance", "motion", "rest", "ride", "surface"):
        p = src.with_name(TAG+"-"+key+".json")
        body = read(p)
        if "trial" in body:
            check(body["trial"] == rig.sha, "Mismatched "+key)
            body["trial"] = uid
        if key == "ride":
            body["reverse"] = ride
        sidecars[p.name] = body
    dest = output/"Models"/TAG
    dest.mkdir(parents=True, exist_ok=False)
    target = dest/src.name
    target.write_bytes(data)
    out = File(target)
    check(out.doc == doc and sha(target) == uid, "VRM mismatch")
    for i in range(len(doc["accessors"])):
        if i in outputs.values():
            prop, = [p for p, ix in outputs.items() if ix == i]
            check(np.array_equal(out.get(i), tracks[prop]), prop)
        else:
            check(np.array_equal(out.get(i), file.get(i)), "Unexpected change at accessor "+str(i))
    for name, obj in sidecars.items():
        if obj == read(src.with_name(name)):
            (dest/name).write_bytes(src.with_name(name).read_bytes())
        else:
            save(dest/name, obj)
        check(read(dest/name) == obj, name)
    return dict(source=rig.sha, trial=uid, projection=log, reference="30_A_3", hz=360, mu=.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-source", action="store_true", help="read-only check of the previous playback")
    rounds = parser.add_mutually_exclusive_group()
    rounds.add_argument("--round2", action="store_true", help="require both training groups and the locked Holdout2")
    rounds.add_argument("--round3", action="store_true", help="require all three groups and the locked Holdout3")
    args = parser.parse_args()
    check(sha(MODEL) == read(SRC/"30-bake.json")["trial"], "Wrong ServiceDrive model")
    if args.check_source:
        with np.load(SRC/"30-representative.npz") as recorded:
            print(patch_reverse(MODEL, recorded["30_A_3_b"], verify_only=True))
        return
    if args.round2 or args.round3:
        if args.round3:
            import round3 as phase
        else:
            import round2 as phase
        result, raw = phase.assess()
        check(result["accepted"] and result == read(phase.OUT/"summary.json"), "Rejected or changed results")
        code, output, folder, series = result["choice"], phase.OUT, phase.CACHE, phase.TRAIN[0]
    else:
        main_report, runs = audit("Main", write=False)
        code = main_report["selected"]
        check(code is not None, "No passing Main profile")
        extra, _ = audit("Holdout", write=False)
        check(extra["selected"] == code, "Holdout missing or failed")
        check(all(main_report["settings"][key] == extra["settings"][key]
                  for key in ("controller", "base", "harness", "physics")), "Different trial builds")
        raw, output, folder, series = runs[code], HERE, WORK, "Main"
    check(not any((output/f).exists() for f in ("30-representative.npz","30-bake.json")), "Existing recording")
    log = patch_reverse(MODEL, raw, output=output)
    np.savez_compressed(output/"30-representative.npz", **{"30_A_3_b":raw})
    log.update(reverse=code, reverseSet=series, forward=read(SRC/"30-bake.json")["forward"],
               originsSha=sha(folder/series/"origins.bin"))
    if args.round2:
        log.update(selectionSha=result["selectionSha"], holdout2AbsolutePass=result["holdout2AbsolutePass"])
    if args.round3:
        log.update(selectionSha=result["selectionSha"], holdout3AbsolutePass=result["holdout3AbsolutePass"])
    save(output/"30-bake.json", log)
    print(log)


if __name__ == "__main__":
    main()
