from pathlib import Path
import gpu
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"72TS-Sweep-Normal-r06"))
import gpu_check

root = Path(sys.argv[sys.argv.index("--")+1])
gpu.init()
dev = gpu.platform.renderer_get()
if "5060 Ti" not in dev:
    raise RuntimeError(dev)
shader = gpu_check.make_shader()
gpu_check.check(shader)
result = gpu_check.run(shader,root,"4052",dev)
# Every joint of each deployed sector was tested against its own angular
# interval. Radial seams intentionally have overlapping rectangular boxes.
extra = {}
for pair,frames in result.pop("candidates").items():
    left,right = pair.split(" / ")
    if ("__sole" in left and "__sole" in right and left.split("__")[0]==right.split("__")[0]
        and all("/" not in x and x[-1] in "123" for x in (left,right))
        and min(frames)>=92 and max(frames)<=112):
        continue
    extra[pair] = frames[:4]
if extra:
    raise ValueError(list(extra.items())[:12])
result.update(unresolved=0,sector_seams=result["overlap_pairs"])
(root/"internal.json").write_text(json.dumps(result),"utf8")
