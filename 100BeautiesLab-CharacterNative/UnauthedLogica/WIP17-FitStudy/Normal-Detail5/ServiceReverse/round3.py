"""Round 3. Audit all three training grids, freeze one decision, then judge Holdout3."""
import argparse
import csv
import json
from collections import Counter

import evaluate as ev
import round2 as previous
from evaluate import CURRENT, HERE, SRC, WORK, check, read, sha, save, stats, write_csv

CACHE = WORK/"Round3"
OUT = HERE/"Round3"
LOCK = OUT/"selection.json"
PLAN = read(HERE/"round3.json")
CODES = tuple(PLAN["profiles"])
HYBRID = 556350305
TRAIN = ("R3Main","R3Extra","R3Known")
TEST = "Holdout3"
EVENTS = ("edgeSec","lastEdge","vetoSec","returnSec","quietSec")


def grid(name):
    spec = PLAN[name]
    return tuple(map(int, spec["rates"].split(","))), tuple(map(float, spec["coeffs"].split(",")))


def validate_plan():
    previous.validate_plan()
    check(CODES == tuple(range(636350305, 736350306, 20000000)), "Unexpected Round3 controls")
    for name, prior in zip(TRAIN, (*previous.TRAIN, previous.TEST)):
        check(grid(name) == previous.grid(prior), "Changed training conditions in "+name)
    for axis, count in enumerate((9,4)):
        reserved = grid(TEST)[axis]
        used = {v for n in TRAIN for v in grid(n)[axis]}
        check(len(reserved) == len(set(reserved)) == count and used.isdisjoint(reserved),
              "Repeated Holdout3 rate or friction")
    check(all(220 <= h <= 520 and h%4 == 0 for h in grid(TEST)[0]), "Incomplete settling interval")
    check(all(.425 <= m <= .575 and m == round(m,3) for m in grid(TEST)[1]), "Invalid friction")


def expected(name, choice=None):
    validate_plan()
    check(name in (*TRAIN, TEST), "Unknown series")
    if name == TEST:
        check(choice in CODES, "Need one frozen profile")
    codes = (CURRENT, HYBRID) + ((choice,) if name == TEST else CODES)
    folder = CACHE/name
    cfg = read(folder/"settings.json")
    check(cfg["codes"] == ",".join(map(str,codes)) and
          all(cfg[k] == PLAN[name][k] for k in ("rates","coeffs")), "Wrong matrix")
    project = CACHE/"Project"
    physics = "ProjectSettings/DynamicsManager.asset"
    paths = dict(base=SRC/"ServiceDrive.cs", controller=HERE/"Round3Control.cs",
                 hybrid=HERE/"Round2Control.cs", harness=project/"Assets/ServiceDrive.cs",
                 plan=HERE/"round3.json", physics=WORK.parent/"contact5/Project"/physics)
    for key, path in paths.items():
        check(cfg[key].lower() == sha(path), "Changed "+key)
    for copy, key in ((project/physics,"physics"), (project/"Assets/Round2Control.cs","hybrid"),
                      (project/"Assets/Round3Control.cs","controller")):
        check(sha(copy) == cfg[key].lower(), "Stale "+key)
    if name == TEST:
        check(cfg["selection"].lower() == sha(LOCK) == (folder/"started.lock").read_text().lower(),
              "Holdout3 does not match the pre-launch selection")
    return codes, {k:cfg[k] for k in paths}


def measure_batch(name, choice=None):
    codes, build = expected(name, choice)
    folder = CACHE/name
    ev.check_trial(folder)
    report, refs, rows, curves = ev.collect(name, folder, codes, *grid(name), telemetry=True)
    with (folder/"trials.csv").open(encoding="utf-8-sig") as stream:
        for row, raw in zip(rows, csv.DictReader(stream), strict=True):
            row.update({key:float(raw[key]) or None for key in EVENTS})
            check(all(row[k] is None or 0 < row[k] <= 8 for k in EVENTS), "Invalid event")
            check((row["edgeSec"] or 0) <= (row["lastEdge"] or 0) and
                  bool(row["edgeSec"]) == bool(row["lastEdge"]), "Invalid edge interval")
            check(not (row["restartSec"] and row["vetoSec"]), "Conflicting restart")
            if row["code"] in (CURRENT, HYBRID):
                check(not any(row[k] for k in EVENTS), "Intervention on a reference")
    totals = report["totals"]
    comparisons, controls = {}, {}
    for c in codes:
        group = [row for row in rows if row["code"] == c]
        events = Counter(k for row in group for k in (*EVENTS, "restartSec") if row[k])
        controls[c] = dict(events=dict(events), **{
            key:max(t[key] for t in group) for key in ("maxCommandMm","maxForceN","measuredStrokeMm")})
        if c != CURRENT:
            comparisons[c] = previous.compare(totals[CURRENT], totals[c])
            if name == TEST:
                del comparisons[c]["trainingFailures"]
    report.update(build=build, controls=controls, comparisons=comparisons)
    return report, refs, rows, curves


