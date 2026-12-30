"""New moving 4060 body only. Require all 205 poses including F9 and its reverse F195."""
import sys,json
from pathlib import Path
import numpy as np
folder=Path(sys.argv[1])
info,=json.loads((folder/"inputs.json").read_bytes())["items"]
a=np.loadtxt(folder/"4060N.csv",delimiter=",",skiprows=1)
assert info["id"]=="4060N" and info["grid"]==205
assert len(a)==205+info["extra"] and np.isfinite(a).all()
assert np.array_equal(a[:,0],np.arange(len(a))) and len(np.unique(a[:,1]))==len(a)
assert np.max(abs(a[:205,1]*24-np.arange(205)))<.0001
assert np.max(a[:,2:4])<.01
diff=float(np.max(abs(a[:205,4:]-a[204::-1,4:])))
assert diff<.001
assert len(list(folder.glob("4060N-*.png")))==44
report=dict(sha=info["sha"],keys=info["keys"],samples=len(a),captures=44,position_mm=float(a[:,2].max()),rotation_deg=float(a[:,3].max()),reversal_mm=diff)
assert info["sha"].startswith("3e6942e1d19a")
main=a[:205,4:].reshape(205,-1,3)
assert main.shape[1]==12
report["coil_mm"]={}
for j,tag in enumerate(("T","B","F"),start=9):
    joint=main[:,j]
    report["coil_mm"][tag]=dict(deployed=joint[102].tolist(),peak_step_73_102=float(np.linalg.norm(np.diff(joint[73:103],axis=0),axis=1).max()))
motion=main[:,6]
step=np.linalg.norm(np.diff(motion,axis=0),axis=1)
peak=int(step[:102].argmax())
assert peak==16 and abs(step[peak]-64.20)<.02
report["deck3"]={"step_mm":float(step[peak]),"interval":[peak,peak+1],"unit":"mm"}
for shot in folder.glob("4060N-*.png"):
    mirror=folder/(shot.name[:6]+f"{204-int(shot.name[6:9]):03}"+shot.name[9:])
    assert shot.read_bytes()==mirror.read_bytes(),shot.name
print(report)
(folder/"results.json").write_text(json.dumps({"4060N":report},indent=2)+"\n",encoding="utf8",newline="\n")
