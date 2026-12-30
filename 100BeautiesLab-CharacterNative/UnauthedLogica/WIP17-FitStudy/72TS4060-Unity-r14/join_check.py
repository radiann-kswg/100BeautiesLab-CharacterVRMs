"""Verify ground coordinates independently against both isolated Play Mode passes."""
import json, sys
from pathlib import Path
import numpy as np

folder=Path(sys.argv[1])
def read(f):
    a=np.loadtxt(f,delimiter=",",skiprows=1)
    assert np.isfinite(a).all()
    return a

a=read(folder/"4060.csv")
dock=read(folder.parent/"feed"/"4060.csv")
body=read(folder.parent/"support"/"4060N.csv")
d,n=json.loads((folder/"inputs.json").read_bytes())["items"]
assert [d,n]==[json.loads((folder.parent/run/"inputs.json").read_bytes())["items"][0] for run in ("feed","support")]
assert d["tri"]==249500 and d["hidden"]==103518 and n["tri"]==258412
f=np.arange(901)
active=(f>=300)&(f<=600)
di=np.where(active,300,np.where(f>600,f-300,f))
ni=np.clip(f-348,0,204)
assert np.array_equal(a[:,:5],np.column_stack((f,di,ni,active,d["tri"]-active*d["hidden"])))
assert a.shape==(901,28)
assert abs(a[:,5:9]).max()<.01
u=np.clip(np.minimum(f-300,600-f)/48,0,1)
shift=np.zeros((len(f),3))
shift[:,2]=300*u*u*(3-2*u)
pivot=dock[300,8:11]
origin=pivot-[0,174.7,0]
err=lambda x,y: float(np.max(np.linalg.norm(x-y,axis=-1)))
checks=dict(retreat=err(a[:,9:12],shift),fixed=err(a[:,12:15],pivot),
            carrier=err(a[:,16:19],dock[di,8:11]+shift),drift=float(abs(a[:,15]).max()))
for j,key in enumerate(["pad","serial","elbow"]):
    pt=body[ni,4:].reshape(901,-1,3)[:,[0,5,6][j]]
    checks[key]=err(a[:,19+3*j:22+3*j],pt*[-1,1,-1]+origin)
checks["reverse"]=err(a[:,9:].reshape(901,19),a[::-1,9:])
assert max(checks.values())<.002,checks
shots=list(folder.glob("4060-*.png"))
assert len(shots)==45
pairs={}
for s in shots:
    frame=int(s.name[5:8])
    if frame>450 or s.stem.endswith("-armed"): continue
    other=s.with_name(f"4060-{900-frame:03d}"+s.name[8:])
    if not other.exists(): continue
    pairs[s.name]=other.read_bytes()==s.read_bytes()
result=dict(sha=d["sha"],normal=n["sha"],samples=len(a),captures=len(shots),max_mm=checks,
            switch=[300,600],deploy=[348,552],same_png=sum(pairs.values()),pairs=len(pairs),
            differing_png=[p for p in pairs if not pairs[p]])
print(result)
(folder/"results.json").write_text(json.dumps({"4060":result},indent=2)+"\n",encoding="utf8",newline="\n")
