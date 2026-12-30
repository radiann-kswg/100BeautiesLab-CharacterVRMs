"""Rigid pose study. Preserve all r08 interior node motions and the 24 fps timeline."""
from armor import *
from scipy.spatial.transform import Slerp
import tempfile

Z = np.array([0.,0.,1.])
def frame(v,y):
    return np.column_stack([v,y,np.cross(v,y)])


def path(k,spec,anchor):
    name,a,_,lo,hi,_ = spec
    n = anchor/A
    start = C+anchor
    basis = frame(n,radial(a+90))
    if name=="Crown":
        point = np.array([0.,42. if k=="4030" else 113.,510 if k=="4030" else 503])
        matrix = R.from_euler("x",-90,degrees=True).as_matrix()
        keys = [0,12,28,44,62,82,98,102]
        centers = [start,[0,0,425],[0,171,475],[0,212,445],
                   [0,point[1]+60,point[2]+55],[0,point[1]+45,point[2]+50],point,point]
        turns = [0,0,.63,1,1,1,1,1]
    else:
        j = int(next(s for s in name if s.isdigit()))
        beta = 90*j+(45 if k=="4030" else 0)
        u,v = radial(beta),radial(beta+90)
        i = int(name[-1])
        if name.startswith("Shoulder"):
            point = 227*u+397*Z
            direction = frame(u,v)
        if name.startswith("Scissor"):
            sign = -1 if i<2 else 1
            point = 184*u+sign*(72 if i in (1,2) else 83)*v+192.5*Z
            direction = frame(sign*v,-sign*u)
        if name.startswith("Instep"):
            side = i-1
            point = u*(240 if not side else 181)+side*85*v+36*Z
            direction = frame(Z,u if side>=0 else -u)
        if name.startswith("Fender"):
            side = i-1
            point = 212*u+(-5+side*72)*v+(149 if not side else 73)*Z
            direction = frame(Z,v) if not side else frame(side*v,side*Z)
        if name.startswith("Contact"):
            upper = int(name.split("_")[1])
            side = i-1
            point = (204 if not side else 152)*u+side*71*v+(352 if upper else 221)*Z
            angle = beta+side*67
            direction = frame(radial(angle),radial(angle+90))
        matrix = direction@basis.T
        # Move the lower wedges away from the landing pad before lifting them.
        keys = [0,12,30,55,77,97,102]
        radius = 254 if k=="4030" else 270
        spread = radial(a)
        outer = radius*spread+start[2]*Z
        settle = point+(72 if k=="4030" else 93)*u
        centers = [start,outer,outer+Z*(15 if lo>=113 else 55),
                   .54*outer+.46*settle+Z*(70 if lo>=113 else 80),settle,point,point]
        turns = [0,0,0,.32,1,1,1]
        if name.startswith("Contact"):
            centers[3] += 45*Z
        if name.startswith(("Instep","Fender")):
            # Move past the lower shafts on separate lanes before approaching
            # the mounting plane along the panel normal.
            keys = [0,12,30,55,77,90,97,102]
            delta = side*v*(32 if lo==113 else 0)
            centers[4] = settle+delta
            centers.insert(5,point+delta)
            turns.insert(5,1)
            if lo==133:
                # The foot descends 56 mm at F78..92. Keep the transverse
                # armour clear until its sole and ankle have passed.
                keys = [0,12,30,55,77,87,94,97,102]
                centers[4] += 14*u
                centers.insert(5,centers[4])
                turns.insert(5,1)
    frames = np.arange(103)
    idx = np.clip(np.searchsorted(keys,frames,side="right")-1,0,len(keys)-2)
    t = (frames-np.array(keys)[idx])/np.diff(keys)[idx]
    t = t*t*(3-2*t)
    def interp(values):
        x = np.asarray(values)
        return x[idx]+t[:,None]*(x[idx+1]-x[idx])
    p = interp(centers)
    if name.startswith("Instep") and i==0:
        # Pass the outer ankle pin before centering in the neighbouring
        # instep's sector. The other side has a tapered end facing the pin.
        p -= np.interp(frames,[0,87,91,92,94,102],[0,0,16,15,0,0])[:,None]*v
    if name.startswith("Contact"):
        # Hold the outer corners clear of the centre tile during seating.
        p += np.interp(frames,[0,55,77,93,97,102],[0,0,15,15,0,0])[:,None]*side*v
    offset = HERE/k/"seats.json"
    if offset.exists() and "--fit" not in sys.argv:
        close = np.clip((frames-91)/6,0.,1.) if name.startswith("Fender") else np.clip((frames-78)/19,0.,1.)
        if name.startswith("Instep"):
            close = np.clip((frames-94)/5,0.,1.)
        p += (close*close*(3-2*close))[:,None]*np.array(json.loads(offset.read_bytes())[name]["offset"])
    q = Slerp([0.,1.],R.from_matrix([np.eye(3),matrix]))(interp(np.array(turns)[:,None]).ravel()).as_quat()
    clock = np.r_[0.,np.arange(1,103)-.0625,204-(np.arange(102,0,-1)-.0625)]/24
    return np.r_[clock,8.5],np.vstack([p,p[-2::-1],p[0]]),np.vstack([q,q[-2::-1],q[0]])