def publish(data):
    report, _, rows, curves = data
    output = OUT/report["series"]
    save(output/"summary.json", report)
    write_csv(output/"runs.csv", rows)
    if curves:
        write_csv(output/"outliers.csv", curves)


def choose(reports, pooled):
    # Same per-grid gates and ranking as Round2. No cross-grid compensation.
    why = {c:{n:reports[n]["comparisons"][c]["trainingFailures"] for n in TRAIN} for c in CODES}
    eligible = [c for c in CODES if not any(why[c].values())]
    def rank(c):
        total = pooled[c]
        return (-total["reach"], total["mean"], total["maxSide"], c)
    return dict(choice=min(eligible or CODES, key=rank), trainingPass=bool(eligible),
                eligible=eligible, failures=why, pooled=pooled)


def training():
    batches = {name:measure_batch(name) for name in TRAIN}
    reports = {name:data[0] for name,data in batches.items()}
    build = reports[TRAIN[0]]["build"]
    check(all(rep["build"] == build for rep in reports.values()), "Training builds differ")
    pooled = {c:stats([t for _,_,rows,_ in batches.values() for t in rows if t["code"] == c])
              for c in (CURRENT, HYBRID, *CODES)}
    decision = choose(reports, pooled)
    decision.update(build=build, inputs={n:rep["sha256"] for n,rep in reports.items()})
    return decision, batches


def verify_lock(decision):
    check(LOCK.exists() and read(LOCK) == json.loads(json.dumps(decision)), "Training lock mismatch")


def lock_choice():
    if not LOCK.exists():
        check(not (CACHE/TEST).exists(), "Existing Holdout3 without training lock")
    decision, batches = training()
    if not LOCK.exists():
        OUT.mkdir(exist_ok=True)
        with LOCK.open("x", encoding="utf8") as f:
            json.dump(decision, f, indent=2, allow_nan=False)
            f.write("\n")
    verify_lock(decision)
    for data in batches.values():
        publish(data)
    print("Locked",decision["choice"],"training pass",decision["trainingPass"])
    for c in CODES:
        print(c, decision["pooled"][c], decision["failures"][c])


def verdict(decision, comparison):
    return dict(choice=decision["choice"], trainingPass=decision["trainingPass"],
                holdout3RelativePass=comparison["relativePass"],
                holdout3RelativeFailures=comparison["relativeFailures"],
                holdout3AbsolutePass=comparison["absolutePass"],
                holdout3AbsoluteTargets=comparison["absoluteTargets"],
                accepted=decision["trainingPass"] and comparison["relativePass"])


def assess(write=False):
    decision, batches = training()
    verify_lock(decision)
    code = decision["choice"]
    test = measure_batch(TEST, code)
    report = test[0]
    check(decision["build"] == report["build"], "Holdout3 build differs")
    result = verdict(decision, report["comparisons"][code])
    result.update(selectionSha=sha(LOCK), holdout3Sha=report["sha256"],
                  current=report["totals"][CURRENT], hybrid=report["totals"][HYBRID],
                  candidate=report["totals"][code])
    if write:
        publish(test)
        save(OUT/"summary.json", result)
        print(json.dumps(result, indent=2))
    return result, batches[TRAIN[0]][1][code]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("select","verify","assess"))
    action = parser.parse_args().action
    if action == "select":
        lock_choice()
    elif action == "verify":
        verify_lock(training()[0])
    else:
        assess(write=True)
