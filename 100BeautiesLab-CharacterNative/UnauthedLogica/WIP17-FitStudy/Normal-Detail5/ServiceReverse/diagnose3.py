"""Reconstruct 556's warning and release windows on Round2 traces. Never steps physics."""
from collections import Counter, defaultdict
import json

import evaluate as ev
import round2 as r2
from scipy.signal import lfilter
from evaluate import np

HYBRID = 556350305
OUT = ev.HERE / "Round3"
METRICS = ("distance5", "maxSide", "error", "finalPeak", "overshoot", "drift")


def first(mask):
    found = np.flatnonzero(mask)
    return int(found[0]) if len(found) else None


def describe(t, v):
    h = t["hz"]
    sec = np.arange(len(v))/h
    x, z = -1000*v[:, 5], 1000*v[:, 6]
    a = np.exp(-16/h)
    slow = lfilter([1-a], [1, -a], v[:, 7:], axis=0, zi=[a*v[0, 7:]])[0]
    speed, vz = -1000*slow[:, 0], 1000*slow[:, 1]
    i, j = first(x >= 175), first(x >= 285)
    ev.check(i is not None and j is not None, "Missing ridge sample")
    up = 1-2*(float(v[i, 1])**2+float(v[i, 3])**2)
    forward = 1-2*(float(v[j, 1])**2+float(v[j, 2])**2)
    early = up <= .190 and z[i] < -140 and vz[i] <= -85
    outside = forward > .550 and z[j] < -140 and vz[j] < -90
    projected = z+.20*vz
    lead = first((sec >= .6) & (sec < 2.65) & (x > 255) & (x < 750) &
                 (projected < -177) & (vz < -24))
    reversal = first((sec > sec[j]) & (sec < 3.5) & (speed <= 0))
    low = first((x >= 320) & (x < 455) & (speed < 80) & (sec < 2.45) &
                (np.maximum.accumulate(x) < 500))
    late = 7*h+1
    tail = np.linalg.norm(v[late:, 7:], axis=1)*1000
    peak = late+int(tail.argmax())
    out = dict(run=t["run"], code=t["code"], flags=t["flags"], firstSec=t["firedSec"],
               restartSec=t["restartSec"], at175=sec[i], upY=up, z175=z[i], vz175=vz[i],
               at285=sec[j], forwardZ=forward, z285=z[j], vz285=vz[j], prediction285=projected[j],
               leadSec=sec[lead] if lead is not None else None, xAt2=x[2*h], zAt2=z[2*h],
               reverseSec=sec[reversal] if reversal is not None else None,
               ridgeLowSec=sec[low] if low is not None else None,
               ridgeLowX=x[low] if low is not None else None,
               ridgeLowZ=z[low] if low is not None else None,
               ridgeLowVz=vz[low] if low is not None else None,
               furthest=x.max(), furthestSec=sec[int(x.argmax())],
               peakSec=t["peakSec"], signedPeak=t["signedPeak"], overSec=t["firstOverSec"],
               z8=t["z8"], progress8=-t["x8"], tailPeakSec=sec[peak], tailMedian=np.median(tail),
               tailSpanX=np.ptp(x[7*h:]), tailSpanZ=np.ptp(z[7*h:]),
               forceMax=t["maxForceN"], commandMax=t["maxCommandMm"], strokeMax=t["measuredStrokeMm"])
    out.update({key: t[key] for key in METRICS})
    if t["code"] != HYBRID:
        return out
    out.update(probe175=early, probe285=outside)
    ev.check(t["flags"] == int(early)+2*int(outside), "Reconstructed flags disagree")
    # Infer the last nonzero weight, not the unlogged net force or actuator state.
    gate = (sec < 2.45) & (np.maximum.accumulate(x) < 510)
    active = gate & ((early & (x > 175) & (speed < 480)) |
                     (outside & (x > 285) & (z+.18*vz < -145)))
    if t["restartSec"]:
        b = round(h*t["restartSec"])
        active |= gate & (sec > sec[b]) & (sec < sec[b]+.575)
        out.update(restartX=x[b], restartZ=z[b], restartSpeed=speed[b], restartVz=vz[b],
                   speedAfter170ms=speed[b+round(.17*h)])
    else:
        out.update(dict.fromkeys(("restartX","restartZ","restartSpeed","restartVz","speedAfter170ms")))
    end = int(np.flatnonzero(active)[-1]) if active.any() else None
    ev.check((end is None) == (t["firedSec"] is None), "Unexpected actuation")
    if end is not None:
        out.update(lastActiveSec=sec[end], xRelease=x[end], zRelease=z[end], vzRelease=vz[end],
                   extraSideAfterRelease=max(0, abs(z[end:]).max()-abs(z[end])))
    else:
        out.update(dict.fromkeys(("lastActiveSec","xRelease","zRelease","vzRelease","extraSideAfterRelease")))
    return out


