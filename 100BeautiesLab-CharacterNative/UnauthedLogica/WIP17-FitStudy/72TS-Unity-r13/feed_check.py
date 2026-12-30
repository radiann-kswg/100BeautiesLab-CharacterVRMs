"""Cross-check the two followers against the GPU support height samples at actual Play Mode times."""
import json,sys
from pathlib import Path
import numpy as np
folder=Path(sys.argv[1])
fit=Path(__file__).resolve().parents[1]
def csv(f):
    a=np.loadtxt(f,delimiter=',',skiprows=1)
    assert np.isfinite(a).all()
    return a
item,=json.loads((folder/'inputs.json').read_bytes())["items"]
d=csv(folder/"4060.csv")
assert item["id"]=="4060" and item["channels"]==42 and len(d)==item["grid"]+item["extra"]
assert np.array_equal(d[:,0],np.arange(len(d)))
assert np.max(abs(d[:601,1]*24-np.arange(601)))<.0001
assert len(np.unique(d[:,1]))==len(d) and np.max(d[:,2:4])<.01
ref=csv(fit/"72TS4060-BodyDock-r12"/"touch.csv")
rail=csv(fit/"72TS4060-BodyDock-r11e"/"4060"/"subkeys.csv")
f=d[:,1]*24
u=np.minimum(f,600-f)
feed=np.stack([np.interp(u,ref[:,0],ref[:,j]) for j in (1,2)],axis=1)*np.clip(152-u[:,None],0,1)
skid=np.stack([np.interp(d[:,1],rail[:,0],rail[:,j]) for j in (1,2)],axis=1)
err=np.max(abs(feed-d[:,4:6]),axis=0)
skerr=np.max(abs(skid-d[:,6:8]),axis=0)
rev=np.max(abs(d[:601,4:]-d[600::-1,4:]),axis=0)
handoffs=d[[151,449],4:8]
assert np.max(err)<.001 and np.max(skerr)<.001 and np.max(rev)<.002
assert np.min(handoffs)>0 and np.max(abs(d[152:449,4:6]))<.00001
assert len(list(folder.glob("4060-*.png")))==26
rec=dict(sha=item['sha'],samples=len(d),keys=item['keys'],tracks=item['channels'],captures=26,
    position_mm=float(d[:,2].max()),rotation_deg=float(d[:,3].max()),handoff_mm=handoffs.tolist(),
    follower_error_mm=err.tolist(),support_error_mm=skerr.tolist(),reversal_mm=rev.tolist(),
    stroke_min_mm=d[:152,4:6].min(0).tolist(),stroke_max_mm=d[:152,4:6].max(0).tolist())
print(rec)
(folder/"results.json").write_text(json.dumps({"4060":rec},indent=2)+"\n",encoding="utf8",newline="\n")
