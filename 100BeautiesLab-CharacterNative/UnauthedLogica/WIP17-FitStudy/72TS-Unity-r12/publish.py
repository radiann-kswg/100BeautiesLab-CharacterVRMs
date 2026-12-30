"""Keep only verified captures and numeric measurements from one Play Mode run."""
import hashlib
import json
import struct
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
log = Path(sys.argv[1]).resolve()
folder = log.parent
lines = [v.strip() for v in log.read_text(encoding="utf8", errors="replace").splitlines()
         if v.startswith("TSJoin12 ")]
assert lines[-1] == "TSJoin12 COMPLETE 2"
assert any("6000.7.0f1 NVIDIA" in v and "Direct3D11" in v for v in lines)
summary = json.loads((folder/"results.json").read_bytes())
inputs = json.loads((folder/"inputs.json").read_bytes())["items"]
assert set(summary) == {"4030", "4052"}
assert len(inputs) == 4
digest = lambda data: hashlib.sha256(data).hexdigest()
for rec in inputs:
    assert digest((here.parent/rec["file"]).read_bytes()) == rec["sha"]
    assert digest((here/"TSJoin12Player.cs.txt").read_bytes()) == rec["player"]
    assert rec["id"].endswith("N") == ("NormalVRM-r12" in rec["file"])
files = ["inputs.json", "results.json"]
for k, result in summary.items():
    assert result["normalSamples"] == 905
    files += [k+".csv", k+"-normal-edges.csv"]
    frames = sorted(folder.glob(k+"-*.png"))
    assert len(frames) == result["captures"] == 43
    assert all(x.stat().st_mtime_ns >= (folder/"inputs.json").stat().st_mtime_ns for x in frames)
    files.extend(x.name for x in frames)

verified = {}
for name in files:
    data = (folder/name).read_bytes()
    if name.endswith(".png"):
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", data[16:24]) == (1680, 1260)
        assert data.endswith(b"IEND\xaeB\x60\x82")
    else:
        data = data.replace(b"\r\n", b"\n")
    assert not (here/name).exists() or (here/name).read_bytes() == data
    verified[name] = digest(data)

manifest = dict(log=lines, recorded=verified)
metadata = (json.dumps(manifest, indent=2, ensure_ascii=False)+"\n").encode()
manifest_file = here / "delivery.json"
assert not manifest_file.exists() or manifest_file.read_bytes() == metadata
for name in files:
    target = here/name
    if not target.exists():
        raw = (folder/name).read_bytes()
        target.write_bytes(raw if name.endswith(".png") else raw.replace(b"\r\n", b"\n"))
    assert digest(target.read_bytes()) == verified[name]
if not manifest_file.exists():
    manifest_file.write_bytes(metadata)
print(len(files), "verified files")
