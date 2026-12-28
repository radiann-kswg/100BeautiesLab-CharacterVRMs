"""Round 2 selection is locked before Holdout2. No Unity launch here."""
import argparse
import json
from evaluate import (HERE, WORK, SRC, CURRENT, OLD, OPTIONS, EXTRA, RATES, check, check_trial,
                      collect, failures, read, save, sha, stats, write_csv)

CACHE = WORK/"Round2"
OUT = HERE/"Round2"
LOCK = OUT/"selection.json"
PLAN = read(HERE/"round2.json")
CODES = tuple(PLAN["profiles"])
TRAIN = ("TuneMain", "TuneExtra")
TEST = "Holdout2"
IDENTITY = ("base", "controller", "harness", "physics", "plan")


def grid(name):
    spec = PLAN[name]
    return tuple(map(int, spec["rates"].split(","))), tuple(map(float, spec["coeffs"].split(",")))


def validate_plan():
    check(CODES == tuple(range(416350305, 556350306, 20000000)), "Unexpected controls")
    check(not set(CODES).intersection((OLD, CURRENT, *OPTIONS)), "Duplicate profile")
    check(grid(TRAIN[0]) == (RATES, (.45, .5, .55)), "Main mismatch")
    check(grid(TRAIN[1]) == (EXTRA, (.425, .475, .525, .575)), "Holdout mismatch")
    for axis in (0, 1):
        test = grid(TEST)[axis]
        check(len(test) == len(set(test)) and test and not set(test).intersection(
            grid(TRAIN[0])[axis] + grid(TRAIN[1])[axis]), "Repeated Holdout2 condition")
    check(all(h > 0 and h%4 == 0 for h in grid(TEST)[0]), "Need full 0.25 s settling")


def expected(name, choice=None):
    validate_plan()
    if name == TEST:
        check(choice in CODES, "Holdout2 requires a locked candidate")
    codes = (OLD, CURRENT) + ((choice,) if name == TEST else CODES)
    d = CACHE/name
    cfg = read(d/"settings.json")
    check(cfg["codes"] == ",".join(map(str, codes)) and
          all(cfg[k] == PLAN[name][k] for k in ("rates","coeffs")), "Wrong matrix")
    paths = dict(base=SRC/"ServiceDrive.cs", controller=HERE/"Round2Control.cs",
                 harness=CACHE/"Project/Assets/ServiceDrive.cs", plan=HERE/"round2.json",
                 physics=HERE.parents[4]/".cache/contact5/Project/ProjectSettings/DynamicsManager.asset")
    for key, path in paths.items():
        check(cfg[key].lower() == sha(path), "Changed " + key)
    check(sha(CACHE/"Project/Assets/Round2Control.cs") == cfg["controller"].lower(), "Stale script")
    if name == TEST:
        check(cfg["selection"].lower() == sha(LOCK), "Selection changed after Holdout2")
    return codes, cfg


def compare(before, after):
    check(before["n"] == after["n"], "Not paired")
    relative = [k for k in ("reach", "short", "slow") if after[k] < before[k]]
    relative += [k for k in ("maxSide", "mean", "maxFinalSpeed", "overshoot", "worst", "drift")
                 if after[k] > before[k]]
    targets = dict(reach=after["reach"] == after["n"], maxSide=after["maxSide"] <= 235,
                   mean=after["mean"] <= 73)
    return dict(relativePass=not relative, relativeFailures=relative,
                absolutePass=all(targets.values()), absoluteTargets=targets,
                trainingFailures=failures(before, after))


