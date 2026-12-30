"""72TS4052 r08: correct deployed rolling radius and audit actual saved contacts."""
from pathlib import Path
import csv
import json
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT/"72TS4052-Detail-r07"
sys.path[:0] = [str(HERE.parent), str(OLD), str(ROOT/"72TS-Sweep-Normal-r06")]
import run as host  # single-thread limits, low priority and shared lock
import numpy as np
from wheel import GLB as BEFORE, OUT as PRIOR, PATTERN, build, unpack, pack, require, verify
from check import wheel_chain
import sweep

GLB = "72TS4052-CoreDeploy205-r08.glb"
VRM = "72TS4052-Normal-r08-WIP.vrm"
TOL = .0001  # mm
SOURCE = json.loads((OLD/"checks.json").read_bytes())["readback"]


def selected(name):
    m = PATTERN.fullmatch(name)
    return m is not None and (m[2]=="sole" or m[4]=="4")


def build_files(work):
    source = verify.File(BEFORE)
    require(source.sha==SOURCE["shell"] and verify.File(PRIOR).sha==SOURCE["vrm"],"r07 digest")
    doc, buf = unpack(BEFORE.read_bytes())
    tracks = source.motion()
    clip, = doc["animations"]
    require(len({s["output"] for s in clip["samplers"]})==len(clip["samplers"]), "shared output")
    # The hub runs between 56 and 69 mm while the five-stage radial stack
    # opens. Use its original travel fraction for the last 30 micrometres.
    edited = set()
    for ch in clip["channels"]:
        target = ch["target"]
        node = doc["nodes"][target["node"]]
        name = node["name"]
        if not selected(name):
            continue
        require(target["path"]=="translation",name)
        sampler = clip["samplers"][ch["sampler"]]
        t, old = tracks[name,"translation"]
        th, hub = tracks[name.split("__")[0]+"__tyre","translation"]
        require(np.array_equal(t,th) and len(t)==205,"hub timing")
        lift = (hub[:,2].astype(float)*1000-56)/13
        lift[np.abs(lift)<1.e-6] = 0
        lift[np.abs(lift-1)<1.e-6] = 1
        require(min(lift)==0 and max(lift)==1 and lift[0]==lift[-1]==0,"lift")
        radial = verify.rigid(node)[0][:,2]
        new = build.floats(doc,buf,sampler["output"])
        require(np.array_equal(new,old) and new.flags.writeable,"translation accessor")
        new[:] = old.astype(float)+np.outer(lift*.000030,radial)
        require(np.array_equal(new[lift==0],old[lift==0]),"parked movement")
        edited.add(name)
    require(len(edited)==320,"4 x 16 x (1 spoke + 4 pads)")
    doc["asset"]["generator"] = "72TS4052 r08 / CoreDeploy205 / 69 mm radius"
    (work/GLB).write_bytes(pack(doc,buf))
    template = ROOT/"72TS-Unity-r01/Models/72TS4052-Normal-A/72TS4052-Normal-A-WIP.vrm"
    require(verify.File(template).sha==SOURCE["template"],"template")
    writer, bind = build.skeleton(unpack(template.read_bytes())[0],doc,buf)
    totals = build.skinned(writer,doc,buf,bind)
    require(not totals["source_zero"] and not totals["bind_zero"],"degenerate")
    writer.g["buffers"] = [dict(byteLength=len(writer.buf))]
    writer.g["extensions"]["VRMC_vrm"]["meta"]["version"] = "WIP-TS350-r08-wheel"
    writer.g["asset"]["generator"] = doc["asset"]["generator"]
    (work/VRM).write_bytes(pack(writer.g,writer.buf))


