import json,struct,glob,sys,re
def d(v):
    b=open(v,"rb").read(); g=json.loads(b[20:20+struct.unpack("<I",b[12:16])[0]]); A=[g["accessors"][q["attributes"]["POSITION"]] for m in g["meshes"] for q in m["primitives"]]
    return [round(1000*(max(a["max"][i] for a in A)-min(a["min"][i] for a in A))) for i in range(3)]
print(json.dumps({re.search(r"(7274IS|72TS)(\w+)-",v)[2]:d(v) for v in sorted(glob.glob("vrm/*.vrm"))}))
