"""Read-only regression tests and decision boundary checks. No editor or export."""
import csv
import json
import unittest
from unittest.mock import patch

import evaluate as ev
import round2 as r2


class Round2Tests(unittest.TestCase):
    def test_archived_trials(self):
        for name in ("Main","Holdout"):
            measured, _ = ev.audit(name, write=False)
            self.assertEqual(json.loads(json.dumps(measured)), ev.read(ev.HERE/name/"summary.json"))
            self.assertIsNone(measured["selected"])
            self.assertTrue(all(measured["failures"].values()))

    def test_warnings(self):
        with (r2.OUT/"warnings.csv").open(encoding="utf8") as stream:
            data = list(csv.DictReader(stream))
        self.assertEqual(len(data), 726)
        misses = [row for row in data if row["reached"] == "False"]
        self.assertEqual(len(misses), 102)
        self.assertTrue(all(row["flag"] for row in misses))
        self.assertEqual(sum(t["crossedBy5"] == "True" for t in misses), 9)
        self.assertEqual(sum(bool(t["lowSpeedSec"]) for t in misses), 100)
        slow = [t for t in data if t["lowSpeedSec"]]
        self.assertEqual(len(slow), 123)
        self.assertTrue(all(t["flag"] and float(t["leadSec"]) > 0 for t in slow))
        self.assertEqual(sum(t["reached"] == "True" and bool(t["flag"]) for t in data), 102)

    def test_plan(self):
        r2.validate_plan()
        for n, size in zip((*r2.TRAIN, r2.TEST), (102, 72, 72)):
            hz, mu = r2.grid(n)
            self.assertEqual(2*len(hz)*len(mu), size)
        bad = dict(r2.PLAN, Holdout2={"rates":"228,308","coeffs":"0.445"})
        with patch.object(r2, "PLAN", bad), self.assertRaises(ValueError):
            r2.validate_plan()

    def test_relative_and_absolute(self):
        # Change one metric at a time in memory. The previous holdout misses all three targets.
        ref = ev.read(ev.HERE/"Holdout/summary.json")["totals"][str(ev.CURRENT)]
        decision = dict(choice=r2.CODES[0], trainingPass=True)
        comp = r2.compare(ref, ref)
        self.assertTrue(comp["relativePass"])
        self.assertFalse(any(comp["absoluteTargets"].values()))
        self.assertTrue(r2.verdict(decision, comp)["accepted"])
        self.assertFalse(r2.verdict(dict(decision, trainingPass=False), comp)["accepted"])
        for k in ("reach","short","slow","maxSide","mean","maxFinalSpeed","overshoot","worst","drift"):
            delta = -1 if k in ("reach","short","slow") else 1
            comp = r2.compare(ref, {**ref, k:ref[k]+delta})
            self.assertEqual(comp["relativeFailures"], [k])
            self.assertFalse(r2.verdict(decision, comp)["accepted"])
        edge = dict(ref, reach=ref["n"], maxSide=235., mean=73.)
        self.assertTrue(r2.compare(ref, edge)["absolutePass"])
        self.assertFalse(r2.compare(ref, dict(edge, mean=73.000001))["absolutePass"])
        self.assertFalse(r2.compare(ref, dict(edge, maxSide=235.000001))["absolutePass"])
        self.assertTrue(r2.compare(ref, dict(edge, overshoot=ref["overshoot"]+1))["absolutePass"])
        self.assertFalse(r2.compare(ref, dict(edge, overshoot=ref["overshoot"]+1))["relativePass"])

    def test_selection(self):
        pooled = {c:dict(reach=174, mean=50+i, maxSide=180) for i,c in enumerate(r2.CODES)}
        reports = {name:dict(comparisons={c:dict(trainingFailures=["mean"]) for c in r2.CODES})
                   for name in r2.TRAIN}
        diagnostic = r2.choose(reports, pooled)
        self.assertFalse(diagnostic["trainingPass"])
        self.assertEqual(diagnostic["choice"], r2.CODES[0])
        reports["TuneMain"]["comparisons"][r2.CODES[0]]["trainingFailures"] = []
        for name in r2.TRAIN:
            reports[name]["comparisons"][r2.CODES[1]]["trainingFailures"] = []
        locked = r2.choose(reports, pooled)
        self.assertEqual(locked["eligible"], [r2.CODES[1]])
        self.assertEqual(locked["choice"], r2.CODES[1])
        with patch.object(r2, "LOCK") as lock, patch.object(r2, "read", return_value=json.loads(json.dumps(locked))):
            lock.exists.return_value = True
            r2.verify_lock(locked)
            with self.assertRaises(ValueError):
                r2.verify_lock(dict(locked, choice=r2.CODES[0]))

    def test_export_gate_uses_locked_profile(self):
        # Exercise the final gate with a first-round metric vector, entirely in memory.
        metrics = ev.read(ev.HERE/"Holdout/summary.json")["totals"][str(ev.CURRENT)]
        code = r2.CODES[0]
        build = dict.fromkeys(r2.IDENTITY, "same")
        holdout = dict(settings=build, totals={ev.CURRENT:metrics,code:metrics}, sha256={},
                       comparisons={code:r2.compare(metrics, metrics)})
        decision = dict(choice=code, build=build, trainingPass=True)
        with patch.object(r2, "training", return_value=(decision, {code:"reference"})), \
             patch.object(r2, "verify_lock") as verify, patch.object(r2, "sha", return_value="hash"), \
             patch.object(r2, "measure_batch", return_value=(holdout, {}, [])) as measure:
            result, ref = r2.assess()
            verify.assert_called_once_with(decision)
            measure.assert_called_once_with("Holdout2", code, write=False)
            self.assertTrue(result["accepted"])
            self.assertFalse(result["holdout2AbsolutePass"])
            self.assertEqual(ref, "reference")
            holdout["settings"] = dict(build, controller="changed")
            with self.assertRaises(ValueError):
                r2.assess()


if __name__ == "__main__":
    unittest.main()
