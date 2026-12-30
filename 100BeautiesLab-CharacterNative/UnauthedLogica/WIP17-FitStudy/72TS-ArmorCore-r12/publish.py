"""Append only new arm mesh nodes and STEP channels after the existing r11 parts."""
from tubes import *
from link import against
from deploy import read

def export(m,rows,folder):
    k=m.k
    b=verify.File(R11/k/"ball.glb")
    src=m.v
    require(b.sha==json.loads((R11/k/"study.json").read_bytes())["ball"],"ball revision")
    g=deepcopy(b.g)
    g["asset"]["generator"]="72TS"+k+" r12 keyed telescopes"
    w=build.Writer(g)
    w.buf=bytearray(b.b)
    clip,=deepcopy(src.g["animations"])
    channels=[]
    ranges=[]
    tris=0
    slices=8 if k=="4030" else 6
    for ordinal,row in enumerate(rows):
        points=np.array(row["points"])
        rr=float(row["radius"])
        start=len(g["nodes"])
        radius0=0.
        for name,p,r,(v,faces) in components(points,rr,slices):
                node="Arm__"+row["plate"][7:]+"__"+name
                q=Rotation.from_matrix(r).as_quat()
                q[1:]*=np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1.,1.))[:,None]
                vertex=w.array(v*.001,limits=True)
                prim=[]
                for mat,f in faces.items():
                    tris+=len(f)
                    prim.append(dict(material=mat,indices=w.array(np.asarray(f).reshape(-1,1),5123),
                                     attributes=dict(POSITION=vertex)))
                radius0=max(radius0,float(norm(v@r[0].T+p[0]-C).max()))
                j=len(g["nodes"])
                g["nodes"][0]["children"].append(j)
                g["nodes"].append(dict(name=node,mesh=len(g["meshes"]),translation=(p[0]*.001).tolist(),rotation=q[0].tolist()))
                g["meshes"].append(dict(name=node,primitives=prim))
                channels.append((j,p*.001,q))
        ranges.append(dict(plate=row["plate"],root=row["root"],faces=row["faces"],radius=rr,
                           first=start,last=len(g["nodes"])-1,segments=points.shape[1]-1,closed_radius=radius0))
    g["buffers"][0]["byteLength"]=len(w.buf)
    save(folder/"ball.glb",pack(g,w.buf))
    g["animations"]=[clip]
    for s in clip["samplers"]:
        s["input"]=w.array(src.array(s["input"]),limits=True)
        s["output"]=w.array(src.array(s["output"]))
    sample=next(c for c in clip["channels"] if src.nodes[c["target"]["node"]]["name"]=="Armor__Crown")
    ticks=clip["samplers"][sample["sampler"]]["input"]
    for j,p,q in channels:
        for kind,values in [("translation",p),("rotation",q)]:
            x=np.vstack((values,values[-2::-1],values[0]))
            clip["channels"].append(dict(sampler=len(clip["samplers"]),target=dict(node=j,path=kind)))
            clip["samplers"].append(dict(input=ticks,output=w.array(x),interpolation="STEP"))
    g["buffers"][0]["byteLength"]=len(w.buf)
    save(folder/"CoreDeploy.glb",pack(g,w.buf))
    return ranges,tris