def pair(name, group):
    c, baseline = group[ev.CURRENT]
    t, v = group[HYBRID]
    p = describe(t, v)
    bad = [k for k in METRICS if (t[k]-c[k])*(-1 if k == "distance5" else 1) > 0]
    # Include initial-state differences. They may precede any control change.
    diff = first((baseline != v).any(axis=1))
    change = first(np.linalg.norm(v[:, 5:7]-baseline[:, 5:7], axis=1) > .001)
    fired = t["firedSec"]
    reasons = []
    if diff == 0:
        reasons.append("initial-difference")
    if c["distance5"] < 500:
        reasons.append("current-stall")
    if t["distance5"] < 500:
        reasons.append("556-stall")
    if fired is None:
        reasons.append("no-556-intervention")
    if t["id"] == "30_B_3":
        reasons.append("current-only-fixed-minusZ")
    if p["leadSec"] and (not fired or p["leadSec"] < fired):
        reasons.append("lead-before-action")
    if p["flags"] & 1:
        reasons.append("early-minusZ-then-lane")
    if p["flags"] & 2:
        reasons.append("outside-PD")
    if t["restartSec"]:
        reasons.append("rollback-outward" if p["restartVz"] < 0 else "rollback-return")
    if p["lastActiveSec"] and p["vzRelease"] < -35 and p["extraSideAfterRelease"] > 10:
        reasons.append("outward-after-release")
    if t["z8"] > 100 and p["z285"] < 0:
        reasons.append("positive-rebound")
    if t["finalPeak"] > c["finalPeak"] and p["tailSpanX"] < 1 and p["tailSpanZ"] < 1:
        reasons.append("sub-mm-tail")
    return dict(series=name, id=t["id"], hz=t["hz"], mu=t["mu"], currentRun=c["run"],
                currentStall=c["distance5"] < 500, stall=t["distance5"] < 500,
                worse="|".join(bad), evidence="|".join(reasons),
                firstDiffSec=diff/t["hz"] if diff is not None else None,
                firstGap1mmSec=change/t["hz"] if change is not None else None,
                **p, **{"current_"+k:c[k] for k in METRICS}, **{"delta_"+k:t[k]-c[k] for k in METRICS})


def generate():
    result, _ = r2.assess()
    ev.check(result == ev.read(r2.OUT/"summary.json") and result["choice"] == HYBRID, "Changed result")
    pairs, stalls, summary = [], [], {}
    for name in ("TuneExtra", "Holdout2"):
        rep, _, rows = r2.measure_batch(name, HYBRID)
        ev.check(json.loads(json.dumps(rep)) == ev.read(r2.OUT/name/"summary.json"), "Changed series")
        poses = np.memmap(r2.CACHE/name/"poses.bin", mode="r", dtype="<f4").reshape(-1,9)
        groups = defaultdict(dict)
        pos = 0
        for t in rows:
            n = 8*t["hz"]+1
            v = poses[pos:pos+n]
            pos += n
            groups[t["id"], t["hz"], t["mu"]][t["code"]] = t, v
            if t["distance5"] < 500:
                d = describe(t, v)
                mode = ("bare" if t["code"] == ev.OLD else
                        "fixed-minusZ" if t["code"] == ev.CURRENT and t["id"] == "30_B_3" else
                        "no-overlay" if t["firedSec"] is None else
                        "restart" if t["restartSec"] else "feedback")
                stalls.append(dict(series=name, id=t["id"], hz=t["hz"], mu=t["mu"], mode=mode,
                                   **{k:d[k] for k in ("run","code","flags","firstSec","restartSec",
                                       "leadSec","at285","forwardZ","z285","vz285","prediction285",
                                       "ridgeLowSec","ridgeLowX","ridgeLowZ","ridgeLowVz","reverseSec",
                                       "furthest","furthestSec","distance5","peakSec","signedPeak","error",
                                       "forceMax","commandMax","strokeMax")}))
        batch = [pair(name, group) for group in groups.values()]
        pairs.extend(batch)
        ev.check(len(batch) == 72, "Unpaired series")
        summary[name] = dict(pairs=len(batch), worse=sum(bool(d["worse"]) for d in batch),
                             counts=Counter(k for d in batch for k in d["worse"].split("|") if k),
                             stalls=Counter(t["code"] for t in stalls if t["series"] == name),
                             source=rep["sha256"])
    OUT.mkdir(exist_ok=True)
    for path, data in (("paired.csv", pairs), ("stalls.csv", stalls)):
        ev.write_csv(OUT/path, [{k:round(float(v), 7) if isinstance(v,(float,np.floating)) else v
                                 for k,v in row.items()} for row in data])
    ev.save(OUT/"diagnosis.json", summary)
    print(len(pairs), "pairs,", len(stalls), "missed runs")
    for name, group in summary.items():
        print(name, group["worse"], group["counts"], group["stalls"])


if __name__ == "__main__":
    generate()
