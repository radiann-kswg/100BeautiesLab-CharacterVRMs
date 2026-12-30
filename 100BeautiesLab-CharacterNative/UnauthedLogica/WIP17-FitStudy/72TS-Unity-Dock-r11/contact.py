"""Check the two treads against the rigid triangles baked in Unity at F202.
Use the measured transform from the core into the ramp for each sample.
Positive gap means separation. Dimensions in mm, single BLAS worker.
"""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys

for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"
import numpy as np

out = Path(sys.argv[1])
src = Path(__file__).resolve().parents[1] / "72TS4060-BodyDock-r11e/4060"
samples = np.loadtxt(out/"contact.csv", delimiter=",", skiprows=1)
sub = np.loadtxt(src/"subkeys.csv", delimiter=",", skiprows=1)
with (src/"stroke.csv").open() as f:
    grid = np.array([[float(r["negative_x_mm"]),float(r["positive_x_mm"])]
                     for r in csv.DictReader(f) if r["file"] == "vrm"])
assert np.array_equal(samples[:601,0], np.arange(601))
assert samples.shape == (7049,16) and sub.shape == (3525,3)
t = samples[:,1].astype("f").astype(float)
s = samples[:,2:4]
assert np.isin(sub[:,0],t).all()
assert np.max(abs(grid-s[:601])) < 1e-6
assert np.array_equal(s[:601],s[600::-1])
assert np.all(s[[0,300,600]] == 0)
delta = max(np.max(abs(s[:,i]-np.interp(t,sub[:,0],sub[:,i+1]))) for i in (0,1))
assert delta < 1e-6
m = samples[:,4:].astype("f").astype(float).reshape(-1,3,4)
m[:,:,3] *= 1000
active = ((t>=t[151]) & (t<=t[265])) | ((t>=t[335]) & (t<=t[449]))
index = np.flatnonzero(active)
assert np.max(abs(m[index,0,1:])) < 1e-10 and np.max(abs(m[index,1:,0])) < 1e-10
core = np.fromfile(out/"Transfer__Core.tri","<f").reshape(-1,3,3).astype(float)
assert len(core) == 209260
result = dict(rigid_triangles=len(core), samples=len(t), supported_per_side=len(index),
              max_stroke_error_mm=float(delta), sides={})
records = []


def clip_x(tris, x, sign):
    # Preserve polygon winding and pad the short polygons by repeating their last point.
    d = sign*(tris[:,:,0]-x)
    a = d>=0
    b = np.roll(a, -1, 1)
    p = np.roll(tris, -1, 1)
    q = np.divide(d, d-np.roll(d,-1,1), out=np.zeros_like(d), where=a!=b)
    cut = tris+(p-tris)*q[:,:,None]
    keep = np.stack([a,a!=b],2).reshape(len(d),-1)
    values = np.stack([tris,cut],2).reshape(len(d),-1,3)
    n = keep.sum(1)
    assert n.min() >= 1
    target = np.zeros((len(n),n.max(),3))
    target[np.arange(n.max())[None,:]<n[:,None]] = values[keep]
    return target[np.arange(len(n))[:,None],np.minimum(n[:,None]-1,np.arange(n.max()))]


def gap(box, column):
    lo,hi = box.min(0),box.max(0)
    assert np.max(abs(hi-lo-[18,3,333]))<.001
    assert abs(abs(lo[0]+hi[0])/2-126)<.001
    y = lo[1]-s[:,column]
    answer = np.full(len(t),np.inf)
    for scale in np.unique(m[index,0,0]):
        x1,x2 = sorted([lo[0]/scale,hi[0]/scale])
        q = core[(core[:,:,0].max(1)>=x1)&(core[:,:,0].min(1)<=x2)]
        q = clip_x(clip_x(q,x1,1),x2,-1)[:,:,1:]
        # A triangle can influence contact only if some vertex is near the face.
        center = q.mean(1)
        radius = np.linalg.norm(q-center[:,None,:],axis=2).max(1)*1.00001
        ids = index[m[index,0,0]==scale]
        peak = np.full(len(t),-np.inf)
        for start in range(0,len(ids),64):
            ix = ids[start:start+64]
            upper = m[ix,1,1:3]@center.T + radius
            r,c = np.nonzero(upper >= (y[ix]-m[ix,1,3]-.02)[:,None])
            j = ix[r]
            coords = q[c]@m[j,1:,1:3].transpose(0,2,1)+m[j,None,1:,3]
            cy,cz = coords[:,:,0], coords[:,:,1]
            best = np.where((cz>=lo[2])&(cz<=hi[2]),cy,-np.inf).max(1)
            ny,nz = np.roll(cy,-1,1), np.roll(cz,-1,1)
            for z in [lo[2],hi[2]]:
                cross = (cz<z)!=(nz<z)
                row,col = np.nonzero(cross)
                ii = row,col
                u = (z-cz[ii])/(nz[ii]-cz[ii])
                np.maximum.at(best,row,cy[ii]+u*(ny[ii]-cy[ii]))
            np.maximum.at(peak,j,best)
        answer[ids] = y[ids]-peak[ids]
    return answer


for col,side in enumerate(("-1","1")):
    box = np.fromfile(out/("Support__"+side+".tri"),"<f").reshape(-1,3).astype(float)
    assert len(box)==36
    g = gap(box,col)
    assert np.isfinite(g[index]).all()
    saved = np.flatnonzero(active[:601])
    info = dict(low_mm=float(g[index].min()), high_mm=float(g[index].max()),
                above_001=int((abs(g[index])>.001).sum()),
                grid_peak_mm=float(abs(g[saved]).max()), grid_stroke_mm=[float(s[saved,col].min()),float(s[saved,col].max())],
                support_bounds_mm=[box.min(0).tolist(),box.max(0).tolist()])
    result["sides"][side] = info
    print(side,len(index),info,flush=True)
    records.extend((side,int(i),float(t[i]),float(s[i,col]),float(g[i])) for i in index)
for name in ("Transfer__Core","Support__-1","Support__1"):
    result[name+"_baked_sha256"] = hashlib.sha256((out/(name+".tri")).read_bytes()).hexdigest()
with (out/"tread.csv").open("w",newline="") as f:
    writer = csv.writer(f,lineterminator="\n")
    writer.writerow(["side","sample","seconds","stroke_mm","gap_mm"])
    writer.writerows(records)
(out/"tread.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
assert not any(a["above_001"] for a in result["sides"].values())
