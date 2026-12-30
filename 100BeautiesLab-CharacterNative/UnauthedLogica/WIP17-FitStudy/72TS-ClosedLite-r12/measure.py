"""Closed-transfer GLB regression against r12. Use Windows Python 3.12, one shared lock."""
from ball import *
sys.path.insert(0,str(R12))
import rig

def compare_mesh(model):
    out,skin,uvs=[],[],[]
    for n in model.nodes[1:]:
        name=n["name"]
        r,t=verify.rigid(n)
        for mat,x,f,uv in geometry(model,n):
            pt=x@r.T+t*1000-C
            keep=np.full(len(f),name.startswith("Landing__") or name=="Head__Plaque")
            if name.startswith("Armor__"):
                keep=np.linalg.norm(pt,axis=1)[f].max(1)>173.71
            y=np.zeros((len(f),3,4),"f")
            y[:,:,:3]=pt[f]
            y[:,:,3]=1+mat+50*keep[:,None]
            out.append(y)
            skin.append(y[keep])
            if uv is not None:uvs.append((pt[f].tobytes(),uv[f].tobytes()))
    return np.vstack(out).reshape(-1,4),np.vstack(skin),uvs

def audit(k,folder,model,stats):
    v=object.__new__(rig.Model)
    v.mesh=[]
    names=[]
    r,p=[],[]
    arm=[]
    for i,n in enumerate(model.nodes[1:]):
        name=n["name"]
        names.append(name)
        a,t=verify.rigid(n)
        r.append(a)
        p.append(t*1000)
        block=np.vstack([x[f] for m,x,f,u in geometry(model,n)])
        v.mesh.append(block)
        if name.startswith("Arm__"):
            w=np.empty((len(block),3,4),"f")
            w[:,:,:3]=block
            w[:,:,3]=i
            arm.append(w)
    assert len(arm)==stats["arm_nodes"] and len(np.vstack(arm))==stats["arm_triangles"]
    v.p=np.array(p)[None]
    v.r=np.array(r)[None]
    v.prepare(folder)
    np.savez(folder/"rig.npz",arms=np.vstack(arm),names=names)
    host.blender(D/"static_gpu.py",folder)
    result=json.loads((folder/"audit.json").read_bytes())
    assert not result["crossings"],result
    return result

def records(f):
    return np.ascontiguousarray(f,dtype="<f4").view(np.dtype((np.void,4*f.shape[1]))).ravel()

def test(k,folder):
    stats=compact(k,folder)
    f=folder/"ball.glb"
    original=verify.File(R12/k/"ball.glb")
    lite=verify.File(f)
    for key in ("nodes","materials","textures","samplers"):
        assert lite.g[key]==original.g[key]
    assert all(lite.view(q["bufferView"])==original.view(p["bufferView"]) for p,q in zip(original.g["images"],lite.g["images"]))
    base,s1,uv1=compare_mesh(original)
    test,s2,uv2=compare_mesh(lite)
    assert uv1==uv2 and len(test)==3*stats["total"]
    ref=base.reshape(-1,12)
    cur=test.reshape(-1,12)
    exact=np.isin(records(cur),records(ref))
    assert exact[cur[:,3]<50].all()
    assert np.isin(records(ref[sorted(anchors(k))]),records(cur)).all()
    print(k,"exact",int(exact.sum()),"seats OK",flush=True)
    edge=ConvexHull(s1[:,:,:3].reshape(-1,3).astype(float))
    inner=float(-edge.equations[:,3].max())
    vertices=s1[:,:,:3].reshape(-1,3)[edge.vertices]
    missing=int((~np.isin(records(vertices),records(s2[:,:,:3].reshape(-1,3)))).sum())
    print("outer hull",len(vertices),"lost",missing,flush=True)
    assert missing==0 and np.isin(records(test[:,:3]),records(base[:,:3])).all()
    for data in (base,test):
        assert np.linalg.norm(data[data[:,3]<50,:3],axis=1).max()<inner
    measured=engage.measure(k,f)
    old=json.loads((D.parent/"72TS-NormalVRM-r11"/k/"fit.json").read_bytes())[k]
    assert measured["contacts"]==old["contacts"] and measured["radius_mm"]==old["radius_mm"]
    _,gaps=engage.analysis(f,measured["contacts"])
    assert max(abs(x) for x in gaps)<.0001
    audit_data=audit(k,folder,lite,stats)
    np.savez(folder/"vis.npz",original=base,lite=test)
    dock=D.parent/"72TS-BodyDock-r12"/k
    assembly=json.loads((dock/"build.json").read_bytes())
    binary=(dock/"dock.glb").read_bytes()
    assert digest(binary)==assembly["glb"]
    g=json.loads(binary[20:20+int.from_bytes(binary[12:16],"little")])
    def tris(n):
        if "mesh" not in n:return 0
        return sum(g["accessors"][p["indices"]]["count"]//3 for p in g["meshes"][n["mesh"]]["primitives"])
    fixed=sum(tris(n) for n in g["nodes"] if n.get("name")!="Transfer__Core")
    est=fixed+stats["total"]
    return dict(counts=stats,dock_glb=assembly["glb"],body_dock=fixed,estimated_total=est,reserve_r12=250000-est,budget=BUDGET[k],input=original.sha,
                sha256=lite.sha,ball=lite.sha,exact_faces=int(exact.sum()),hull_inscribed_mm=inner,hull_vertices=len(vertices),
                contact_error_mm=float(max(abs(x) for x in gaps)),pads=len(gaps),audit=audit_data)

def run(work):
    result={}
    for k in SOURCE:
        d=work/k
        d.mkdir()
        result[k]=test(k,d)
    host.blender(D/"compare.py",work)
    host.os.environ["NODE_PATH"]=str(host.MAIL.parent/"72ius-vrm-r01"/"node_modules")
    host.run(shutil.which("node"),"--v8-pool-size=1",D/"validate.cjs",work)
    for k,row in result.items():
        src=work/k
        v=json.loads((src/"difference.json").read_bytes())
        row["views"]=v["totals"]
        assert row["reserve_r12"]>=0
        out=(D/"review"/"ranked" if "--preview" in sys.argv else D)/k
        out.mkdir(exist_ok=True,parents=True)
        save(out/"study.json",(json.dumps(row,indent=2)+"\n").encode())
        for fn in ("ball.glb","difference.json"):
            save(out/fn,(src/fn).read_bytes())

if __name__=="__main__":execute(run)
