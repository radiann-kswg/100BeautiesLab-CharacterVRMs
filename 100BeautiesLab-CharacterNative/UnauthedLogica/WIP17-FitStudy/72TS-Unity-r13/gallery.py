"""Build an offline gallery. Pull each point from the recorded Unity socket transforms."""
from pathlib import Path
import json,csv,hashlib
import numpy as np
from scipy.spatial.transform import Rotation
here=Path(__file__).resolve().parent
def read(f): return json.loads((here/f).read_bytes())
cases=("full","smooth","lite","serial","feed","view","support")
results={r:read(r+"/results.json") for r in cases}
frames={}
for case in cases:
    manifest=read(case+"/delivery.json")
    assert "TSJoin13 COMPLETE "+case in manifest["unity"]
    files=manifest["files"]
    frames[case]=sorted(n for n in files if n.endswith(".png"))
    for n,h in files.items():
        p=here/case/n
        assert hashlib.sha256(p.read_bytes()).hexdigest()==h
def curve(case,k):
    measured=results[case][k]["joints"]
    rows={}
    with (here/case/(k+"-joints.csv")).open() as f:
        for s,n,*q in list(csv.reader(f))[1:]:
            rows.setdefault(n,[]).append(list(map(float,q[-4:])))
    assert len(rows)==measured["count"]
    axes=[]
    turns=[]
    for q in rows.values():
        rot=Rotation.from_quat(q)
        direction=rot.as_matrix()[:,:,2]
        axes.append(np.degrees(np.arccos(np.clip((direction[:-1]*direction[1:]).sum(1),-1,1))))
        turns.append(np.degrees((rot[:-1].inv()*rot[1:]).magnitude()))
    a=np.max(axes,axis=0)
    t=np.max(turns,axis=0)
    assert len(a)==204 and abs(max(a)-measured["axisDeg"])<1.e-6
    assert abs(max(t)-measured["maxRotationDeg"])<1.e-6
    return {"axis":a.round(4).tolist(),"rotation":t.round(4).tolist()}
data={}
for k in ("4030","4052"):
    comp={}
    for case in ("full","smooth","lite","serial"):
        dock,normal=[x for x in read(case+"/inputs.json")['items'] if x["id"].startswith(k)]
        comp[case]=dict(armed=dock["tri"],core=dock['hidden'],normal=normal["tri"],sha=dock['sha'],
                        uri="../"+dock['file'],normalUri="../"+normal['file'],**curve(case,k))
    arm=read("../72TS-Serial-r14/"+k+"/orientation.json")["outbound"]
    assert [r["frame"] for r in arm]==list(range(103))
    comp["serial"]["degrees"]=[round(r["local_deg"],3) for r in arm+arm[-2::-1]]
    assert comp["serial"]["degrees"][102]==180 and comp["serial"]["degrees"][0]==0
    assert comp["serial"]["sha"]==comp["lite"]["sha"]
    for tag in ("axis","rotation","normal"):
        assert comp["serial"][tag]==comp["lite"][tag]
    for tag in ("axis","rotation","normal","normalUri"):
        assert comp["smooth"][tag]==comp["lite"][tag],tag
    assert comp["full"]["sha"]==comp["smooth"]["sha"]
    for suffix in (".csv","-normal-edges.csv","-joints.csv"):
        assert (here/"smooth"/(k+suffix)).read_bytes()==(here/"lite"/(k+suffix)).read_bytes()
    assert frames["smooth"]==frames["full"]
    assert frames["lite"]==frames["serial"]
    assert [f for f in frames["lite"] if not f.endswith("-number.png")]==frames["full"]
    for start,end in [(0,804),(299,505),(300,504)]:
        for case in ("full","smooth","lite","serial"):
            assert (here/case/f"{k}-{start:03}.png").read_bytes()==(here/case/f"{k}-{end:03}.png").read_bytes()
    data[k]=comp
with (here/"feed/4060.csv").open() as fp:
    values=list(csv.DictReader(fp))[:601]
    data["4060"]=[{key:float(v[key]) for key in ("feedL","feedR","skidL","skidR")} for v in values]
item,=read("support/inputs.json")["items"]
assert item["id"]=="4060N" and item["sha"]==results["support"]["4060N"]["sha"]
data["normal"]={"file":"../"+item["file"],"tris":item["tri"],"arm":"Arm__deck1__b0"}
with (here/"support/4060N.csv").open() as fp:
    rows=list(csv.DictReader(fp))[:205]
for tag in ("Arm__deck1__b0","Bogie__-1__-1__upright1"):
    data["normal"][tag]=[[float(r[tag+"_"+c]) for c in "xyz"] for r in rows]
track=np.asarray([[float(r['Arm__deck3__b0_'+c]) for c in 'xyz'] for r in rows])
data["normal"]["travel"]=np.linalg.norm(np.diff(track,axis=0),axis=1).round(6).tolist()
template=(here/"gallery.template.html").read_text(encoding="utf8")
payload=dict(data=data,frames=frames,results=results)
(here/"index.html").write_text(template.replace("/*DATA*/null",json.dumps(payload,separators=(",",":"))),encoding="utf8",newline="\n")
print({k:len(v) for k,v in frames.items()})
