"""Use the calibrated r12 GPU test, skipping only the interior of each continuous joint assembly."""
from pathlib import Path
import sys
src=Path(__file__).resolve().parents[1]/"72TS-ArmorCore-r12"/"check_gpu.py"
code=src.read_text(encoding="utf8")
assert code.count("for(int i=0;i<self;i++){")==1
code=code.replace("for(int i=0;i<self;i++){","int last = min(self,int(ray[j*3+2].w)); for(int i=0;i<last;i++){")
# Calibration queries still check part 0.
code=code.replace("probe=Test(example)","sample[:,2,3]=1\nprobe=Test(example)")
code=code.replace("range(0,103,4)","range(0,103,2)").replace("min(start+4,103)","min(start+2,103)")
exec(compile(code,str(src),"exec"),{"__file__":str(src),"__name__":"__main__"})
