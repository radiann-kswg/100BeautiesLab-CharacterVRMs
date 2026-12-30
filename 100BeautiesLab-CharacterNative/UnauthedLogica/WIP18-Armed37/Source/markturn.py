"""python markturn.py <入> <出> [軸の左右位置]  屋根の烙印（IS Oxide・IS Milled）だけを、屋根の軸まわりに180度回す。軸を書くと左右それぞれの円盤の軸で回し、内側の縁にある銘板の板と溝も一緒に回す"""
import sys,json,struct,numpy as np
CX=float(sys.argv[3]) if len(sys.argv)>3 else 0
b=bytearray(open(sys.argv[1],"rb").read()); n=struct.unpack("<I",b[12:16])[0]; g=json.loads(b[20:20+n]); O=28+n; c=0
def A(i,t,w):
    a=g["accessors"][i]; v=g["bufferViews"][a["bufferView"]]; return np.ndarray((a["count"],w),t,b,O+v.get("byteOffset",0)+a.get("byteOffset",0),(v.get("byteStride") or np.dtype(t).itemsize*w,np.dtype(t).itemsize))
done=set()
for nd in g["nodes"]:
    if "mesh" not in nd: continue
    sk=[g["nodes"][j]["name"] for j in g["skins"][nd["skin"]]["joints"]] if "skin" in nd else None
    for q in sorted(g["meshes"][nd["mesh"]]["primitives"],key=lambda q:g["materials"][q["material"]]["name"]!="IS Oxide"):
        if g["materials"][q["material"]]["name"] not in ("IS Oxide","IS Milled",*(("IS Frame","IS Armor") if CX else ())): continue; 
        at=q["attributes"]; ja=g["accessors"][at["JOINTS_0"]]; J=A(at["JOINTS_0"],{5121:"u1",5123:"<u2"}[ja["componentType"]],4)[:,0]; used=np.zeros(len(J),bool); ia=g["accessors"][q["indices"]]; used[A(q["indices"],{5123:"<u2",5125:"<u4"}[ia["componentType"]],1).ravel()]=1
        s=used&np.array([sk[j].endswith(("oof_1","Address_1")) for j in J]); X_=A(at["POSITION"],"<f4",3)
        if CX and g["materials"][q["material"]]["name"] in ("IS Frame","IS Armor"):
            s&=(abs(X_[:,0])>(.199 if g["materials"][q["material"]]["name"]=="IS Frame" else .1905))&(abs(X_[:,0])<.2125)&(abs(X_[:,2])<.105)&(abs(X_[:,1]-YM)<.05); I_=A(q["indices"],{5123:"<u2",5125:"<u4"}[ia["componentType"]],1).reshape(-1,3)
            while True:                                  # 面のつながりごと入っている物（銘板の板と溝）だけを残す
                T=s[I_]; bad=I_[T.any(1)&~T.all(1)]
                if not len(bad): break
                s[bad.ravel()]=0
            T=s[I_]; print(g["materials"][q["material"]]["name"],"三角形",T.all(1).sum())
        elif CX and s.any(): YM=(X_[s,1].min()+X_[s,1].max())/2
        assert "TANGENT" not in at, at
        for k in ("POSITION","NORMAL"):
            assert at[k] not in done; done.add(at[k]); P=A(at[k],"<f4",3); P[s,0]=(2*CX*np.sign(X_[s,0]) if k=="POSITION" else 0)-P[s,0]; P[s,2]*=-1; c+=s.sum()
            if k=="POSITION": g["accessors"][at[k]]["_"]=(P.min(0).tolist(),P.max(0).tolist())
for a in g["accessors"]:
    if "_" in a: a["min"],a["max"]=a.pop("_")
j=json.dumps(g,ensure_ascii=False,separators=(",",":")).encode("utf8"); j+=b" "*(-len(j)%4); r=bytes(b[20+n:])
open(sys.argv[2],"wb").write(struct.pack("<4sII",b"glTF",2,20+len(j)+len(r))+struct.pack("<I4s",len(j),b"JSON")+j+r); print("頂点",c)
