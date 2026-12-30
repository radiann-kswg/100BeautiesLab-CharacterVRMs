"""4052 second study. Conservative continuous sweep of each rotating wheel vs all armour."""
from armor import *
from deploy import read
import tempfile
from retime import unpack,floats

ROOT = HERE/"4052"
OUT = ROOT/"rolling"


def adjust():
    raw = (ROOT/"CoreDeploy.glb").read_bytes()
    require(digest(raw)=="fdbd73d4af15c3caf9fc45eebb285d2b4aa2731bd303e59325136879b120a890","input")
    g,b = unpack(raw)
    anim, = g["animations"]
    moved = {}
    for c in anim["channels"]:
        t = c["target"]
        name = g["nodes"][t["node"]]["name"]
        if t["path"]!="translation" or not name.startswith("Armor__Fender"):
            continue
        j,side = int(name[-3]),int(name[-1])
        if side==2:
            continue
        shift = np.array([0.,0.,3.5]) if side==1 else -4.5*radial(90+90*j)
        sampler = anim["samplers"][c["sampler"]]
        pos = floats(g,b,sampler["output"])
        # Accessor order is F0..F102..F0 followed by an endpoint hold.
        index = np.r_[np.arange(103),np.arange(101,-1,-1),0]
        require(len(index)==len(pos) and np.array_equal(pos[:-1],pos[-2::-1]),"order")
        progress = np.clip((index-91)/6,0,1)
        progress = progress*progress*(3-2*progress)
        pos[:] += progress[:,None]*shift*.001
        require(np.all(pos[0]==pos[-1]),"closure")
        moved[name] = shift.tolist()
    require(len(moved)==8,"fender shifts")
    return pack(g,b),moved


def envelope(file):
    v = verify.File(file)
    a = v.motion()
    meshes = {}
    for n in v.nodes[1:]:
        key = n["name"]
        def sample(tag,default):
            if (key,tag) not in a:
                return n.get(tag,default)
            t,x = a[key,tag]
            return x[np.searchsorted(t,4.25,"right")-1]
        rot = R.from_quat(sample("rotation",[0,0,0,1])).as_matrix()
        p = sample("translation",[0,0,0])
        f = np.vstack([v.array(x["attributes"]["POSITION"])[v.array(x["indices"]).reshape(-1,3)]
                       for x in v.g["meshes"][n["mesh"]]["primitives"]])
        meshes[key] = (f@rot.T+p)*1000
    result = []
    for j in range(4):
        basis = R.from_euler("z",j*90,degrees=True).as_matrix()
        def local(key):
            return meshes[key]@basis-[212,-5,69]
        rim = [n for n in meshes if n.startswith(tuple(f"Wheel{j}__"+k for k in ("tread","sole","tyre","drive")))]
        covers = ["Original__"+tag+(f".{i:03}" if i else "") for tag in ("TS cap","Axle cap") for i in (2*j,2*j+1)]
        require(len(rim)==146,"rim pieces")
        row = {}
        for part,names in [("tyre",rim),("caps",covers),("bearing",[f"Wheel{j}__bearing"])]:
            pts = np.vstack([local(key) for key in names]).reshape(-1,3)
            r = float(np.linalg.norm(pts[:,[0,2]],axis=1).max())
            a0,b0 = float(pts[:,1].min()),float(pts[:,1].max())
            # Every point of each triangle undergoing a full revolution lies
            # inside this cylinder, regardless of the angular phase.
            margin = {}
            for name in meshes:
                if not name.startswith("Armor__"):
                    continue
                f = local(name)
                low,high = f.min(1),f.max(1)
                closest = np.maximum(0,np.maximum(low,-high))
                gap = np.maximum.reduce([a0-high[:,1],low[:,1]-b0,
                                         np.linalg.norm(closest[:,[0,2]],axis=1)-r])
                margin[name] = float(gap.min())
            key = min(margin,key=margin.get)
            row[part] = dict(radius_mm=r,y_mm=[a0,b0],min_mm=margin[key],limiting_panel=key,
                             own_panels_mm=[margin[f"Armor__Fender{j}_{i}"] for i in range(3)])
            require(margin[key]>.5,str(row))
        # Also show the original reported rim corner and the two crossings
        # with the fender along a vertical line at its test position.
        q = local(f"Wheel{j}__sole0__3").reshape(-1,3)
        point = q[np.linalg.norm(q-[12.7,19.5,69],axis=1).argmin()]
        end = R.from_euler("y",-10.429021465,degrees=True).apply(point)
        f = local(f"Armor__Fender{j}_1")
        mat = np.concatenate([f[:,:,:2],np.ones((*f.shape[:2],1))],axis=2)
        mat = mat.transpose(0,2,1)
        valid = abs(np.linalg.det(mat))>1.e-8
        weights = np.linalg.inv(mat[valid])@np.r_[end[:2],1.]
        inside = weights.min(1)>=-1.e-6
        top = (f[valid,:,2]*weights).sum(1)[inside]
        require(len(top)>=2,"vertical sample")
        row["height_gap_at_minus_10_429_deg_mm"] = float(top.min()-end[2])
        print(j,row["tyre"]["min_mm"],row["caps"]["min_mm"],flush=True)
        result.append(row)
    return result


if __name__=="__main__":
    host.LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=HERE,prefix="turn-") as tmp:
            work = Path(tmp).resolve()
            raw,moved = adjust()
            path = work/"4052.glb"
            save(path,raw)
            report = dict(source=digest((ROOT/"CoreDeploy.glb").read_bytes()),offsets_mm=moved,
                          wheels=envelope(path),**read("4052",path))
            save(work/"4052.json",json.dumps(report).encode())
            (work/"full").touch()
            host.blender(HERE/"probe.py",work)
            report = json.loads((work/"4052.json").read_bytes())
            require(not any({**report["boundary_pairs"],**report["travel_samples"]}.values()),"interference")
            OUT.mkdir(exist_ok=True)
            save(OUT/"CoreDeploy.glb",raw)
            save(OUT/"study.json",(json.dumps(report,indent=2)+"\n").encode())
    finally:
        host.LOCK.rmdir()
