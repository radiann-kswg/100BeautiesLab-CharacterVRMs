import numpy as np, json,struct,sys
from pathlib import Path
def source(p):
    raw=p.read_bytes()
    n=struct.unpack_from("<I",raw,12)[0]
    d=json.loads(raw[20:20+n])
    def fetch(i):
        a=d["accessors"][i]
        v=d["bufferViews"][a["bufferView"]]
        return np.frombuffer(raw, {5125:"<u4",5123:"<u2",5126:"<f4"}[a["componentType"]],a["count"]*(3 if a["type"]=="VEC3" else 1),28+n+v.get("byteOffset",0)+a.get("byteOffset",0)).reshape((-1,3))
    data={}
    for obj in d["nodes"]:
        mesh=d["meshes"][obj["mesh"]]
        m,=mesh["primitives"]
        a=fetch(m["attributes"]["POSITION"]).astype('float64')
        assert np.allclose(obj["matrix"],[.001,0,0,0,0,0,-.001,0,0,.001,0,0,0,0,0,1])
        data[obj["name"]]=(a,fetch(m["indices"]),d["materials"][m["material"]])
    return data
if __name__=="__main__":
    from scipy.spatial.distance import pdist
    for path in sorted(Path("Source").glob("*.glb")):
        d=source(path)
        vol={};dia={}
        for name,(a,faces,_) in d.items():
            x,y,z=a[faces].transpose(1,0,2)
            vol[name]=abs((x*np.cross(y,z)).sum()/6)*1e-6
            dia[name]=pdist(a).max()
        n=path.name.split('-')[0]
        print(n,len(d),'%.2f'%sum(vol.values()),[(k,round(v,1)) for k,v in dia.items() if v>=340],sorted([(round(v,2),k) for k,v in vol.items()],reverse=True)[:3])
        if n[6:] in sys.argv:
            for k,(a,f,m) in d.items():
                if vol[k]>.038:print(k,*a.min(0).round(0).astype(int),'/',*a.max(0).round(0).astype(int),round(vol[k],2),round(dia[k],1))
