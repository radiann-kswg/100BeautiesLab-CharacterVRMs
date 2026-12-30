"""Check moving plates, arms, braces and couplers against the saved 4060 triangles in both directions."""
from pathlib import Path
import sys,json
import numpy as np
here=Path(__file__).resolve().parent
base=here.parent/"72TS-ArmorCore-r12"
sys.path.insert(0,str(base))
from rig import Model,host
assert host.LOCK.is_dir()
work=Path(sys.argv[1]).resolve()
work.mkdir()
m=Model("4060",here/"CoreDeploy.glb")
assert m.v.sha==json.loads((here/"readback.json").read_bytes())["shell"]
assert len(m.names)==1525 and len(m.local)==258412
for (name,path),(t,val) in m.v.motion().items():
    a=val[np.maximum(0,np.searchsorted(t,np.arange(205,dtype="f")/24,"right")-1)]
    assert np.array_equal(a,a[::-1]),(name,path)
start=m.names.index("Armor__Coil00")
assert start==922
assert all(n.startswith(("Arm__","Armor__","Link__","Strut")) for n in m.names[start:])
m.prepare(work)
groups={}
limit=np.arange(len(m.names))
for i,n in enumerate(m.names):
    if n.startswith(("Arm__","Link__")):
        key=n.rsplit("__",1)[0]
        if n.startswith("Link__"):key+="__"+n.split("__")[-1][0]
        group=groups.setdefault(key,[])
        group.append(i)
        limit[i]=group[0]
assert all(g==list(range(g[0],g[-1]+1)) for g in groups.values())
# Hold the query's group boundary in the last vertex's spare scalar.
first=m.offset[start]
jobs=np.empty((len(m.local)-first,3,4),"f")
jobs[:,:,:3]=m.local[first:]
jobs[:,0,3]=m.parts[first:]
jobs[:,2,3]=limit[m.parts[first:]]
np.savez(work/"rig.npz",arms=jobs,names=m.names)
host.blender(here/"deck_gpu.py",work)
report=json.loads((work/"audit.json").read_bytes())
report.update(glb=m.v.sha,first=start,groups=groups,tracks=len(m.v.motion()),return_equal=True)
assert report["arm_triangle_tests"]==len(jobs)*103
print(len(jobs),len(groups),len(report["crossings"]),list(report["crossings"])[:12])
(work/"sweep.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8",newline="\n")
