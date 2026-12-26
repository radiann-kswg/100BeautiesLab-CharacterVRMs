"""Blender BVH check of staged VRMs, using the shared motion test."""
from pathlib import Path
import runpy,sys

u = Path(__file__).resolve().parents[4]
src = u/'Tools/region_pairs.py'
for unit in sys.argv[sys.argv.index('--')+1:] or ['89','189']:
    d=u.parents[1]/'.cache/wip17/detail27/ports'/('7274IS'+unit)
    sys.argv=[str(src),'--',str(next(d.glob('*.vrm'))),str(d/'pairs.json')]
    runpy.run_path(str(src))