def read(unit,path):
    v = verify.File(path)
    a = v.motion()
    require(not any(n["name"].startswith("Shell") for n in v.nodes),"old shell")
    times = np.unique(np.concatenate([t for t,x in a.values()]))
    lowest = np.full(len(times),np.inf)
    top = np.full(len(times),-np.inf)
    for n in v.nodes[1:]:
        key = n["name"]
        mesh = v.g["meshes"][n["mesh"]]
        pts = np.vstack([v.array(j) for j in set(p["attributes"]["POSITION"] for p in mesh["primitives"])])*1000
        def values(prop,default):
            if (key,prop) in a:
                t,x = a[key,prop]
                return x[np.maximum(0,np.searchsorted(t,times,"right")-1)]
            return np.tile(n.get(prop,default),(len(times),1))
        p = values("translation",[0,0,0])*1000
        q = values("rotation",[0,0,0,1])
        tr = np.column_stack([p,q])
        changes = tr[np.r_[True,np.any(np.diff(tr,axis=0)!=0,axis=1)]]
        require(np.array_equal(changes,changes[::-1]),key+" round trip")
        up = R.from_quat(q).as_matrix()[:,2,:]
        rot,idx = np.unique(up,axis=0,return_inverse=True)
        z = pts@rot.T
        bot = z.min(0)[idx]+p[:,2]
        if bot.min()<-.001:
            print("floor",key,float(bot.min()),flush=True)
        lowest = np.minimum(lowest,bot)
        top = np.maximum(top,z.max(0)[idx]+p[:,2])
    mid = np.searchsorted(times,4.25,"right")-1
    return dict(sha256=v.sha,height_mm=float(top[mid]),floor_min_mm=float(lowest.min()),
                floor_max_mm=float(lowest.max()),times=len(times),tracks=len(a),frames=205,fps=24)


if __name__=="__main__":
    host.LOCK.mkdir()
    try:
        with tempfile.TemporaryDirectory(dir=HERE,prefix="poses-") as tmp:
            work = Path(tmp).resolve()
            units = [k for k in ("4030","4052") if k in sys.argv] or ["4030","4052"]
            for k in units:
                raw,report = new_core(k,True)
                path = work/(k+".glb")
                save(path,raw)
                report.update(read(k,path))
                print(k,report["floor_min_mm"],report["height_mm"],flush=True)
                save(work/(k+".json"),json.dumps(report,indent=2).encode())
            if "--fit" not in sys.argv:
                (work/"extra").touch()
            if "--full" in sys.argv:
                (work/"full").touch()
            host.blender(HERE/"probe.py",work)
            if "--fit" in sys.argv:
                host.blender(HERE/"fit.py",work)
                for k in units:
                    save(HERE/k/"seats.json",(work/(k+"-seats.json")).read_bytes())
            if "--draft" in sys.argv or "--render" in sys.argv:
                host.run(host.BLENDER,"-b","--factory-startup","--gpu-backend","opengl","-t","1",
                         "--disable-autoexec","--offline-mode","--python-exit-code","1",
                         "-P",HERE/"studio.py","--",work,*sys.argv[1:])
                if "--draft" in sys.argv:
                    root = HERE/("draft-"+sys.argv[-1])
                    root.mkdir()
                    for image in work.glob("????-??.png"):
                        save(root/image.name,image.read_bytes())
            for k in units:
                report = json.loads((work/(k+".json")).read_bytes())
                if "--publish" in sys.argv:
                    require(not any(report["boundary_pairs"].values()),"panel crossings")
                    require(report["floor_min_mm"]>-.001 and abs(report["height_mm"]-
                            (610 if k=="4030" else 600))<.001,"dimensions")
                    if "--full" in sys.argv and not any(report["travel_samples"].values()):
                        save(HERE/k/"CoreDeploy.glb",(work/(k+".glb")).read_bytes())
                        save(HERE/k/"study.json",(json.dumps(report,indent=2)+"\n").encode())
                    if "--render" in sys.argv:
                        save(HERE/k/"guides.json",(work/(k+"-guides.json")).read_bytes())
                        for i in range(1,7):
                            save(HERE/k/f"{i:02}.png",(work/f"{k}-{i:02}.png").read_bytes())
    finally:
        host.LOCK.rmdir()
