"""Rotate the marked centre of the crown during deployment. Rigid STEP clip, metres."""
import sys,os,json,tempfile,shutil
from pathlib import Path
from copy import deepcopy
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
W=D.parent
SRC=W/"72TS-Smooth-r13"
BASE=W/"72TS-ArmorCore-r12"
sys.path.insert(0,str(BASE))
from rig import host,verify,build,pack,digest,Model,np,Rotation,cKDTree
sys.path.insert(0,str(W/"72TS-NormalVRM-r11"))
from export import check_pair,check_armor,bind_gpu_buffers,store
CROWN="Armor__Crown"
DIAL="Dial__Serial"
HASH={"4030":"49c7c7c66b452e3f6165e96e345f454ca036f671a5e5e12d49711332fdbf39a3",
      "4052":"ca73c2688e585a64f07cd3658468c4be56a0100da303b477b4dc2ebded2fd5cb"}

def separate(src):
    g=deepcopy(src.g)
    nodes=g["nodes"]
    parent=next(i for i,n in enumerate(nodes) if n["name"]==CROWN)
    idx=parent+1
    plate=nodes[parent]
    mesh=g["meshes"][plate["mesh"]]
    prim=mesh["primitives"].pop()
    assert prim["material"]==16 and g["materials"][16]["name"]=="Serial"
    assert g["accessors"][prim["indices"]]["count"]==4752*3
    nodes.insert(idx,dict(plate,name=DIAL,mesh=len(g["meshes"])))
    g["meshes"].append(dict(name=DIAL,primitives=[prim]))
    nodes[0]["children"]=list(range(1,len(nodes)))
    g["asset"]["generator"]="72TS r14 serial dial"
    return g,idx

def rotate(src,folder):
    g,idx=separate(src)
    clip,=g["animations"]
    w=build.Writer(g)
    w.buf=bytearray(src.b)
    # The dial has 144 repeated sectors. Round to an integer number of sectors
    # to keep the circular seam coincident at every displayed STEP pose.
    t=np.clip((np.arange(103)-8)/40.,0,1)
    sectors=np.rint(72*t*t*(3-2*t)).astype(int)
    step=np.r_[sectors,sectors[-2::-1],0]
    channels={}
    for c in clip["channels"]:
        target=c["target"]
        if target["node"]==idx-1:
            channels[target["path"]]=clip["samplers"][c["sampler"]]
        if target["node"]>=idx:target["node"]+=1
    for path in ("translation","rotation"):
        sam=deepcopy(channels[path])
        if path=="rotation":
            data=src.array(sam["output"])
            q=(Rotation.from_quat(data)*Rotation.from_euler("z",step[:,None]*2.5,degrees=True)).as_quat()
            q[step==0]=data[step==0]
            assert (np.sum(q[:-1]*q[1:],axis=1)>.99).all()
            sam["output"]=w.array(q)
        clip["channels"].append(dict(sampler=len(clip["samplers"]),target=dict(node=idx,path=path)))
        clip["samplers"].append(sam)
    g["buffers"][0]["byteLength"]=len(w.buf)
    store(folder/"CoreDeploy.glb",pack(g,w.buf))
    return step

def vrm(k,path,folder):
    # Bind at F102 using the standard 72TS template, now with a separate serial bone.
    g,buf=build.unpack(path.read_bytes())
    names=check_armor(g,k)
    prefix="72TS"+k+"-Normal-A"
    template=(W/"72TS-Unity-r01"/"Models"/prefix/(prefix+"-WIP.vrm")).read_bytes()
    assert digest(template)==build.TEMPLATES[k]
    w,bind=build.skeleton(build.unpack(template)[0],g,buf)
    counts=build.skinned(w,g,buf,bind)
    assert not counts["source_zero"] and not counts["bind_zero"]
    bind_gpu_buffers(w.g)
    w.g["buffers"]=[dict(byteLength=len(w.buf))]
    w.g["extensions"]["VRMC_vrm"]["meta"]["version"]="WIP-TS350-r14"
    w.g["asset"]["generator"]="72TS normal / serial dial / r14"
    dest=folder/("72TS"+k+"-Normal-r14-WIP.vrm")
    store(dest,pack(w.g,w.buf))
    stats=verify.inspect(dest,k,source=path,serial_nodes=(DIAL,))
    assert stats["parts"]==len(names) and stats["triangles"]==sum(counts.values())
    v=verify.File(dest)
    assert [n["name"] for n in v.nodes[20:20+len(names)]]==names
    stats.update(input_revision="r14",armor=sum(s.startswith("Armor__") for s in names),
                 material_triangles=counts,unity_checked=False)
    store(folder/"readback.json",stats)
    return stats,v

