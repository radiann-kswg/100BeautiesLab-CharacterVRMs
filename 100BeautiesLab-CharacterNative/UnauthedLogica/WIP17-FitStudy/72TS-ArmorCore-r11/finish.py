"""Build one r11 pair without modifying the r10 files. 24 fps, dimensions in mm."""
from pathlib import Path
import sys
import json
import tempfile
from copy import deepcopy
from collections import Counter
sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent
OLD = BASE.parent/"72TS-ArmorCore-r10"
sys.path.insert(0,str(OLD))
from armor import host,build,verify,require,digest,pack,save,np,C,layouts
from deploy import read
from skin import detail

HASH = {"4030":"164fbfe267dfe0d9ef0f6ce688623d1e537dca8cd50ced45734c45789eeaf408",
        "4052":"224424a46b63ea80d37331f427bc3cb3ae5ad2cae559232a37e3d1bb2a7a15e1"}


def create(k,folder):
    original = OLD/k/("rolling/CoreDeploy.glb" if k=="4052" else "CoreDeploy.glb")
    src = verify.File(original)
    require(src.sha==HASH[k],"source revision")
    g = deepcopy(src.g)
    g.update(accessors=[],bufferViews=[])
    g["asset"]["generator"] = "72TS"+k+" / two-level armor r11"
    w = build.Writer(g)
    for im in g["images"]:
        im["bufferView"] = w.blob(src.view(im["bufferView"]))
    clip, = g.pop("animations")
    lookup = {x[0]:x for x in layouts(k)}
    stats = Counter()
    def primitives(v,colors,uv=None):
        result = []
        for m,f in sorted(colors.items()):
            ids,index = np.unique(np.asarray(f,dtype=int).ravel(),return_inverse=True)
            a = dict(POSITION=w.array(.001*v[ids],limits=True))
            if m==16:
                a["TEXCOORD_0"] = w.array(uv[ids])
            result.append(dict(attributes=a,indices=w.array(index.reshape(-1,1),5123),material=int(m)))
        return result
    if k=="4052":
        from tires import shoe,adjust
    for n in g["nodes"][1:]:
        name = n["name"]
        mesh = g["meshes"][n["mesh"]]
        ps = mesh["primitives"]
        if name.startswith("Armor__"):
            key = name[7:]
            spec = lookup.pop(key)
            v = src.array(ps[0]["attributes"]["POSITION"]).astype(float)*1000
            uv = next((src.array(p["attributes"]["TEXCOORD_0"]) for p in ps if p["material"]==16),None)
            fs = {p["material"]:src.array(p["indices"]).astype(int).reshape(-1,3) for p in ps}
            anchor = np.asarray(n["translation"])*1000-C
            pts,f = detail(spec,v,fs,anchor,stats)
            mesh["primitives"] = primitives(pts,f,uv)
            stats["panels"] += 1
        elif k=="4052" and "__sole" in name:
            mesh["primitives"] = primitives(*shoe(name))
            stats["sole_parts"] += 1
        else:
            for p in ps:
                p["indices"] = w.array(src.array(p["indices"]),5125)
                p["attributes"] = {key:w.array(src.array(ix),limits=key=="POSITION")
                                   for key,ix in p["attributes"].items()}
    require(not lookup,"panel count")
    g["buffers"][0]["byteLength"] = len(w.buf)
    ball = pack(g,w.buf)
    save(folder/"ball.glb",ball)
    g["animations"] = [clip]
    for s in clip["samplers"]:
        s["input"] = w.array(src.array(s["input"]),limits=True)
        s["output"] = w.array(src.array(s["output"]))
    if k=="4052":
        adjust(src,w,clip)
    g["buffers"][0]["byteLength"] = len(w.buf)
    path = folder/(k+".glb")
    save(path,pack(g,w.buf))
    v = verify.File(path)
    b = verify.File(folder/"ball.glb")
    require(b.nodes==v.nodes==src.nodes and b.g["materials"]==src.g["materials"],"identity")
    require(b.g["meshes"]==v.g["meshes"] and v.b.startswith(b.b),"static copy")
    # The pole fan is serialized first. Compare the serial triangles by UV,
    # independent of face order, and check the unchanged badge in model space.
    def marks(model):
        def prim(name):
            n = next(n for n in model.nodes if n["name"]==name)
            return model.g["meshes"][n["mesh"]]["primitives"]
        serial, = [p for p in prim("Armor__Crown") if p["material"]==16]
        ind = model.array(serial["indices"]).reshape(-1,3)
        tex = model.array(serial["attributes"]["TEXCOORD_0"])[ind].reshape(-1,6)
        xyz = model.array(serial["attributes"]["POSITION"])[ind].reshape(-1,9)
        order = np.lexsort(tex.T)
        plaque = [(p["material"],model.array(p["attributes"]["POSITION"])[model.array(p["indices"])].tobytes())
                  for p in prim("Head__Plaque")]
        return tex[order],xyz[order],plaque,[model.view(q["bufferView"]) for q in model.g["images"]]
    uv0,x0,logo0,im0 = marks(src)
    uv1,x1,logo1,im1 = marks(v)
    require(logo0==logo1 and im0==im1 and np.array_equal(uv0,uv1)
            and abs(x0-x1).max()<.00000005,"markings")
    a = v.motion()
    old = src.motion()
    changed = []
    for key,(t,x) in a.items():
        u,y = old.get(key,(None,None))
        if not (np.array_equal(x,y) and np.array_equal(t,u)):
            require("__sole" in key[0],"motion "+str(key))
            changed.append(key)
    require(old.keys()<=a.keys(),"lost tracks")
    ts = np.unique(np.concatenate([t for t,x in a.values()]))
    ix = np.searchsorted(ts,np.arange(205)/24,"right")-1
    for t,x in a.values():
        z = x[np.maximum(0,np.searchsorted(t,ts,"right")-1)]
        q = z[ix]
        require(np.array_equal(q,q[::-1]) and np.array_equal(q[np.ceil(ts*24-1.e-6).astype(int)],z),"round trip")
    radius,panel,low = 0.,0.,100.
    for n in b.nodes[1:]:
        rot,pos = verify.rigid(n)
        for p in b.g["meshes"][n["mesh"]]["primitives"]:
            x = b.array(p["attributes"]["POSITION"]).astype(float)
            f = b.array(p["indices"]).reshape(-1,3)
            stats["triangles"] += len(f)
            y = (x@rot.T+pos)*1000
            r = float(np.linalg.norm(y-C,axis=1).max())
            radius = max(radius,r)
            low = min(low,float(y[:,2].min()))
            if n["name"].startswith("Armor__"):
                panel = max(panel,r)
    stats["nodes_excluding_root"] = len(v.nodes)-1
    report = dict(counts=dict(stats),base=src.sha,ball=b.sha,closed_radius_mm=radius,
                  armor_radius_mm=panel,closed_low_mm=low,adjusted_sole_tracks=len(changed),**read(k,path))
    print(k,report,flush=True)
    require(panel<=174.9 and radius<=174.932 and abs(low)<.0005,"envelope")
    require(stats["triangles"]<=300000 and abs(report["floor_min_mm"])<.0005 and
            abs(report["floor_max_mm"])<.0005 and abs(report["height_mm"]-(610 if k=="4030" else 600))<.001,"limits")
    if k=="4052":
        from tires import verify_wheels
        report.update(verify_wheels(v,path,folder))
    save(folder/(k+".json"),json.dumps(report).encode())


if __name__=="__main__":
    unit = sys.argv[1]
    require(unit in HASH and (host.MAIL/"main-ready.txt").exists(),"unit or ready signal")
    host.LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=BASE,prefix="build-") as tmp:
            work = Path(tmp).resolve()
            create(unit,work)
            if "--check-only" not in sys.argv:
                (work/"full").touch()
                host.blender(OLD/"probe.py",work)
                report = json.loads((work/(unit+".json")).read_bytes())
                crossings = {**report["boundary_pairs"],**report["travel_samples"]}
                require(len(crossings)==103 and not any(crossings.values()),"armor interference")
                dst = BASE/unit
                dst.mkdir(exist_ok=True)
                for a,b in [("ball.glb","ball.glb"),(unit+".glb","CoreDeploy.glb"),(unit+".json","study.json")]:
                    save(dst/b,(work/a).read_bytes())
    finally:
        host.LOCK.rmdir()
