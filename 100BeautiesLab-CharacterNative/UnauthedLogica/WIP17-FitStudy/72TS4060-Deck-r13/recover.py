"""Save or recover the 56 local key values that differ from the r13 model."""
from pathlib import Path
import sys,hashlib,json,struct
here=Path(__file__).resolve().parent
report=json.loads((here/'joint.json').read_bytes())
edited=(here/'CoreDeploy.glb').read_bytes()
assert hashlib.sha256(edited).hexdigest()==report["glb"]
diff=here/"original-keys.json"
f=Path(sys.argv[1])
if not diff.exists():
    src=f.read_bytes()
    assert hashlib.sha256(src).hexdigest()==report["source"]
    length=struct.unpack_from("<I",src,12)[0]
    doc=json.loads(src[20:20+length])
    entries=[]
    anim,=doc["animations"]
    for c in anim["channels"]:
        name=doc["nodes"][c["target"]["node"]]["name"]
        tag=c["target"]["path"]
        if [name,tag] not in report["changed"]:continue
        a=doc["accessors"][anim["samplers"][c["sampler"]]["output"]]
        b=doc["bufferViews"][a["bufferView"]]
        size=12 if a["type"]=="VEC3" else 16
        for frame in (9,195):
            offset=28+length+b.get("byteOffset",0)+a.get("byteOffset",0)+frame*size
            entries.append([name,tag,frame,offset,src[offset:offset+size].hex()])
    assert len(entries)==56
    with diff.open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(entries,indent=2)+"\n")
back=bytearray(edited)
for name,tag,i,start,h in json.loads(diff.read_bytes()):
    assert i in (9,195) and name.startswith('Arm__deck1__')
    back[start:start+len(h)//2]=bytes.fromhex(h)
assert hashlib.sha256(back).hexdigest()==report["source"]
if f.exists():assert f.read_bytes()==back
else:
    with f.open("xb") as out:out.write(back)
print("Recovered",report["source"])
