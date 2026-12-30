"""Check actual GLB triangle boundaries at the three design poses."""
from pathlib import Path
import sys
import struct
import json
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from collections import Counter


def decode(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I",raw,12)[0]
    doc = json.loads(raw[20:20+size])
    def array(i):
        a = doc["accessors"][i]
        off = doc["bufferViews"][a["bufferView"]].get("byteOffset",0)+a.get("byteOffset",0)
        width = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        dtype = {5126:"<f4",5125:"<u4",5123:"<u2"}[a["componentType"]]
        return np.frombuffer(raw,dtype,a["count"]*width,28+size+off).reshape(-1,width)
    anim, = doc["animations"]
    tracks = {}
    for ch in anim["channels"]:
        s = anim["samplers"][ch["sampler"]]
        tgt = ch["target"]
        tracks[tgt["node"],tgt["path"]] = array(s["input"]).ravel(),array(s["output"])
    def world(frame):
        for i,n in enumerate(doc["nodes"][1:],1):
            def val(tag,init):
                if (i,tag) in tracks:
                    t,x = tracks[i,tag]
                    return x[max(0,np.searchsorted(t,frame/24,"right")-1)]
                return n.get(tag,init)
            x,y,z,w = val("rotation",[0,0,0,1])
            rot = np.array(Quaternion((w,x,y,z)).to_matrix())
            t = val("translation",[0,0,0])
            for p in doc["meshes"][n["mesh"]]["primitives"]:
                v = (array(p["attributes"]["POSITION"])@rot.T+t)*1000
                f = array(p["indices"]).reshape(-1,3)
                uv = array(p["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in p["attributes"] else None
                yield n["name"],v,f,p["material"],uv
    return doc,world


def probe(world,frame):
    groups = [{},{}]
    for key,v,f,m,uv in world(frame):
        groups[int(key.startswith("Armor__"))].setdefault(key,[]).append(v[f])
    def load(section):
        arrays = [np.vstack(f).reshape(-1,3) for f in section.values()]
        pts = np.vstack(arrays)
        names = np.repeat(list(section),[len(v)//3 for v in arrays])
        tree = BVHTree.FromPolygons(pts.tolist(),np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
        return tree,names
    body,a = load(groups[0])
    armor,b = load(groups[1])
    out = Counter((a[i],b[j]) for i,j in body.overlap(armor))
    # Test each panel against the interior and *other* panels only.
    trees = []
    for name,section in groups[1].items():
        tree,_ = load({name:section})
        for other,t in trees:
            hits = t.overlap(tree)
            if hits:
                out[other,name] += len(hits)
        trees.append((name,tree))
    return {" / ".join(p):n for p,n in out.items()}


if __name__=="__main__":
    root = Path(sys.argv[sys.argv.index("--")+1])
    for k in ("4030","4052"):
        if not (root/(k+".glb")).exists():
            continue
        _,world = decode(root/(k+".glb"))
        file = root/(k+".json")
        report = json.loads(file.read_bytes())
        report["boundary_pairs"] = {}
        report["travel_samples"] = {}
        extra = (6,12,32,44,55,66,77,84,92,97) if (root/"extra").exists() else ()
        if (root/"full").exists():
            extra = tuple(i for i in range(1,102) if i!=23)
        for frame in (0,23,102)+extra:
            pairs = probe(world,frame)
            if frame in extra:
                report["travel_samples"][str(frame)] = pairs
                if pairs:
                    print(k,frame,len(pairs),list(pairs)[:3],flush=True)
            else:
                report["boundary_pairs"][str(frame)] = pairs
                print(k,frame,len(pairs),list(pairs)[:16],flush=True)
        file.write_text(json.dumps(report,indent=2)+"\n","utf8",newline="\n")
