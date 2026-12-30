"""Extra closeups use temporary index masks on the exact armed 4060 feed VRM."""
from pathlib import Path
import sys,json,csv
here=Path(__file__).resolve().parent
src=Path(sys.argv[1])
assert src.name=="view"
feed=src.parent/"feed/inputs.json"
assert (src/"inputs.json").read_bytes()==(feed if feed.exists() else here/"feed/inputs.json").read_bytes()
info,=json.loads((src/"inputs.json").read_bytes())["items"]
frames=[0,120,150,151,152,202,300,449,450,600]
with (src/"4060.csv").open() as fp:
    rows=list(csv.DictReader(fp))
assert [(int(r['frame']),int(r['ball'])) for r in rows]==[(i,b) for b in [1,0] for i in frames]
assert all(0<=float(r[key])<.01 for r in rows for key in ("maxMM","maxDeg"))
for name in ("section","roller"):
    for i in frames:
        assert (src/f"4060-{i:03d}-{name}.png").is_file()
    for a,b in ((151,449),(150,450),(0,600)):
        assert (src/f"4060-{a:03d}-{name}.png").read_bytes()==(src/f"4060-{b:03d}-{name}.png").read_bytes()
report=dict(sha=info["sha"],frames=frames,captures=len(rows),
    position_mm=max(float(r["maxMM"]) for r in rows),rotation_deg=max(float(r["maxDeg"]) for r in rows))
print(report)
(src/"results.json").write_text(json.dumps({"4060":report},indent=2)+"\n",encoding="utf8",newline="\n")
