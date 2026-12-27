"""Check the published playback data and compare matched PhysX runs without a solver cache."""
from pathlib import Path
import csv, hashlib, json, math, statistics

root = Path(__file__).resolve().parent
def read(path):
    return json.loads((root/path).read_bytes())

def verify():
    unity = read("Unity/play.json")
    audit = read("support-check.json")["models"]
    bake = read("bake.json")
    assert len(unity["results"]) == 5 and unity["playMode"]
    page=(root/"index.html").read_text(encoding="utf8")
    gallery=json.loads(next(s for s in page.splitlines() if s.startswith("const list=")).split("=",1)[1].rstrip(";"))
    shots={f"7274IS{unit}-F{view}.png" for unit,views in gallery.items() for view in views}
    assert shots=={f.name for f in (root/"Unity").glob("*.png")}
    assert len(shots) == unity["screens"] == 108
    for test in unity["results"]:
        tag = test["model"]
        n = tag.removeprefix("7274IS")
        src = root/"Models"/tag/(tag+"-WIP.vrm")
        assert hashlib.sha256(src.read_bytes()).hexdigest() == test["sha"] == audit[n]["sha"] == bake[n]["trial"]
        assert test["ok"] and test["checks"] == 205 and test["rideChecks"] == 398
        assert audit[n]["returnKeyMax"] == 0
        if "after" in audit[n]:
            for v in audit[n]["after"].values():
                if isinstance(v,dict):
                    assert v["atRisk"] == 0
    rows = []
    samples = 0
    for folder in ["Steer","Approach","Support"]:
        with (root/folder/"scan.csv").open(encoding="utf-8-sig",newline="") as f:
            tests = list(csv.DictReader(f))
        a = read(folder+"/audit.json")
        assert len(tests) == a["runs"]
        assert sum(8*int(float(t["hz"]))+1 for t in tests) == a["samples"]
        samples += a["samples"]
        rows.extend(tests)
    assert len(rows) == 1644
    summary = {"runs":len(rows),"poses":samples}
    for n in ["11","273","280"]:
        guard=read(n+"-gpu.json")
        assert guard["after"]["sphere"][1]==guard["after"]["guard"][1]==0
        assert guard["normalMaxMm"]<0.001
        assert read(n+"-pairs.json")["sha"]==bake[n]["source"]
    for n,sign,old,new in read("selection.json"):
        def group(profile):
            g = {(t["id"], t["friction"], t["hz"]):t for t in rows
                 if t["id"].startswith(n+"_") and float(t["direction"]) == sign and float(t["profile"]) == profile}
            assert len(g) == 36
            return g
        def stats(g):
            def values(key):
                return [1000*float(t[key]) for t in g.values()]
            return dict(reached500=sum(sign*x>=500 for x in values("x")),
                minDistance=min(sign*x for x in values("x")),
                worstSide=max(values("maxZ8")),meanSide=statistics.mean(values("maxZ8")),
                peakOvershoot=max(0,max(values("peakX"))-1040),
                over=sum(x>1040 for x in values("peakX")),
                meanEndError=statistics.mean(math.hypot(x-sign*1040,z) for x,z in zip(values("x8"),values("z8"))),
                slowFinalSecond=sum(v<=30 for v in values("finalPeak")),
                residual=max(values("from5")),worstFloor=max(float(t["floor"]) for t in g.values()))
        a,b=group(old),group(new)
        assert a.keys()==b.keys()
        label=n+("F" if sign>0 else "R")
        summary[label]=dict(old=stats(a),new=stats(b),
            worseSide=sum(float(b[k]["maxZ8"])>float(a[k]["maxZ8"])+1e-5 for k in a))
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    verify()
