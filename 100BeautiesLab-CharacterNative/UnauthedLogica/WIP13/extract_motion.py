"""Check matching VRM/GLB skin bindings and extract rigid local tracks for UniVRM 0.131."""
import json
import struct
import sys
from pathlib import Path


def read(path):
    raw=path.read_bytes()
    magic,version,total,n,kind=struct.unpack_from("<4sIII4s",raw)
    assert (magic,version,total,kind)==(b"glTF",2,len(raw),b"JSON")
    doc=json.loads(raw[20:20+n])
    def floats(idx):
        a=doc["accessors"][idx]
        v=doc["bufferViews"][a["bufferView"]]
        assert a["componentType"]==5126 and "byteStride" not in v
        size={"VEC3":3,"VEC4":4,"SCALAR":1,"MAT4":16}[a["type"]]
        return struct.unpack_from("<%df"%(a["count"]*size),raw,
                                  28+n+v.get("byteOffset",0)+a.get("byteOffset",0))
    return doc,floats


def write_tracks(folder):
    model=folder.name
    vrm,vf=read(folder/(model+"-WIP.vrm"))
    glb,gf=read(folder/(model+"-motion.glb"))
    assert len(glb["animations"])==1
    ext=vrm["extensions"]["VRMC_vrm"]
    assert ext["specVersion"]=="1.0" and len(ext["humanoid"]["humanBones"])>=15
    joints=vrm["skins"][0]["joints"]
    assert all(vrm["nodes"][j]==glb["nodes"][j] for j in joints)
    assert vf(vrm["skins"][0]["inverseBindMatrices"])==gf(glb["skins"][0]["inverseBindMatrices"])
    assert len(glb["meshes"])==len(vrm["meshes"])
    for j in (vrm,glb):
        assert all(not p.get("targets") for m in j["meshes"] for p in m["primitives"])
    for m in vrm["meshes"]:
        for p in m["primitives"]:
            w=vf(p["attributes"]["WEIGHTS_0"])
            assert set(w[::4])=={1.0} and all(not any(w[k::4]) for k in (1,2,3))
    motion=glb["animations"][0]
    tracks=[]
    for c in motion["channels"]:
        sampler=motion["samplers"][c["sampler"]]
        times=gf(sampler["input"])
        values=gf(sampler["output"])
        target=c["target"]
        prop=target["path"]
        assert target["node"] in joints
        if prop=="scale":
            assert max(abs(v-1) for v in values)<.000002
            continue
        node=glb["nodes"][target["node"]]
        width=4 if prop=="rotation" else 3
        assert prop in ("rotation","translation")
        ref=node.get(prop,[0,0,0,1])
        if all(abs(v-ref[i%width])<.000002 for i,v in enumerate(values)):
            continue
        if len(times)==2 and sampler["interpolation"]=="STEP":
            assert all(abs(values[i]-values[i+width])<.000002 for i in range(width))
            values=values[:width]*205
        else:
            assert len(times)==205 and sampler["interpolation"]=="LINEAR"
            assert max(abs(t*24-i-1) for i,t in enumerate(times))<.0001
        # UniVRM's VRM 1 importer converts from glTF by reflecting X.
        flip=[1,-1,-1,1] if width==4 else [-1,1,1]
        tracks.append({"bone":node["name"],"rotation":width==4,
                       "data":[round(v*flip[i%width],8) for i,v in enumerate(values)]})
    assert tracks
    packed=dict(model=model,frames=205,fps=24,tracks=tracks)
    (folder/(model+"-motion.json")).write_text(json.dumps(packed,separators=(",",":"))+"\n",encoding="utf8")
    # VRM 1 permits readers to ignore ancillary glTF clips. Retain the companion
    # tracks above for consumers which only load the rig.
    def dump(doc,data,path):
        doc["buffers"][0]["byteLength"]=len(data)
        meta=json.dumps(doc,ensure_ascii=False,separators=(",",":")).encode("utf8")
        meta+=b" "*(-len(meta)%4)
        result=struct.pack("<4sIII4s",b"glTF",2,28+len(meta)+len(data),len(meta),b"JSON")+meta+struct.pack("<I4s",len(data),b"BIN\0")+data
        path.write_bytes(result)
    path=folder/(model+"-WIP.vrm")
    clip="CoreBay" if model.endswith("-Armored") else "CoreDeploy"
    if not vrm.get("animations"):
        raw=path.read_bytes()
        data=bytearray(raw[28+struct.unpack_from("<I",raw,12)[0]:])
        def add(values,width):
            idx=len(vrm["bufferViews"])
            payload=struct.pack("<%df"%len(values),*values)
            vrm["bufferViews"].append(dict(buffer=0,byteOffset=len(data),byteLength=len(payload)))
            data.extend(payload)
            acc=dict(bufferView=idx,componentType=5126,count=len(values)//width,type={1:"SCALAR",3:"VEC3",4:"VEC4"}[width])
            if width==1: acc.update(min=[0.0],max=[8.5])
            vrm["accessors"].append(acc)
            return len(vrm["accessors"])-1
        times=add([i/24 for i in range(205)],1)
        anim=dict(name=clip,channels=[],samplers=[])
        for j,r in enumerate(tracks):
            w=4 if r["rotation"] else 3
            flip=[1,-1,-1,1] if w==4 else [-1,1,1]
            values=[v*flip[i%w] for i,v in enumerate(r["data"])]
            idx,=[k for k in joints if vrm["nodes"][k]["name"]==r["bone"]]
            anim["channels"].append(dict(sampler=j,target=dict(node=idx,path="rotation" if w==4 else "translation")))
            anim["samplers"].append(dict(input=times,output=add(values,w),interpolation="LINEAR"))
        vrm["animations"]=[anim]
        dump(vrm,data,path)
    doc,fn=read(path)
    a,=doc["animations"]
    assert a["name"]==clip and len(a["channels"])==len(tracks)
    for j,ch in enumerate(a["channels"]):
        sp=a["samplers"][ch["sampler"]]
        assert len(fn(sp["input"]))==205 and fn(sp["input"])[-1]==8.5
        target=ch["target"]
        assert doc["nodes"][target["node"]]["name"]==tracks[j]["bone"]
        assert target["path"] in ("rotation","translation")
        flip=[1,-1,-1,1] if tracks[j]["rotation"] else [-1,1,1]
        assert max(abs(a-b*flip[i%len(flip)]) for i,(a,b) in enumerate(zip(tracks[j]["data"],fn(sp["output"]))))<1e-6
    print(model,len(joints),len(vrm["meshes"]),len(tracks))


if __name__=="__main__":
    for directory in sorted(Path(sys.argv[1]).glob("7274IS*")):
        write_tracks(directory)