def compare(glb, v):
    old, previous = verify.File(BEFORE),verify.File(PRIOR)
    for key in ("meshes","nodes","animations","materials","images","textures","accessors","bufferViews"):
        require(glb.g[key]==old.g[key],key)
    clip, = glb.g["animations"]
    outputs = {clip["samplers"][c["sampler"]]["output"] for c in clip["channels"]
               if selected(glb.nodes[c["target"]["node"]]["name"])}
    views = {glb.g["accessors"][i]["bufferView"] for i in outputs}
    require(len(views)==320,"output views")
    for i in range(len(glb.g["bufferViews"])):
        require((glb.view(i)!=old.view(i))==(i in views),"unexpected binary change")
    for key in ("materials","textures"):
        require(v.g[key]==previous.g[key],key)
    for key in ("humanoid","expressions"):
        require(v.g["extensions"]["VRMC_vrm"][key]==previous.g["extensions"]["VRMC_vrm"][key],key)
    before, after = previous.motion(),v.motion()
    require(before.keys()==after.keys() and len(after)==988,"tracks")
    diff, count = 0.,0
    for key,(t,x) in after.items():
        prior,y = before[key]
        require(np.array_equal(prior,t),"time change")
        n,kind = key
        if not selected(n):
            require(np.array_equal(x,y),"unexpected change "+n)
            continue
        require(kind=="translation","rotation")
        axis = verify.rigid(next(node for node in v.nodes if node["name"]==n))[0][:,2]
        delta = (x.astype(float)-y)*1000
        dr = delta@axis
        require(np.max(abs(delta-np.outer(dr,axis)))<TOL and
                abs(dr.max()-.03)<TOL and dr.min()>=-TOL and np.all(delta[[0,-1]]==0),n)
        diff = max(diff,float(np.abs(dr-.03*np.clip(
            (after[n.split("__")[0]+"__tyre","translation"][1][:,2].astype(float)*1000-56)/13,0,1)).max()))
        count += 1
    require(count==320 and diff<TOL,"radial stroke")
    return dict(translations=count,unchanged_tracks=len(after)-count,max_stroke_error_mm=diff)


