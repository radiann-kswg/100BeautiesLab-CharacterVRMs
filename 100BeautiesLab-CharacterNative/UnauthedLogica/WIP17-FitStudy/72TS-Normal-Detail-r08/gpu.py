"""Blender OpenGL compute only. Pass a fresh work directory after --."""
from pathlib import Path
import json
import sys
import gpu

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"72TS-Sweep-Normal-r06"))
import gpu_check

work = Path(sys.argv[sys.argv.index("--")+1])
gpu.init()
device = gpu.platform.renderer_get()
if "RTX 5060 Ti" not in device:
    raise RuntimeError(device)
shader = gpu_check.make_shader()
gpu_check.check(shader)
result = gpu_check.run(shader,work,"4030",device)
report = json.loads((work/"checks.json").read_bytes())
if result["vrm"]!=report["vrm"] or result["keys"]!=359:
    raise ValueError("input mismatch")
through = sorted(report["joints"]["bore_pairs"]+report["joints"]["sockets"])
other, confirmed, cleared = {}, [], {}
for pair, times in result.pop("candidates").items():
    names = sorted(pair.split(" / "))
    if names in through and times==list(range(359)):
        confirmed.append(names)
    elif " / ".join(names) in report["joints"]["blade_to_shaft_mm"]:
        cleared[pair] = len(times)
    else:
        other[pair] = [len(times),times[:4]]
print("OTHER",other,flush=True)
if sorted(confirmed)!=through or other:
    raise ValueError("unexpected overlaps or missing pins")
result["bores_and_sockets_at_every_key"] = len(confirmed)
result["shaft_pairs_separated_by_projection"] = len(cleared)
result["shaft_box_overlaps_by_key_total"] = sum(cleared.values())
result["unresolved_pairs"] = 0
report["sweep"] = result
(work/"checks.json").write_text(json.dumps(report,indent=2)+"\n","utf8",newline="\n")
