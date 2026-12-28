"""No Unity, no changes to locks, trials, or model files."""
import csv
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, MagicMock

import evaluate as ev
import round2
import round3 as phase


class Round3Tests(unittest.TestCase):
    def test_series(self):
        phase.validate_plan()
        for name, n in zip((*phase.TRAIN,phase.TEST), (816,576,576,216)):
            h, mu = phase.grid(name)
            size = 3 if name == phase.TEST else len(phase.CODES)+2
            self.assertEqual(2*size*len(h)*len(mu), n)
        for key, value in (("rates","220"), ("coeffs","0.435")):
            grid = phase.PLAN[phase.TEST]
            changed = value+","+grid[key].split(",",1)[1]
            with patch.dict(grid,{key:changed}), self.assertRaises(ValueError):
                phase.validate_plan()

    def test_prepared(self):
        _, first = phase.expected(phase.TRAIN[0])
        for name in phase.TRAIN:
            codes, build = phase.expected(name)
            self.assertEqual(codes,(ev.CURRENT, phase.HYBRID, *phase.CODES))
            self.assertEqual(build,first)
            self.assertEqual(ev.sha(phase.CACHE/name/"hulls.json"),ev.sha(ev.SRC/"Calibrate/hulls.json"))
        with self.assertRaises(ValueError):
            phase.expected(phase.TEST)
        harness = (phase.CACHE/"Project/Assets/ServiceDrive.cs").read_text(encoding="utf8")
        self.assertIn("force=Vector3.ClampMagnitude(force,550);", harness)
        self.assertIn("reverseGuard.Apply(requested, t, beginX-system.x, system.z-beginZ, slow, "
                      "b.rotation, measured, Offset(), setpoint)",harness)
        self.assertIn("reverseGuard.VetoSec,reverseGuard.ReturnSec,reverseGuard.QuietSec", harness)

    def test_archive_comparisons(self):
        for name in (*round2.TRAIN,round2.TEST):
            rep = ev.read(round2.OUT/name/"summary.json")
            old, new = (rep["totals"][str(c)] for c in (ev.CURRENT,phase.HYBRID))
            cmp = round2.compare(old, new)
            if name == round2.TEST:
                del cmp["trainingFailures"]
                self.assertEqual(cmp["relativeFailures"],["short","maxFinalSpeed","worst"])
                self.assertFalse(phase.verdict(dict(choice=phase.CODES[0],trainingPass=True),cmp)["accepted"])
            self.assertEqual(cmp, rep["comparisons"][str(phase.HYBRID)])

    def test_pairs(self):
        with (phase.OUT/"paired.csv").open(encoding="utf8") as fp:
            pairs = list(csv.DictReader(fp))
        with (phase.OUT/"stalls.csv").open(encoding="utf8") as fp:
            stalled = list(csv.DictReader(fp))
        self.assertEqual(len({(t["series"],t["id"],t["hz"],t["mu"]) for t in pairs}),144)
        self.assertEqual(sum(bool(t["worse"]) for t in pairs),86)
        self.assertEqual(len(stalled),50)
        self.assertTrue(all(t["ridgeLowSec"] and float(t["furthest"]) < 500 for t in stalled))
        t, = [t for t in pairs if t["stall"] == "True"]
        self.assertTrue(float(t["leadSec"]) < float(t["restartSec"]) < float(t["reverseSec"]))

    def test_one_failed_grid_cannot_be_pooled_away(self):
        pooled = {c:dict(reach=246,mean=i,maxSide=190) for i,c in enumerate(phase.CODES)}
        for name in phase.TRAIN:
            reports = {n:dict(comparisons={c:dict(trainingFailures=[]) for c in phase.CODES})
                       for n in phase.TRAIN}
            reports[name]["comparisons"][phase.CODES[0]]["trainingFailures"] = ["mean"]
            winner = phase.choose(reports,pooled)
            self.assertEqual(winner["choice"],phase.CODES[1])
            for c in phase.CODES:
                reports[name]["comparisons"][c]["trainingFailures"] = ["short"]
            rejected = phase.choose(reports,pooled)
            self.assertFalse(rejected["trainingPass"])
            ref = ev.read(round2.OUT/"summary.json")["current"]
            self.assertFalse(phase.verdict(rejected,round2.compare(ref,ref))["accepted"])

    def test_gates(self):
        ref = dict(n=72,reach=72,short=600,slow=72,maxSide=235,mean=73,
                   maxFinalSpeed=30,overshoot=65,worst=290,drift=4)
        self.assertEqual(ev.failures(ref,ref),[])
        for key in ("reach","short","slow","maxSide","mean","maxFinalSpeed","overshoot","worst","drift"):
            changed = dict(ref)
            changed[key] += -1 if key in ("reach","short","slow") else .00001
            verdict = round2.compare(ref,changed)
            self.assertIn(key, verdict["trainingFailures"])
            self.assertEqual(verdict["relativeFailures"],[key])
        missed = dict(ref,reach=71,maxSide=236,mean=74)
        result = phase.verdict(dict(choice=phase.CODES[0],trainingPass=True),round2.compare(missed,missed))
        self.assertTrue(result["accepted"])
        self.assertFalse(result["holdout3AbsolutePass"])

    def test_reselection(self):
        lock = MagicMock()
        lock.exists.return_value = True
        decision = dict(choice=phase.CODES[0],inputs={"R3Known":"fixed"})
        with patch.object(phase,"LOCK",lock),patch.object(phase,"read",return_value=decision):
            phase.verify_lock(decision)
            for field in (dict(choice=phase.CODES[1]), dict(inputs={"R3Known":"changed"})):
                with self.assertRaises(ValueError):
                    phase.verify_lock(dict(decision,**field))
        lock.exists.return_value = False
        with patch.object(phase,"LOCK",lock),patch.object(phase,"CACHE",MagicMock()):
            with self.assertRaisesRegex(ValueError,"Existing Holdout3"):
                phase.lock_choice()

    def test_pipeline_on_temporary_fixtures(self):
        # Only replace the expensive physics inputs. Keep the real comparisons,
        # aggregation, lock, manifest checks, and reference selection.
        import shutil
        with TemporaryDirectory(dir=phase.CACHE) as temp, redirect_stdout(StringIO()):
            cache, out = Path(temp)/"raw", Path(temp)/"reports"
            for rel in ("Assets/ServiceDrive.cs","Assets/Round2Control.cs","Assets/Round3Control.cs",
                        "ProjectSettings/DynamicsManager.asset"):
                dest = cache/"Project"/rel
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(phase.CACHE/"Project"/rel, dest)
            settings = ev.read(phase.CACHE/phase.TRAIN[0]/"settings.json")
            def fixture(name, codes):
                d = cache/name
                d.mkdir()
                spec = dict(settings, **phase.PLAN[name])
                spec["codes"] = ",".join(map(str,codes))
                if name == phase.TEST:
                    spec["selection"] = phase.sha(phase.LOCK)
                    (d/"started.lock").write_text(spec["selection"])
                ev.save(d/"settings.json", spec)
                ev.write_csv(d/"trials.csv", [dict.fromkeys(phase.EVENTS,0) for _ in codes])

            def collect(name, folder, codes, *args, **kwargs):
                rows = [dict(code=c,distance5=900,maxSide=200,error=60,finalPeak=18,
                             overshoot=0,drift=1,firedSec=None,restartSec=None,maxCommandMm=55,
                             maxForceN=500,measuredStrokeMm=55.4) for c in codes]
                totals = {t["code"]:ev.stats([t]) for t in rows}
                return dict(series=name,totals=totals,sha256={"trials":ev.sha(folder/"trials.csv")}), {
                    c:(name,c) for c in codes}, rows, []

            with patch.multiple(phase,CACHE=cache,OUT=out,LOCK=out/"selection.json"), \
                    patch.object(ev,"check_trial"), patch.object(ev,"collect",side_effect=collect):
                refs = (ev.CURRENT,phase.HYBRID)
                for n in phase.TRAIN:
                    fixture(n, (*refs,*phase.CODES))
                phase.lock_choice()
                choice = ev.read(phase.LOCK)["choice"]
                self.assertEqual(choice,phase.CODES[0])
                fixture(phase.TEST, (*refs,choice))
                decision, playback = phase.assess(write=True)
                self.assertTrue(decision["accepted"])
                self.assertEqual(playback,(phase.TRAIN[0],choice))
                self.assertEqual(decision,ev.read(out/"summary.json"))
                (cache/phase.TEST/"started.lock").write_text("different")
                with self.assertRaisesRegex(ValueError,"pre-launch selection"):
                    phase.assess()


if __name__ == "__main__":
    unittest.main()