def contact(work,v,glb):
    # Read all wheel vertices from the actual VRM skin, and independently
    # intersect the GLB's indexed, downward-facing tread flats with the floor.
    parts,_,_ = verify.geometry(v)
    ids = sorted(parts)
    names = [v.nodes[i]["name"] for i in ids]
    times,p,r = sweep.evaluate(v,ids)
    def points(i):
        return np.vstack([x for x,_ in parts[ids[i]]])*1000
    def floor(i):
        vertices = points(i).reshape(-1,3)
        require(abs(r[:,i]-r[0,i]).max()<1.e-7,"wheel or landing turns")
        return p[:,i,2]+(vertices@r[0,i,2]).min()
    def normal_minimum(doc, name):
        node = next(n for n in doc.nodes if n["name"]==name)
        t,x = doc.motion()[name,"translation"]
        c = x[np.searchsorted(t,102/24,"right")-1].astype(float)*1000
        rot,_ = verify.rigid(node)
        faces = np.vstack([doc.array(b["attributes"]["POSITION"])[doc.array(b["indices"]).reshape(-1,3)]
                           for b in doc.g["meshes"][node["mesh"]]["primitives"]])
        faces = faces.astype(float)@rot.T*1000+c
        z = faces[:,:,2]
        flat = faces[np.max(abs(z),axis=1)<TOL]
        area = np.abs(np.cross(flat[:,1]-flat[:,0],flat[:,2]-flat[:,0])[:,2]).sum()/2
        return float(z.min()),float(area)
    central = floor(names.index("Landing__pad"))
    feet = np.column_stack([floor(names.index(f"Landing__{j}__foot")) for j in range(4)])
    wheels, detail = [],[]
    prev = verify.File(BEFORE)
    for j in range(4):
        prefix = f"Wheel{j}__"
        group = [i for i,n in enumerate(names) if n.startswith(prefix)]
        series = np.min([floor(i) for i in group],axis=0)
        wheels.append(series)
        pad = prefix+"sole8__3"
        i = names.index(pad)
        orig,_ = normal_minimum(prev,pad)
        now,area = normal_minimum(glb,pad)
        hub = names.index(prefix+"tyre")
        full = abs(p[:,hub,2]-69)<TOL
        require(full.any() and np.all((abs(series)<TOL)==full) and
                np.max(abs(floor(i)[full]))<TOL and abs(now)<TOL and
                abs(orig-.03)<TOL and area>100,"wheel contact "+pad)
        # The bottom flats also have to be present in the skinned model.
        tri = points(i)@r[0,i].T+p[full,i][0]
        flats = tri[np.max(abs(tri[:,:,2]),axis=1)<TOL]
        skin_area = np.abs(np.cross(flats[:,1]-flats[:,0],flats[:,2]-flats[:,0])[:,2]).sum()/2
        require(abs(skin_area-area)<.01,"surface mismatch")
        detail.append(dict(part=pad,original_glb_mm=orig,new_glb_mm=now,flat_mm2=area,
                           vrm_flat_mm2=float(skin_area),vrm_min_mm=float(series.min()),
                           max_abs_full_vrm_mm=float(abs(floor(i)[full]).max())))
    wheels = np.column_stack(wheels)
    on = (abs(wheels)<TOL).all(axis=1)
    support = (abs(feet)<TOL).all(axis=1)
    require(abs(central).max()<TOL and min(feet.min(),wheels.min())>-TOL,"floor")
    require(np.all((abs(wheels)<TOL)==on[:,None]),"uneven wheels")
    # Require an overlap of both supports on both transitions. In the stowed
    # state and during the shell opening, only the fixed pad is required.
    at = np.flatnonzero(on)
    a,b = int(at[0]),int(at[-1])
    require(on[a:b+1].all() and support[a] and support[b] and
            support[a-1] and support[b+1] and not support[len(times)//2],"handover")
    data = np.column_stack([times,wheels,feet,central])
    with (work/"ground.csv").open("w",encoding="utf8",newline="") as f:
        csvout = csv.writer(f,lineterminator="\n")
        csvout.writerow(["step_s",*[f"wheel{j}_mm" for j in range(4)],
                         *[f"foot{j}_mm" for j in range(4)],"pad_mm"])
        csvout.writerows([[f"{n:.10f}" for n in row] for row in data])
    return dict(tolerance_mm=TOL,wheels=detail,step_times=len(times),
                four_wheels_keys=len(at),first_s=float(times[a]),until_s_exclusive=float(times[b+1]),
                shared_support_keys=int((support & on).sum()),fixed_pad_error_mm=float(abs(central).max()))


def audit(work):
    build_files(work)
    verify.GLB = work
    info = verify.inspect(work/VRM,"4052")
    require(2*info["closed_radius_mm"]<=349.864,"diameter")
    v,g = verify.File(work/VRM),verify.File(work/GLB)
    report = dict(original_glb=SOURCE["shell"],original_vrm=SOURCE["vrm"],readback=info,
                  comparison=compare(g,v),support=wheel_chain(v,v.motion()),ground=contact(work,v,g))
    # The unchanged shared sweep expects a legacy filename. Stage a private
    # byte-for-byte copy with the r08 digest only inside this temporary run.
    sweep.SOURCE = work/"input"
    sweep.SOURCE.mkdir()
    (sweep.SOURCE/"72TS4052-Normal-r06-WIP.vrm").write_bytes((work/VRM).read_bytes())
    (sweep.SOURCE/"readback.json").write_text(json.dumps({"4052":{"vrm":v.sha}}),"utf8")
    sweep.run(work,"4052",-23,272)
    (work/"checks.json").write_text(json.dumps(report,indent=2)+"\n","utf8",newline="\n")


if __name__=="__main__":
    require((host.MAIL/"main-ready.txt").is_file() and host.BLENDER.is_file(),"not ready")
    host.LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=HERE,prefix="check-") as tmp:
            work = Path(tmp).resolve()
            require(work.parent==HERE,"temporary path")
            audit(work)
            host.blender(HERE/"gpu4052.py",work)
            files = [GLB,VRM,"ground.csv","checks.json"]
            for name in files:
                dest = HERE/name
                require(not dest.exists() or dest.read_bytes()==(work/name).read_bytes(),name+" differs")
            for name in files:
                if not (HERE/name).exists():
                    with (HERE/name).open("xb") as f:
                        f.write((work/name).read_bytes())
    finally:
        host.LOCK.rmdir()