def test(k,folder):
    parent=SRC/k
    source=verify.File(parent/"CoreDeploy.glb")
    base=verify.File(BASE/k/"ball.glb")
    prev=json.loads((parent/"support.json").read_bytes())
    assert source.sha==prev["motion"]==HASH[k] and base.sha==prev["ball"]
    assert prev["vrm"]==digest((parent/("72TS"+k+"-Normal-r13-WIP.vrm")).read_bytes())
    assert not prev["audit"]["crossings"]
    static,idx=separate(base)
    store(folder/"ball.glb",pack(static,base.b))
    step=rotate(source,folder)
    motion=folder/"CoreDeploy.glb"
    check_pair(k,motion,folder/"ball.glb")
    obj=Model(k,motion)
    target=obj.v
    assert target.b.startswith(source.b)
    assert obj.index[DIAL]==idx-1
    a,b=source.motion(),target.motion()
    assert b.keys()-a.keys()=={(DIAL,"translation"),(DIAL,"rotation")}
    for key,(t,x) in a.items():
        assert np.array_equal(t,b[key][0]) and np.array_equal(x,b[key][1])
    times=np.unique(np.concatenate([t for t,x in b.values()]))
    assert len(times)==237
    for key in ("rotation","translation"):
        t,x=b[DIAL,key]
        assert np.array_equal(t,a[CROWN,key][0]) and np.array_equal(x[:205],x[:205][::-1])
        assert np.array_equal(x[[0,204,205]],a[CROWN,key][1][[0,204,205]])
        assert np.array_equal(x[np.searchsorted(t,times,"right")-1],x[np.ceil(times*24-1.e-6).astype(int)])
    assert np.array_equal(b[DIAL,"translation"][1],a[CROWN,"translation"][1])
    # Equal winding and corner correspondence under each sector permutation.
    prim=target.g["meshes"][target.nodes[idx]["mesh"]]["primitives"][0]
    pts=target.array(prim["attributes"]["POSITION"]).astype(float)*1000
    uv=target.array(prim["attributes"]["TEXCOORD_0"]).astype(float)
    faces=target.array(prim["indices"]).reshape(-1,3)
    fit=np.linalg.lstsq(np.c_[pts,np.ones(len(pts))],uv,rcond=None)[0][:3]
    assert fit[0,0]>0 and fit[1,1]<0 and max(abs(fit[1,0]),abs(fit[0,1]))<1.e-8
    tree=cKDTree(pts)
    def tri_keys(f):
        return np.sort((f.astype(np.int64)@np.array([len(pts)**2,len(pts),1])))
    reference=tri_keys(faces)
    err=0.
    p=obj.index[DIAL]
    rows=[]
    for f in range(103):
        local=obj.r[f,p-1].T@obj.r[f,p]
        delta,ix=tree.query(pts@local.T,workers=1)
        assert len(np.unique(ix))==len(pts)
        assert np.array_equal(tri_keys(ix[faces]),reference)
        err=max(err,float(delta.max()))
        rows.append(dict(frame=f,local_deg=float(step[f]*2.5),right=obj.r[f,p,:,0].tolist(),
                         up=obj.r[f,p,:,1].tolist(),outward=obj.r[f,p,:,2].tolist()))
    assert err<.0001,err
    assert np.allclose(obj.r[0,p],np.eye(3)) and np.allclose(obj.r[102,p],np.array([[-1,0,0],[0,0,1],[0,1,0]]))
    mounts=json.loads((parent/"mounts.json").read_bytes())
    for row in mounts:
        for face in row["faces"]:
            assert obj.parts[face]!=p
    print(k,"clock, direction and face order OK",err,flush=True)
    # Test the dial against all other parts by placing it last in the audit only.
    seq=[j for j in range(len(obj.mesh)) if j!=p]+[p]
    obj.mesh=[obj.mesh[j] for j in seq]
    obj.p=obj.p[:,seq]
    obj.r=obj.r[:,seq]
    obj.prepare(folder)
    probes=np.empty((len(faces),3,4),"f")
    probes[:,:,:3]=obj.mesh[-1]
    probes[:,:,3]=len(seq)-1
    np.savez(folder/"rig.npz",arms=probes,names=[obj.names[j] for j in seq])
    host.blender(BASE/"check_gpu.py",folder)
    audit=json.loads((folder/"audit.json").read_bytes())
    assert not audit["crossings"],list(audit["crossings"])[:6]
    stats,saved=vrm(k,motion,folder)
    assert stats["triangles"]==prev["triangles"]
    joint=next(n for n in saved.nodes if n["name"]==DIAL)
    assert np.allclose(verify.rigid(joint)[0],obj.r[102,-1])
    report=dict(source=source.sha,source_vrm=prev["vrm"],source_ball=base.sha,
                motion=target.sha,vrm=stats["vrm"],ball=digest((folder/"ball.glb").read_bytes()),
                panels=prev["panels"],rigidSupports=prev["rigidSupports"],triangles=stats["triangles"],
                times=len(times),tracks=len(b),serial=DIAL,serial_glb_node=idx,serial_vrm_node=idx+19,
                unchanged_tracks=len(a),max_surface_error_mm=err,rotation_step_deg=float(np.max(np.abs(np.diff(step)))*2.5),
                dial_audit=audit,unchanged_arm_audit=prev["audit"])
    store(folder/"support.json",report)
    store(folder/"orientation.json",dict(outbound=rows,reverse="F103-F204 = F101-F0"))
    store(folder/"mounts.json",(parent/"mounts.json").read_bytes())
    os.environ["NODE_PATH"]=str(host.MAIL.parent/"72ius-vrm-r01"/"node_modules")
    host.run(shutil.which("node"),"--v8-pool-size=1",D/"validate.cjs",k,folder)
    out=D/k
    out.mkdir(exist_ok=True)
    for name in ["ball.glb","CoreDeploy.glb","support.json","orientation.json","readback.json","mounts.json","gltf.json","72TS"+k+"-Normal-r14-WIP.vrm"]:
        store(out/name,(folder/name).read_bytes())
    print(k,report,flush=True)

if __name__=="__main__":
    assert (host.MAIL/"main-ready.txt").is_file()
    host.LOCK.mkdir()
    try:
        for k in sys.argv[1:]:
            assert k in HASH
            with tempfile.TemporaryDirectory(dir=D,prefix="check-") as tmp:test(k,Path(tmp))
    finally:host.LOCK.rmdir()