def measure_batch(name, choice=None, write=False):
    codes, cfg = expected(name, choice)
    folder = CACHE/name
    check_trial(folder)
    report, refs, rows, curves = collect(name, folder, codes, *grid(name), telemetry=True)
    totals = report["totals"]
    comparisons = {c: compare(totals[CURRENT], totals[c]) for c in codes[2:]}
    if name == TEST:
        del comparisons[choice]["trainingFailures"]
    report.update(settings=cfg, comparisons=comparisons, controls={})
    for c in codes:
        group = [t for t in rows if t["code"] == c]
        report["controls"][c] = dict(early=sum(bool(t["flags"] & 1) for t in group),
                                     outside=sum(bool(t["flags"] & 2) for t in group),
                                     restarted=sum(t["restartSec"] is not None for t in group),
                                     maxCommandMm=max(t["maxCommandMm"] for t in group),
                                     maxForceN=max(t["maxForceN"] for t in group),
                                     measuredStrokeMm=max(t["measuredStrokeMm"] for t in group))
    if write:
        save(OUT/name/"summary.json", report)
        write_csv(OUT/name/"runs.csv", rows)
        if curves:
            write_csv(OUT/name/"outliers.csv", curves)
    return report, refs, rows


def choose(reports, pooled):
    # No compensation across groups. The diagnostic winner never qualifies for recording.
    why = {c: {n: reports[n]["comparisons"][c]["trainingFailures"] for n in TRAIN} for c in CODES}
    eligible = [c for c in CODES if not any(why[c].values())]

    def rank(code):
        total = pooled[code]
        return (-total["reach"], total["mean"], total["maxSide"], code)

    choice = min(eligible or CODES, key=rank)
    return dict(choice=choice, trainingPass=bool(eligible), eligible=eligible, failures=why, pooled=pooled)


def training(write=False):
    reports, rows = {}, []
    for name in TRAIN:
        report, refs, samples = measure_batch(name, write=write)
        reports[name] = report
        rows.extend(samples)
        if name == TRAIN[0]:
            main_refs = refs
    build = identity(reports[TRAIN[0]])
    check(build == identity(reports[TRAIN[1]]), "Training builds differ")
    pooled = {c: stats([t for t in rows if t["code"] == c]) for c in (OLD, CURRENT, *CODES)}
    decision = choose(reports, pooled)
    decision.update(build=build, inputs={n: reports[n]["sha256"] for n in TRAIN})
    return decision, main_refs


def identity(report):
    return {k: report["settings"][k] for k in IDENTITY}


def verify_lock(decision):
    check(LOCK.exists() and read(LOCK) == json.loads(json.dumps(decision)), "No matching training lock")


def lock_choice():
    if not LOCK.exists():
        check(not any((CACHE/TEST/p).exists() for p in ("trials.csv","origins.bin","poses.bin","settings.json")),
              "Existing Holdout2 without original lock")
    decision, _ = training(write=True)
    if not LOCK.exists():
        with LOCK.open("x", encoding="utf8") as f:
            json.dump(decision, f, indent=2, allow_nan=False)
            f.write("\n")
    verify_lock(decision)
    print("Locked", decision["choice"], "training pass", decision["trainingPass"])
    for c in CODES:
        print(c, decision["pooled"][c], decision["failures"][c])


def verdict(decision, comparison):
    return dict(choice=decision["choice"], trainingPass=decision["trainingPass"],
                holdout2RelativePass=comparison["relativePass"],
                holdout2RelativeFailures=comparison["relativeFailures"],
                holdout2AbsolutePass=comparison["absolutePass"],
                holdout2AbsoluteTargets=comparison["absoluteTargets"],
                accepted=decision["trainingPass"] and comparison["relativePass"])


def assess(write=False):
    decision, refs = training()
    verify_lock(decision)
    code = decision["choice"]
    report, _, _ = measure_batch(TEST, code, write=write)
    check(decision["build"] == identity(report), "Holdout2 build differs")
    result = verdict(decision, report["comparisons"][code])
    result.update(selectionSha=sha(LOCK), holdout2Sha=report["sha256"],
                  current=report["totals"][CURRENT], candidate=report["totals"][code])
    if write:
        save(OUT/"summary.json", result)
        print(json.dumps(result, indent=2))
    return result, refs[code]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("select", "assess"))
    if parser.parse_args().action == "select":
        lock_choice()
    else:
        assess(write=True)
