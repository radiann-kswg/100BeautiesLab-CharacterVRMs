"""Read back the wheel chain and compare r06 and r07 at every STEP."""
import json
import numpy as np
from wheel import BASE, GLB, HERE, OUT, PATTERN, SRC, make, require, save, verify


def bounds_and_unchanged(v, old):
    parts, _, _ = verify.geometry(v)
    prior, _, _ = verify.geometry(old)
    bound = 0.
    changed = 0
    for k, group in parts.items():
        name = v.nodes[k]["name"]
        before = np.vstack([p for p, _ in prior[k]]).reshape(-1, 3)
        after = np.vstack([p for p, _ in group]).reshape(-1, 3)
        if PATTERN.fullmatch(name):
            bound = max(bound, np.max(before.min(0)-after.min(0)), np.max(after.max(0)-before.max(0)))
            changed += 1
        else:
            require(np.array_equal(before, after), "unexpected mesh change " + name)
    require(changed == 576 and bound * 1000 < .0001, "outside original boxes")
    return dict(edited=changed, unchanged=len(parts)-changed, box_extra_mm=float(bound*1000))


def wheel_chain(v, tracks):
    # Compare physical contact flats, with distances in mm. The 40-gon
    # central drum has 19 mm circumradius and 16 mm half-length. Its
    # inscribed disk contains every root patch |x|<=1.8, 13<=z<=15.
    by_name = {n["name"]: n for n in v.nodes}
    clock = np.unique(np.concatenate([x[0] for x in tracks.values()]))
    gap = 0.
    min_overlap = dict(root=np.inf, slide=np.inf, tip=np.inf, pads=np.inf)
    require(np.hypot(1.81, 15.01) < 19 * np.cos(np.pi/40), "hub disk")

    def sample(name):
        require((name, "rotation") not in tracks, "wheel rotation")
        times, x = tracks[name, "translation"]
        values = x[np.maximum(0, np.searchsorted(times, clock, side="right") - 1)]
        return values.astype(float) * 1000

    def span(a, b, c, d):
        return np.min(np.minimum(b, d) - np.maximum(a, c))

    for j in range(4):
        prefix = f"Wheel{j}__"
        hub = prefix + "tyre"
        axis = verify.rigid(by_name[hub])[0][:, 2]
        for t in range(16):
            bars = [prefix + f"tread{t}__{i}" for i in range(5)]
            pads = [prefix + f"sole{t}__{i}" for i in range(4)]
            rot, _ = verify.rigid(by_name[bars[0]])
            require(np.max(np.abs(rot[:, 1] - axis)) < 1.e-7, "hub direction")
            for name in bars+pads:
                r, _ = verify.rigid(by_name[name])
                require(np.max(np.abs(r - rot)) < 1.e-9, "wheel frames")
            path = np.stack([sample(n) for n in [hub]+bars+pads])
            step = np.diff(path, axis=0) @ rot
            x, y, z = step[0].T
            require(np.abs(x).max() < .001 and np.abs(z-19).max() < .001, "root")
            gap = max(gap, abs(y+17).max())
            min_overlap["root"] = 2.
            for x, y, z in step[1:5].transpose(0, 2, 1):
                gap = max(gap, abs(y+2).max())
                min_overlap["slide"] = min(min_overlap["slide"], span(-1.86,1.86,x-1.86,x+1.86),
                                           span(-7,7,z-7,z+7))
            x, y, z = step[5].T
            gap = max(gap, abs(z-7.3).max())
            min_overlap["tip"] = min(min_overlap["tip"], span(-2,2,x-5.1,x+5.1),
                                     span(-1,1,y-21,y+21))
            for x, y, z in step[6:].transpose(0, 2, 1):
                gap = max(gap, abs(z-.6).max())
                # For either sign use a guaranteed flat strip (2.4 to
                # 4.7 mm) on the first pad and the second pad's full base.
                a = np.where(x > 0, 2.4, -4.7)
                min_overlap["pads"] = min(min_overlap["pads"], span(a,a+2.3,x-5.1,x+5.1),
                                          span(-19.5,19.5,y-21,y+21))
    require(gap < .0001 and min(min_overlap.values()) > 1.79, "lost support")
    return dict(step_times=len(clock), pairs=4*16*9, samples=4*16*9*len(clock),
                max_abs_plane_gap_mm=float(gap), min_short_side_mm={k:float(v) for k,v in min_overlap.items()})


def run():
    report = make()
    verify.GLB = HERE
    report["readback"] = verify.inspect(OUT, "4052")
    v, old = verify.File(OUT), verify.File(BASE)
    for k in ("materials", "nodes"):
        require(v.g[k] == old.g[k], k)
    for k in ("expressions", "humanoid"):
        require(v.g["extensions"]["VRMC_vrm"][k] == old.g["extensions"]["VRMC_vrm"][k], k)
    require([v.view(im["bufferView"]) for im in v.g["images"]] ==
            [old.view(im["bufferView"]) for im in old.g["images"]], "textures")
    report["original_vrm"] = old.sha
    report["original_glb"] = verify.File(SRC).sha
    report["comparison"] = bounds_and_unchanged(v, old)
    report["support"] = wheel_chain(v, verify.check_tracks(v, old))
    print(json.dumps(report, indent=2), flush=True)
    save(HERE/"checks.json", (json.dumps(report, indent=2)+"\n").encode("utf8"))


if __name__ == "__main__":
    run()
