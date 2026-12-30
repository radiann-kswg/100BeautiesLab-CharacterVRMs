"""Rebuild the tested elbow paths or search for new ones in a separate folder."""
from pathlib import Path
import sys, json
import numpy as np
here=Path(__file__).resolve().parent
old=here.parent/"72TS-ArmorCore-r12"
sys.path.insert(0,str(old))
from rig import Model, verify, host, require, digest, norm, unit, Rotation
from tubes import hinge

def plan(k,work):
    work.mkdir(parents=True,exist_ok=True)
    assert (here.parents[3]/".cache/72TS-r07-split-1432/gpu-busy").is_dir()
    assert not (work/"revised.json").exists()
    m=Model(k)
    m.prepare(work)
    (work/"mounts.json").write_bytes((old/k/"mounts.json").read_bytes())
    assert not (work/"retry").exists() and not (work/"refined.json").exists()
    host.blender(here/"solve_gpu.py",work)
    (work/"retry").touch()
    host.blender(here/"solve_gpu.py",work)

if __name__=="__main__":
    k=sys.argv[1]
    assert k in ("4030","4052")
    plan(k,Path(sys.argv[2]).resolve())
