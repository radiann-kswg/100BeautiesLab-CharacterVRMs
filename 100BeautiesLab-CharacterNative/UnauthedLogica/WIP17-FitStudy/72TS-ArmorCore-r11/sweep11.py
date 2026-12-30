"""R11 4052 joint frame extraction for the shared GPU checker."""
from armor import host,verify,np,json,R,require
from pathlib import Path


def verify_internal(v,folder):
    a = v.motion()
    clock = np.arange(205)/24
    names,table = [],[]
    for n in v.nodes[1:]:
        key = n["name"]
        if key.startswith("Armor__"):
            continue
        def get(field,default):
            if (key,field) not in a:
                return np.tile(n.get(field,default),(len(clock),1))
            t,x = a[key,field]
            return x[np.maximum(0,np.searchsorted(t,clock,"right")-1)]
        r = R.from_quat(get("rotation",[0,0,0,1])).as_matrix()
        p = get("translation",[0.,0.,0.]).astype(float)*1000
        points = np.vstack([v.array(j["attributes"]["POSITION"]).astype(float)*1000
                            for j in v.g["meshes"][n["mesh"]]["primitives"]])
        lo,hi = points.min(0),points.max(0)
        patches = [(key,(lo+hi)/2,(hi-lo)/2)]
        if "__sole" in key and key.endswith("__0"):
            patches = [(key,np.zeros(3),np.array([5.1,21,.3]))]+[
                (key+f"/lip{s}",np.array([0.,20.25*s,.9]),np.array([5.1,.75,.6])) for s in (-1,1)]
        for label,c,h in patches:
            box = np.empty((len(clock),4,4),"f")
            box[:,0,:3] = p+r@c
            box[:,0,3] = np.linalg.norm(h)
            box[:,1:,:3] = r.transpose(0,2,1)
            box[:,1:,3] = h
            names.append(label)
            table.append(box)
    require(len(names)==1079 and all(n.startswith("Head__") for n in names[:21]),"OBB inventory")
    np.savez(folder/"4052.npz",names=names,table=np.stack(table,axis=1),times=clock,
             info=json.dumps(dict(keys=len(clock),interior=len(names),sha256=v.sha)))
    host.blender(Path(__file__).resolve().with_name("gpu11.py"),folder)
    result = json.loads((folder/"internal.json").read_bytes())
    require(result["sha256"]==v.sha,"GPU input")
    return result
