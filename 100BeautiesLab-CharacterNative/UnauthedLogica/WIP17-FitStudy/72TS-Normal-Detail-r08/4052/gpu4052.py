"""Run the 4052-only internal sweep on the shared OpenGL compute shader."""
import json
import sys
from pathlib import Path

import gpu

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"72TS-Sweep-Normal-r06"))
import gpu_check

work = Path(sys.argv[sys.argv.index("--")+1])
gpu.init()
device = gpu.platform.renderer_get()
if "RTX 5060 Ti" not in device:
    raise RuntimeError(device)
shader = gpu_check.make_shader()
gpu_check.check(shader)
result = gpu_check.run(shader,work,"4052",device)
report = json.loads((work/"checks.json").read_bytes())
if result["vrm"]!=report["readback"]["vrm"] or result["keys"]!=359 or result["interior"]!=951:
    raise ValueError("input mismatch")
if result["overlap_pairs"]:
    raise ValueError(list(result["candidates"].items())[:2])
report["sweep"] = result
(work/"checks.json").write_text(json.dumps(report,indent=2)+"\n","utf8",newline="\n")
