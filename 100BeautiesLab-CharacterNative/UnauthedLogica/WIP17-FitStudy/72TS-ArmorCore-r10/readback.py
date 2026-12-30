"""Prove that every saved STEP pose occurs in the 205 samples, including the reverse run."""
from armor import HERE, host, source, save, json, np, verify, require, digest


def check(k,rolling=False):
    root = HERE/k/"rolling" if rolling else HERE/k
    study = json.loads((root/"study.json").read_bytes())
    motion = verify.File(root/"CoreDeploy.glb")
    closed = verify.File(HERE/k/"ball.glb")
    prior = source(k)
    input_sha = verify.File(HERE/k/"CoreDeploy.glb").sha if rolling else prior.sha
    require(study["sha256"]==motion.sha and study["source"]==input_sha,"sources")
    require(closed.sha==json.loads((HERE/k/"ball.json").read_bytes())["sha256"],"closed")
    require(motion.nodes==closed.nodes,"closed rig")
    for i in range(len(motion.g["meshes"])):
        a,b = [model.g["meshes"][i]["primitives"] for model in (motion,closed)]
        require(len(a)==len(b),"pieces")
        for x,y in zip(a,b):
            require(x["material"]==y["material"] and x["attributes"].keys()==y["attributes"].keys(),"attributes")
            for j,h in [(x["indices"],y["indices"])]+[(v,y["attributes"][tag]) for tag,v in x["attributes"].items()]:
                require(np.array_equal(motion.array(j),closed.array(h)),"same panel")
    require(motion.g["materials"]==closed.g["materials"] and all(
            motion.view(a["bufferView"])==closed.view(b["bufferView"])
            for a,b in zip(motion.g["images"],closed.g["images"])),"same markings")
    a = motion.motion()
    base = prior.motion()
    for key,(t,x) in base.items():
        if key[0].startswith("Shell"):
            continue
        u,y = a[key]
        require(np.array_equal(t,u) and np.array_equal(x,y),"interior motion")
    clock = np.arange(205)/24
    ts = np.unique(np.concatenate([t for t,x in a.values()]))
    require(ts[-1]==8.5 and len(ts)==study["times"],"time base")
    keys = np.searchsorted(ts,clock,"right")-1
    lookup = np.clip(np.ceil(ts*24-1.e-6).astype(int),0,204)
    changing = np.zeros(len(ts)-1,bool)
    for (name,tag),(t,x) in a.items():
        values = x[np.maximum(0,np.searchsorted(t,ts,"right")-1)]
        changing |= np.any(values[1:]!=values[:-1],axis=1)
        frames = values[keys]
        require(np.array_equal(frames,frames[::-1]),"reverse")
        require(np.array_equal(frames[lookup],values),"between-frame pose")
        n = next(item for item in motion.nodes if item["name"]==name)
        require(np.max(abs(n.get(tag,[0,0,0,1] if tag=="rotation" else [0,0,0])-frames[0]))<1.e-6,"rest pose")
    tested = {**study["boundary_pairs"],**study["travel_samples"]}
    require(set(map(int,tested))==set(range(103)) and not any(tested.values()),"probe")
    result = dict(closed=closed.sha,core=motion.sha,source=input_sha,times=len(ts),
                  states=int(1+changing.sum()),tested_outbound=103,symmetric_frames=205,
                  armor_boundary_intersections=0,interior_tracks_unchanged=len([key for key in base if not key[0].startswith("Shell")]),
                  pictures={p.name:digest(p.read_bytes()) for p in sorted(root.glob("0?.png"))})
    if rolling:
        del result["pictures"]
        first = verify.File(HERE/k/"CoreDeploy.glb").motion()
        diff = [name for (name,path),(t,x) in a.items() if not np.array_equal(x,first[name,path][1])]
        require(sorted(diff)==sorted(study["offsets_mm"]),"adjusted parts")
    else:
        require(len(result["pictures"])==6,"pictures")
    save(root/"readback.json",(json.dumps(result,indent=2)+"\n").encode())
    print(k,result["states"],result["core"],flush=True)


if __name__=="__main__":
    host.LOCK.mkdir()
    try:
        for unit in ("4030","4052"):
            check(unit)
        if (HERE/"4052/rolling/CoreDeploy.glb").is_file():
            check("4052",True)
    finally:
        host.LOCK.rmdir()
