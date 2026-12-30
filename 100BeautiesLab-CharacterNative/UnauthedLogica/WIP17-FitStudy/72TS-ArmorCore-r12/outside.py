"""Confirm support extrema and plate contacts for the finished R12 output."""
from rig import *
from scipy.spatial import ConvexHull
import shutil
sys.path.insert(0,str(D.parent/"72TS-Review-r10"))
import engage

def main(work):
    for k in SHA:
        file=D/k/"ball.glb"
        ref=json.loads((D.parent/"72TS-NormalVRM-r11"/k/"fit.json").read_bytes())[k]
        fit=engage.measure(k,file)
        for key in ("contacts","radius_mm","plates"):
            require(fit[key]==ref[key],"seat change")
        _,clearance=engage.analysis(file,fit["contacts"])
        v=verify.File(file)
        exterior=[]
        arm=[]
        for n in v.nodes[1:]:
            r,t=verify.rigid(n)
            m=v.g["meshes"][n["mesh"]]
            for ix in set(p["attributes"]["POSITION"] for p in m["primitives"]):
                pt=(v.array(ix).astype(float)@r.T+t)*1000-C
                if n["name"].startswith("Arm__"):arm.append(pt)
                else:exterior.append(pt)
        original=np.vstack(exterior)
        added=np.vstack(arm)
        hull=ConvexHull(original[norm(original)>173.99])
        inner=float(-hull.equations[:,3].max())
        radius=float(norm(added).max())
        if radius>=inner:
            both=np.vstack([original,added])
            require(np.max(ConvexHull(both).vertices)<len(original),"support outside original hull")
        report=dict(ball=fit["sha"],contacts=len(clearance),pad_discrepancy_mm=max(abs(x) for x in clearance),
                    reference_sphere_in_hull_mm=inner,arm_radius_mm=radius,all_extrema_unchanged=True)
        print(k,report,flush=True)
        save(D/k/"outside.json",(json.dumps(report,indent=2)+"\n").encode())
    host.os.environ["NODE_PATH"]=str(host.MAIL.parent/"72ius-vrm-r01"/"node_modules")
    host.run(shutil.which("node"),"--v8-pool-size=1",D/"validate.cjs")
if __name__=="__main__":execute(main)
