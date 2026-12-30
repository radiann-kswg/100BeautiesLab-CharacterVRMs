"""Run short serial searches on the shared workstation."""
from rig import *
import seek,elbow
for k in sys.argv[1:] or ["4030","4052"]:
    if (D/"work"/(k+"-routes.json")).exists():continue
    if not (D/"work"/(k+"-direct.npz")).exists():
        sys.argv=["seek.py",k]
        execute(seek.main)
    sys.argv=["elbow.py",k,"0"]
    execute(elbow.main)
