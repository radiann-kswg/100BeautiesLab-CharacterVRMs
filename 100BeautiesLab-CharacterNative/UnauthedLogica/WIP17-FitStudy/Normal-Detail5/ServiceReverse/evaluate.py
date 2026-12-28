"""Audit archived or paired ServiceDrive runs. Use py -3.12 -B evaluate.py --help."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import os
import statistics
from pathlib import Path

for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"
if os.name == "nt":
    import ctypes
    kernel = ctypes.windll.kernel32
    proc = ctypes.c_void_p(-1)
    if not kernel.SetPriorityClass(proc, 0x4000) or not kernel.SetProcessAffinityMask(proc, 3):
        raise OSError("Could not apply CPU limits")

import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "ServiceDrive"
WORK = HERE.parents[4] / ".cache/service-reverse"
ARCHIVE = Path(r"D:\Unity UserFile\Codex Cowork Projects\100BeautiesLab-CharacterVRMs\.cache\service-drive\Calibrate")
OLD, CURRENT = 116350305, 336350305
OPTIONS = (356350305, 376350305, 396350305)
RATES = (220, 240, 260, 280, 300, 320, 340, 360, 380, 384, 400, 420, 440, 460, 480, 500, 520)
EXTRA = (228, 252, 292, 332, 372, 412, 452, 492, 512)
HULLS = ("30_A_3", "30_B_3")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8")


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_pairs(path, rows):
    """Plot the four archived pairs on identical axes. Include the raw peak samples."""
    cases = sorted({(t["id"], t["hz"], t["mu"]) for t in rows})
    check(len(cases) == 4, "Unexpected archive outlier count")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 680" width="1040" height="680">',
           '<title>7274IS30 後退時の横位置。現行制御で235 mmを超えた4条件を旧制御と比較</title>',
           '<rect width="100%" height="100%" fill="#fafbfc"/>',
           '<g font-family="Yu Gothic,Meiryo,sans-serif" fill="#182b3b" font-size="14">',
           '<text x="28" y="36" font-weight="bold" font-size="20">7274IS30　後退中の横位置 Z（mm）</text>',
           '<text x="28" y="65">Calibrate　形状 B　｜　走行開始からの秒数　｜　破線は −235 mm</text>',
           '<text x="702" y="39" fill="#00766c">旧　116350305</text>',
           '<text x="860" y="39" fill="#bb402a">現行　336350305</text>']
    for j, (tag, h, mu) in enumerate(cases):
        x, y = 74 + (j%2)*508, 145 + (j//2)*290
        svg.append(f'<text x="{x}" y="{y-35}" font-size="17" font-weight="bold">{h} Hz　摩擦 {mu:.2f}</text>')
        for z in (0, -100, -200, -300, -400, -500):
            u = y - .36*z
            svg.extend([f'<path d="M{x} {u}h420" stroke="#d4dde6"/>',
                        f'<text x="{x-10}" y="{u+5}" text-anchor="end">{z}</text>'])
        for t in range(0, 9, 2):
            svg.append(f'<text x="{x+52.5*t}" y="{y+203}" text-anchor="middle">{t} s</text>')
        svg.append(f'<path d="M{x} {y+.36*235}h420" stroke="#874820" stroke-dasharray="5 4"/>')
        for code, color in [(OLD, "#00766c"), (CURRENT, "#bb402a")]:
            samples = [t for t in rows if (t["id"], t["hz"], t["mu"], t["code"]) == (tag,h,mu,code)]
            points = " ".join(f'{x+52.5*t["seconds"]:.2f},{y-.36*t["z"]:.2f}' for t in samples)
            svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.6"/>')
            if code == CURRENT:
                low = min(samples, key=lambda t: t["z"])
                px, py = x+52.5*low["seconds"], y-.36*low["z"]
                svg.extend([f'<circle cx="{px}" cy="{py}" r="4.5" fill="{color}"/>',
                            f'<text x="{x+420}" y="{y-35}" text-anchor="end" fill="{color}">{low["z"]:.1f} mm　{low["seconds"]:.3f} s</text>'])
    path.write_text("\n".join(svg+["</g></svg>"])+"\n", encoding="utf8")


def check_trial(folder):
    log = (folder / "test.log").read_text(encoding="utf8", errors="replace")
    check("ServiceDrive start 6000.7.0f1 playing=True separate=True" in log and
          "ServiceDrive complete" in log, "Incomplete or wrong Unity trial")
    check(sha(folder/"hulls.json") == sha(SRC/"Calibrate/hulls.json"), "Wrong hulls")


def matrix(name, folder):
    check_trial(folder)
    if name == "Before":
        check(sha(folder/"trials.csv") == sha(SRC/"Calibrate/trials.csv"), "Wrong archived CSV")
        return (OLD, CURRENT), RATES, (.45, .5, .55)
    cfg = read(folder/"settings.json")
    for key, path in (("base", SRC/"ServiceDrive.cs"), ("controller", HERE/"ReverseControl.cs"),
                      ("harness", WORK/"Project/Assets/ServiceDrive.cs"),
                      ("physics", HERE.parents[4]/".cache/contact5/Project/ProjectSettings/DynamicsManager.asset")):
        check(cfg[key].lower() == sha(path), "Changed " + key)
    codes = tuple(map(int, cfg["codes"].split(",")))
    if name == "Main":
        check(codes == (OLD, CURRENT, *OPTIONS), "Unexpected tuning series")
        return codes, RATES, (.45, .5, .55)
    check(len(codes) == 3 and codes[:2] == (OLD, CURRENT) and codes[2] in OPTIONS, "Unexpected holdout")
    return codes, EXTRA, (.425, .475, .525, .575)


def observe(z, hz):
    # Reconstruct slow from saved COM velocities. Seed with the final pre-run speed.
    # Only a diagnostic on unchanged records. fired in the actual trial is authoritative.
    a = 1 - math.exp(-16 / hz)
    vz = float(z[0, 8])
    first, top = None, None
    for i, row in enumerate(z[:int(hz*2.45)+1]):
        vz += a * (float(row[8]) - vz)
        if .35 <= i/hz < 2.45 and .232 <= -row[5] <= .328 and row[6] < -.060:
            top = max(vz, top) if top is not None else vz
            if first is None and vz >= .075:
                first = i/hz
    return first, None if top is None else top * 1000


def measure(row, z, index):
    h = int(row["hz"])
    check(len(z) == 8*h+1 and np.isfinite(z).all(), "Missing pose")
    check(np.allclose(z[-1, 5:7], [float(row["x"]), float(row["z"])], atol=1e-7, rtol=0),
          "Pose offset mismatch")
    check(row["mode"] == "old" and float(row["direction"]) == -1 and float(row["ballast"]) == 6
          and float(row["distribution"]) == 0, "Not the requested reverse test")
    side = abs(z[:, 6])
    check(abs(float(side.max()) - float(row["maxZ"])) < 1e-7, "Side peak mismatch")
    check(z[5*h, 5] < 0 and z[-1, 5] < 0, "Wrong travel direction")
    zpeak = int(side.argmax())
    over = np.flatnonzero(side > .235)
    speed = np.linalg.norm(z[-h:, 7:9], axis=1)
    start, top = observe(z, h)
    reaches = np.flatnonzero(-z[:, 5] >= .400)
    lip = z[reaches[0]] if len(reaches) else None
    return dict(run=index, id=row["id"], hz=h, mu=round(float(row["friction"]), 3),
                code=int(row["profile"]), distance5=-float(z[5*h, 5])*1000,
                maxSide=float(row["maxZ"])*1000, peakSec=zpeak/h, signedPeak=float(z[zpeak, 6])*1000,
                firstOverSec=int(over[0])/h if len(over) else None, x8=float(row["x"])*1000,
                z8=float(row["z"])*1000, error=math.hypot(1040+float(row["x"])*1000, float(row["z"])*1000),
                overshoot=max(0., float(abs(z[:5*h+1, 5]).max())*1000-1040),
                finalPeak=float(speed.max())*1000,
                drift=float(np.linalg.norm(z[5*h:, 5:7]-z[5*h, 5:7], axis=1).max())*1000,
                zAt400=None if lip is None else float(lip[6])*1000,
                vzAt400=None if lip is None else float(lip[8])*1000,
                windowVzMax=top, observedSec=start, firedSec=float(row["fired"]) if float(row["fired"]) >= 0 else None)


def stats(rows):
    return dict(n=len(rows), reach=sum(t["distance5"] >= 500 for t in rows),
                short=min(t["distance5"] for t in rows), maxSide=max(t["maxSide"] for t in rows),
                over235=sum(t["maxSide"] > 235 for t in rows),
                overshoot=max(t["overshoot"] for t in rows), mean=statistics.mean(t["error"] for t in rows),
                worst=max(t["error"] for t in rows), slow=sum(t["finalPeak"] <= 30 for t in rows),
                maxFinalSpeed=max(t["finalPeak"] for t in rows), drift=max(t["drift"] for t in rows),
                triggered=sum(t["firedSec"] is not None for t in rows))


def failures(before, after):
    # Require strict targets and no regression against the current control in this series.
    limits = dict(maxSide=min(235, before["maxSide"]), mean=min(73, before["mean"]),
                  maxFinalSpeed=before["maxFinalSpeed"], overshoot=before["overshoot"],
                  worst=before["worst"], drift=before["drift"])
    why = [key for key, limit in limits.items() if after[key] > limit]
    for key in ["reach", "slow"]:
        if after[key] != after["n"]:
            why.append(key)
    if after["short"] < before["short"]:
        why.append("short")
    return why


def collect(name, folder, codes, rates, coeffs, *, telemetry=False):
    poses = np.memmap(folder/"poses.bin", mode="r", dtype="<f4").reshape(-1, 9)
    origins = np.memmap(folder/"origins.bin", mode="r", dtype="<f4").reshape(-1, 7)
    with (folder/"trials.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    keys = [(t["id"], int(t["hz"]), int(t["profile"]), round(float(t["friction"]), 3)) for t in rows]
    check(keys == list(itertools.product(HULLS, rates, codes, coeffs)), "Missing, duplicate or reordered cases")
    results, curves, references = [], [], {}
    pairs = {(tag, h, mu) for (tag, h, code, mu), row in zip(keys, rows)
             if code == CURRENT and float(row["maxZ"]) > .235}
    pos = org = 0
    for index, row in enumerate(rows):
        tag, h, code, mu = keys[index]
        n, m = 8*h+1, 8*h+h//4
        z, origin = poses[pos:pos+n], origins[org:org+m]
        check(len(origin) == m and np.isfinite(origin).all() and
              np.array_equal(origin[h//4-1:, [1, 3, 4, 5, 6]], z[:, :5]), "Pose vs origin mismatch")
        pos += n
        org += m
        t = measure(row, z, index)
        if telemetry:
            t.update(flags=int(row["flags"]), restartSec=float(row["restartSec"]) or None,
                     maxCommandMm=float(row["maxCommand"])*1000, maxForceN=float(row["force"]),
                     measuredStrokeMm=float(row["stroke"])*1000)
            check(0 <= t["maxCommandMm"] <= 55.001 and 0 <= t["maxForceN"] <= 550.001,
                  "Command or force limit exceeded")
            check(t["flags"] in range(4), "Invalid warning flags")
        results.append(t)
        if tag == "30_A_3" and h == 360 and mu == .5:
            references[code] = origin.copy()
        if (tag, h, mu) in pairs:
            ticks = {round(j*h/20) for j in range(161)}
            ticks.add(int(abs(z[:, 6]).argmax()))
            for event in (.185, .400, .510):
                reached = np.flatnonzero(-z[:, 5] >= event)
                if len(reached):
                    ticks.add(int(reached[0]))
            if t["firstOverSec"] is not None:
                ticks.add(round(t["firstOverSec"]*h))
            for i in sorted(ticks):
                curves.append(dict(run=index, id=tag, hz=h, mu=mu, code=code, seconds=i/h, distance=-float(z[i, 5])*1000,
                                   z=float(z[i, 6])*1000, vx=float(z[i, 7])*1000, vz=float(z[i, 8])*1000))
    check(pos == len(poses) and org == len(origins), "Trailing samples")
    totals, by_hull = {}, {}
    for code in codes:
        group = [t for t in results if t["code"] == code]
        totals[code] = stats(group)
        by_hull[code] = {tag: stats([t for t in group if t["id"] == tag]) for tag in HULLS}
    report = dict(series=name, status="measured", runs=len(rows), samples=pos, units="mm, mm/s, s, Hz", totals=totals,
                  byHull=by_hull,
                  sha256={file: sha(folder/file) for file in ("hulls.json","trials.csv","origins.bin","poses.bin")})
    return report, references, results, curves


def audit(name, archive=ARCHIVE, write=True):
    folder = archive if name == "Before" else WORK / name
    codes, rates, coeffs = matrix(name, folder)
    report, references, results, curves = collect(name, folder, codes, rates, coeffs)
    totals = report["totals"]
    rejected = {c: failures(totals[CURRENT], totals[c]) for c in codes if c in OPTIONS}
    eligible = [c for c in rejected if not rejected[c]]
    selected = min(eligible, key=lambda c: (totals[c]["mean"], totals[c]["maxSide"])) if eligible else None
    report.update(failures=rejected, selected=selected)
    if name == "Before":
        source = read(SRC/"summary.json")["controls"]["30R"]
        for code, key in [(OLD, "old"), (CURRENT, "new")]:
            for k, val in source[key].items():
                if k not in ("code", "floor"):
                    check(abs(totals[code][k] - val) < 1e-6, "Archive mismatch: " + k)
        report["over235"] = [t for t in results if t["maxSide"] > 235]
        for label, group in (("oldStalls", [t for t in results if t["code"] == OLD and t["distance5"] < 500]),
                             ("oldOther", [t for t in results if t["code"] == OLD and t["distance5"] >= 500]),
                             ("currentDrift", report["over235"])):
            report[label] = dict(n=len(group), observed=sum(t["observedSec"] is not None for t in group),
                                 minVz=maxima(group, min), maxVz=maxima(group, max))
    else:
        report["settings"] = read(folder/"settings.json")
    if write:
        out = HERE / name
        save(out/"summary.json", report)
        write_csv(out/"runs.csv", results)
        if curves:
            write_csv(out/"outliers.csv", curves)
            if name == "Before":
                plot_pairs(out/"outliers.svg", curves)
        print(name, json.dumps(totals, indent=2), "failures", rejected, "selected", selected)
    return report, references


def maxima(group, func):
    return func((t["windowVzMax"] for t in group if t["windowVzMax"] is not None), default=None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", choices=("Before", "Main", "Holdout"))
    parser.add_argument("--archive", default=ARCHIVE, type=Path)
    args = parser.parse_args()
    audit(args.series, args.archive)
