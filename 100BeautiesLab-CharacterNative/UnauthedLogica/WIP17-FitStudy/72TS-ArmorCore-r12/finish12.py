"""One machine at a time. The plates and the elbows share a single time base."""
from rig import *
from fair import main as smooth
from publish import main as write
def make(folder):
    k=sys.argv[1]
    if ("--smooth" in sys.argv or not (D/"work"/(k+"-fair.json")).exists()) and not (D/k/"mounts.json").exists():
        s=folder/"curve"
        s.mkdir()
        smooth(s)
    write(folder)
if __name__=="__main__" and not (D/sys.argv[1]/"study.json").exists():execute(make)
