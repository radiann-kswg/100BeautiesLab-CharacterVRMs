"""Replay only the first-round observations. A warning is not a simulated outcome."""
import csv
import json
from evaluate import HERE, WORK, audit, check, np, read, save, write_csv
from scipy.signal import lfilter
from scipy.spatial.transform import Rotation


def sample(z, hz):
    # The harness uses a first-order velocity filter. Only the final pre-start speed is saved.
    a = np.exp(-16/hz)
    slow = lfilter([1-a], [1, -a], z[:, 7:], axis=0, zi=[a*z[0, 7:]])[0]
    travel, lat, advance, vz = -z[:, 5], z[:, 6], -slow[:, 0], slow[:, 1]
    i, j = [int(np.argmax(travel >= d)) for d in (.175, .285)]
    check(0 < i < j, "First crossing missing")
    up, facing = Rotation.from_quat(z[[i,j], 1:5]).as_matrix()
    # Vertical component of local +Y, and world Z component of local +Z.
    early = up[1, 1] <= .190 and lat[i] < -.140 and vz[i] <= -.085
    outside = facing[2, 2] > .550 and lat[j] < -.140 and vz[j] < -.090
    first500 = np.flatnonzero(travel >= .500)
    end = min(int(np.ceil(2.45*hz)), int(first500[0]) if len(first500) else len(z))
    low = np.flatnonzero((travel[:end] >= .320) & (travel[:end] < .455) & (advance[:end] < .080))
    sec = i/hz if early else j/hz if outside else None
    lead = float(low[0]/hz - sec) if sec is not None and len(low) else None
    return dict(t175=i/hz, upY=up[1, 1], z175=lat[i]*1000, vz175=vz[i]*1000,
                t285=j/hz, forwardZ=facing[2, 2], z285=lat[j]*1000, vz285=vz[j]*1000,
                flag="early" if early else "outside" if outside else "", warningSec=sec,
                crossedBy5=bool(len(first500) and first500[0] <= 5*hz),
                lowSpeedSec=low[0]/hz if len(low) else None,
                lowAtMm=float(travel[low[0]])*1000 if len(low) else None, leadSec=lead)


def summary(rows):
    missed = [t for t in rows if not t["reached"]]
    slows = [t for t in rows if t["lowSpeedSec"] is not None]
    leads = [t["leadSec"] for t in slows if t["leadSec"] is not None]
    return dict(n=len(rows), missed=len(missed), warnedMiss=sum(bool(t["flag"]) for t in missed),
                ridgeSlow=len(slows), warnedSlow=len(leads), slowMiss=sum(not t["reached"] for t in slows),
                crossedThenMissed=sum(t["crossedBy5"] for t in missed),
                warnedReach=sum(bool(t["flag"]) and t["reached"] for t in rows),
                early=sum(t["flag"]=="early" for t in rows), outside=sum(t["flag"]=="outside" for t in rows),
                first=min(leads, default=None), last=max(leads, default=None))


def main():
    result, details = {}, []
    for name in ("Main", "Holdout"):
        report, _ = audit(name, write=False)
        check(json.loads(json.dumps(report)) == read(HERE/name/"summary.json"), "Archived summary differs")
        raw = np.memmap(WORK/name/"poses.bin", dtype="<f4", mode="r").reshape(-1,9)
        batch = []
        offset = 0
        with (WORK/name/"trials.csv").open(encoding="utf-8-sig") as f:
            for index, row in enumerate(csv.DictReader(f)):
                hz, code = int(row["hz"]), int(row["profile"])
                z = raw[offset:offset+8*hz+1]
                offset += len(z)
                fired = float(row["fired"])
                at = round(fired*hz) if fired >= 0 else None
                batch.append(dict(series=name, run=index, id=row["id"], hz=hz, mu=round(float(row["friction"]),3),
                                  code=code, reached=bool(-z[5*hz,5] >= .5), firedSec=fired if at is not None else None,
                                  firedMm=-float(z[at,5])*1000 if at is not None else None, **sample(z, hz)))
        check(offset == len(raw), "Unused poses")
        details.extend(batch)
        result[name] = {c: {tag: summary([t for t in batch if t["code"]==c and t["id"]==tag])
                            for tag in groups} for c, groups in report["byHull"].items()}
    target = HERE/"Round2"
    save(target/"warnings.json", result)
    write_csv(target/"warnings.csv", details)
    print(len(details), "traces checked", summary(details))


if __name__ == "__main__":
    main()