def main(folder):
    k=sys.argv[1]
    src=Model(k)
    route=D/"work"/(k+"-fair.json")
    if (D/k/"mounts.json").exists():route=D/k/"mounts.json"
    rows=json.loads(route.read_bytes())
    require(sorted(row["plate"] for row in rows)==sorted(src.names0),"incomplete arms")
    ranges,extra=export(src,rows,folder)
    print("added",extra,"max radius",max(t["closed_radius"] for t in ranges),flush=True)
    v=Model(k,folder/"CoreDeploy.glb")
    ball=verify.File(folder/"ball.glb")
    require(v.v.nodes==ball.nodes and v.v.b.startswith(ball.b),"same ball")
    body=len(src.names)
    require(v.names[:body]==src.names and np.array_equal(v.local[:len(src.local)],src.local),"geometry changed")
    require(np.array_equal(v.r[:,:body],src.r) and np.array_equal(v.p[:,:body],src.p),"body moved")
    require(len(v.local)<=300000 and extra+len(src.local)==len(v.local),"count")
    data=v.v.motion()
    orig=src.v.motion()
    for key,(t,q) in orig.items():
        u,w=data[key]
        assert np.array_equal(t,u) and np.array_equal(q,w)
    times=np.unique(np.concatenate([t for t,x in data.values()]))
    ix=np.searchsorted(times,np.arange(205)/24,"right")-1
    for key,(t,x) in data.items():
        actual=x[np.maximum(0,np.searchsorted(t,times,"right")-1)]
        sampled=actual[ix]
        assert np.array_equal(sampled,sampled[::-1])
        assert np.array_equal(sampled[np.ceil(times*24-1.e-6).astype(int)],actual)
    report=read(k,folder/"CoreDeploy.glb")
    assert max(abs(report["floor_min_mm"]),abs(report["floor_max_mm"]))<.0005
    # Recheck arm and bearing contacts on actual float32 data.
    errors=[]
    score=[]
    closed=0.
    angles=[]
    for i,row in enumerate(rows):
        name="Arm__"+row["plate"][7:]+"__"
        path=np.asarray(row["points"])
        r=row["radius"]
        expected=src.world(np.arange(103)[:,None],np.array(row["faces"]))
        errors.append(float(norm(path[:,[0,-1]]-expected).max()))
        lens=[]
        for j in range(path.shape[1]-1):
            prefix=name+str(j)+"__"
            a=v.p[:,v.index[prefix+"SocketA"]]
            b=v.p[:,v.index[prefix+"SocketB"]]
            if path.shape[1]==3:
                errors.append(float(norm(a-v.p[:,v.index[name+"Pin"]]).max()))
                expect=path[:,2*j]
            else:
                errors.append(float(norm(a-expected[:,0]).max()))
                expect=path[:,1]
            errors.append(float(norm(b-expect).max()))
            d=norm(b-a)
            z=unit(b-a)
            angles.append(float(np.degrees(np.arccos(np.clip((z[:-1]*z[1:]).sum(1),-1,1))).max()))
            values=[]
            for n,tag in enumerate(v.names):
                if not tag.startswith(prefix+"Slide"):continue
                points=v.mesh[n].reshape(-1,3)
                length=float(points[:,2].max())
                out=v.p[:,n]+length*v.r[:,n,:,2]
                values.append((v.p[:,n],out))
                errors.append(float(norm(z-v.r[:,n,:,2]).max()))
            errors.extend([float(norm(values[0][0]-a-z*(3*r)).max()),float(norm(values[-1][1]-b+z*(3*r)).max())])
            overlap=min(float(((x[1]-y[0])*z).sum(1).min()) for x,y in zip(values,values[1:]))
            assert overlap>0
            score.append(overlap)
            lens.append(dict(min_mm=float(d.min()),max_mm=float(d.max()),stages=len(values),overlap_mm=overlap))
        ranges[i]["links"]=lens
        first,last=ranges[i]["first"],ranges[i]["last"]
        for n in range(first-1,last):
            pts=v.mesh[n].reshape(-1,3)@v.r[0,n].T+v.p[0,n]
            closed=max(closed,float(norm(pts-C).max()))
    print("joint",max(errors),"hold",min(score),"step",max(angles),"closed",closed,flush=True)
    require(max(errors)<.0003 and closed<174.9,"attachment/pack")
    v.prepare(folder)
    arm=np.empty((extra,3,4),"f")
    arm[:,:,:3]=v.local[len(src.local):]
    arm[:,:,3]=v.parts[len(src.local):,None]
    np.savez(folder/"rig.npz",arms=arm,names=v.names)
    host.blender(D/"check_gpu.py",folder)
    audit=json.loads((folder/"audit.json").read_bytes())
    (D/"work").mkdir(exist_ok=True)
    (D/"work"/(k+"-last.json")).write_text(json.dumps(audit,indent=2),"utf8")
    require(not audit["crossings"],"interference")
    prior=json.loads((R11/k/"study.json").read_bytes())
    stats=dict(prior["counts"],arm_triangles=extra,arms=len(rows),arm_nodes=len(v.names)-body)
    stats.update(triangles=len(v.local),nodes_excluding_root=len(v.names))
    report.update(base=SHA[k],ball=ball.sha,counts=stats,closed_radius_mm=prior["closed_radius_mm"],
                  armor_radius_mm=prior["armor_radius_mm"],closed_low_mm=prior["closed_low_mm"],
                  arms_closed_mm=closed,seat_error_mm=max(errors),min_overlap_mm=min(score),
                  max_angle_step_deg=max(angles),arms=ranges,audit=audit,
                  unchanged_armor_basis="r11 mesh and every motion channel identical",
                  boundary_pairs=prior["boundary_pairs"],travel_samples=prior["travel_samples"])
    save(folder/"study.json",(json.dumps(report,indent=2)+"\n").encode())
    out=D/k
    out.mkdir(exist_ok=True)
    for label in ["ball.glb","CoreDeploy.glb","study.json"]:
        save(out/label,(folder/label).read_bytes())
    save(out/"mounts.json",route.read_bytes())
    print(k,"OK",stats,report["sha256"],ball.sha,flush=True)

if __name__=="__main__" and ("--verify" in sys.argv or not (D/sys.argv[1]/"study.json").exists()):execute(main)
