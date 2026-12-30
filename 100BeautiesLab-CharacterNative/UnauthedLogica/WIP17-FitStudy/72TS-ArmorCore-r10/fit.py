"""Approach each deployed mounting surface along its normal. Store rigid offsets only."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
from probe import decode,BVHTree,np,json
root = Path(sys.argv[sys.argv.index("--")+1])
for k in ("4030","4052"):
    _,world = decode(root/(k+".glb"))
    body,panels = {},{}
    for name,v,f,_,_ in world(102):
        (panels if name.startswith("Armor__") else body).setdefault(name,[]).append(v[f])
    def tree(v,f):
        return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
    vertices = np.vstack([np.vstack(v) for v in body.values()]).reshape(-1,3)
    fixed = tree(vertices,np.arange(len(vertices)).reshape(-1,3).tolist())
    tags = np.repeat(list(body),[len(np.vstack(v)) for v in body.values()])
    results,placed = {},[]
    def rank(name):
        if name.startswith("Armor__Scissor"):
            return 1 if name[-1] in "12" else 2
        return int(name.startswith(("Armor__Instep","Armor__Fender","Armor__Contact")) and name[-1]!="1")
    for name in sorted(panels,key=rank):
        key = name[7:]
        pts = np.vstack(panels[name]).reshape(-1,3)
        f = np.arange(len(pts)).reshape(-1,3).tolist()
        way = np.array([0.,-1.,0.])
        if key!="Crown":
            j = int(next(x for x in key if x.isdigit()))
            angle = 90*j+(45 if k=="4030" else 0)
            i = int(key[-1])
            if key.startswith("Scissor"):
                angle += 90 if i>=2 else -90
            if key.startswith("Contact"):
                angle += (i-1)*67
            if key.startswith("Fender"):
                angle += 90*(i-1)
            phi = np.radians(angle)
            way = -np.array([np.cos(phi),np.sin(phi),0.])
            if key.startswith("Instep") or key.startswith("Fender") and i==1:
                way = -np.array([0.,0.,1.])
        def hit(x):
            tmp = tree(pts+way*x,f)
            body_hits = tmp.overlap(fixed)
            if body_hits:
                return str(tags[body_hits[0][1]])
            for part,t in placed:
                if tmp.overlap(t):
                    return part
            return ""
        best = ""
        start = 0.
        while hit(start) and start>-24.:
            start -= 1.
        if hit(start):
            raise ValueError("obstructed "+key)
        high = min(55.,pts[:,2].min()-.02) if way[2]<0 else 55.
        low = start
        for step in np.arange(start+.75,high,.75):
            found = hit(step)
            if found:
                high = step
                best = found
                break
            low = step
        if best:
            for _ in range(12):
                mid = (low+high)*.5
                found = hit(mid)
                if found:
                    high,best = mid,found
                else:
                    low = mid
            amount = low-.005
        else:
            amount = start
        shift = amount*way
        placed.append((name,tree(pts+shift,f)))
        results[key] = dict(offset=shift.tolist(),seat=best)
        if not best or key=="Crown" or j==0:
            print(k,key,round(amount,3),best,flush=True)
    (root/(k+"-seats.json")).write_text(json.dumps(results,indent=2)+"\n","utf8",newline="\n")
