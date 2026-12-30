"""Collect reviewed frames, input versions and numeric evidence for one finished batch."""
import sys,json,hashlib,struct
from pathlib import Path

here=Path(__file__).resolve().parent
log=Path(sys.argv[1])
case=sys.argv[2]
assert case in ("feed","join","view","support")
folder=log.parent/case
candidate=log.parent/"reviewed-final"
candidate.mkdir(exist_ok=True)
dest=candidate/case
lines=[s for s in log.read_text(encoding="utf8",errors="replace").splitlines() if s.startswith(("TSJoin12 ","TSJoin14 "))]
assert "TSJoin14 COMPLETE "+case in lines and lines[-1]=="TSJoin14 DONE"
assert any("6000.7.0f1 NVIDIA" in l for l in lines)
results=json.loads((folder/"results.json").read_bytes())
inputs=json.loads((folder/"inputs.json").read_bytes())
def digest(b):
    return hashlib.sha256(b).hexdigest()
def sourcefile(rel, expected):
    path=here.parent/rel
    if rel.startswith("72TS4060-Armor-r12/") and (not path.is_file() or digest(path.read_bytes())!=expected):
        import os
        path=Path(os.environ["TS4060_FIT"])/rel
    return path
for src in inputs["items"]:
    assert src["sha"]==digest(sourcefile(src["file"],src["sha"]).read_bytes())
    assert src["player"]==digest((here.parent/"72TS-Unity-r12"/"TSJoin12Player.cs.txt").read_bytes())
names=["results.json","inputs.json"]
for k,value in results.items():
    names.append(k+".csv")
    if k in ("4030","4052"):
        names.extend([k+"-normal-edges.csv",k+"-joints.csv",k+"-angles.json"])
    frames=sorted(folder.glob(k+"-*.png"))
    assert value["captures"]==len(frames)==(44 if case=="support" else 20 if case=="view" else 45 if case=="join" else 26)
    assert all(f.stat().st_mtime_ns>=(folder/"inputs.json").stat().st_mtime_ns for f in frames)
    names.extend(x.name for x in frames)
manifest=dict(run=case,unity=lines,files={})
dest.mkdir(exist_ok=True)
def put(path,data):
    if path.exists():assert path.read_bytes()==data,path
    else:
        with path.open("xb") as f:f.write(data)
for f in names:
    buf=(folder/f).read_bytes()
    if f.endswith(".png"):
        assert buf[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",buf[16:24])==(1680,1260)
        assert buf.endswith(b"IEND\xaeB\x60\x82")
    else:buf=buf.replace(b"\r\n",b"\n")
    put(dest/f,buf)
    manifest["files"][f]=digest(buf)
put(dest/"delivery.json",(json.dumps(manifest,indent=2)+"\n").encode())
print(case,len(names))
