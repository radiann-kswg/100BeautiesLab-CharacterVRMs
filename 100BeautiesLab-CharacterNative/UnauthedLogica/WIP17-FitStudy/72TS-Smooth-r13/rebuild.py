"""Transfer only elbow motion into r12. Validate the exact saved triangle poses on GPU."""
import sys,json
from pathlib import Path
import numpy as np
from plan import here,old,Model,verify,host,digest,Rotation,unit,norm,hinge
from link import wheel_free
sys.path.insert(0,str(here.parent/"72TS-NormalVRM-r11"))
from export import make_vrm,check_pair,store
def metric(p):
    z=unit(np.diff(p,axis=1))
    step=np.degrees(np.arccos(np.clip((z[1:]*z[:-1]).sum(2),-1.,1.)))
    return dict(axis_deg=float(step.max()),peak=int(np.argmax(step)//z.shape[1]),rms_deg=float(np.mean(step**2)**.5),
                accel=float(np.mean(np.diff(z,2,axis=0)**2)**.5))

def rebuild(k,work,out,skip):
    initial=old/k
    src=verify.File(initial/"CoreDeploy.glb")
    static=initial/"ball.glb"
    study=json.loads((initial/"study.json").read_bytes())
    assert src.sha==study["sha256"] and digest(static.read_bytes())==study["ball"]
    static_buffer=verify.File(static).b
    prev=json.loads((initial/"mounts.json").read_bytes())
    nxt=json.loads((work/"refined.json").read_bytes())
    assert len(prev)==len(nxt)==study["counts"]["panels"]
    a=src.g["animations"][0]
    data=bytearray((initial/"CoreDeploy.glb").read_bytes())
    shift=len(data)-len(src.b)
    lookup={}
    for c in a["channels"]:
        name=src.nodes[c["target"]["node"]]["name"]
        s=a["samplers"][c["sampler"]]
        lookup[name,c["target"]["path"]]=s["output"]
    def replace(name,tag,v,mask):
        i=lookup[name,tag]
        arr=src.array(i).copy()
        acc=src.g["accessors"][i]
        assert arr.shape==(206,v.shape[-1])
        offset=src.g["bufferViews"][acc["bufferView"]].get("byteOffset",0)+acc.get("byteOffset",0)
        assert offset>=len(static_buffer)
        arr[mask]=v[mask]
        arr[204-mask]=v[mask]
        if tag=="rotation":assert np.all(np.sum(arr[:-2]*arr[1:-1],axis=1)>0.)
        data[shift+offset:shift+offset+arr.nbytes]=arr.tobytes()

    changes={}
    for ix,(before,row,desc) in enumerate(zip(prev,nxt,study["arms"])):
        assert before["plate"]==row["plate"]==desc["plate"]
        if before["plate"] in skip:nxt[ix]=row=before
        if row==before:continue
        oldp,p=np.asarray(before["points"]),np.asarray(row["points"])
        assert np.array_equal(oldp[:,::2],p[:,::2]) and p.shape==(103,3,3)
        assert np.array_equal(p[[0,102]],oldp[[0,102]])
        mask=np.where(np.any(oldp!=p,axis=(1,2)))[0]
        changes[row["plate"]]=dict(before=metric(oldp),after=metric(p),frames=mask.tolist())
        y=hinge(p)
        e=p[:,1]
        stem="Arm__"+row["plate"][7:]+"__"
        r=row["radius"]
        for j,link in enumerate(desc["links"]):
            end=p[:,j*2]
            if k=="4052":assert wheel_free(e[92:],end[92:],r).all()
            z=unit(end-e)
            rot=np.stack((np.cross(y,z),y,z),axis=2)
            name=stem+str(j)+"__"
            oldlen=link["min_mm"]-6*r-.5
            n=link["stages"]
            pitch=(norm(end-e)-6*r-oldlen)/(n-1)
            assert min(pitch)>0 and min(oldlen-pitch)>.01
            def put(key,pos,mat):
                q=Rotation.from_matrix(mat).as_quat()
                original=src.array(lookup[key,"rotation"])[:103]
                q*=np.where((q*original).sum(1)<0,-1.,1.)[:,None]
                replace(key,"translation",pos*.001,mask)
                replace(key,"rotation",q,mask)
            put(name+"SocketA",e,rot)
            put(name+"SocketB",end,rot*[1,-1,-1])
            for i in range(n):
                put(name+"Slide%02d"%i,e+z*(3*r+pitch*i)[:,None],rot)
        put(stem+"Pin",e,rot[:,:,[2,0,1]])
    assert changes
    motion=out/"CoreDeploy.glb"
    store(motion,bytes(data))
    check_pair(k,motion,static)
    v=Model(k,motion)
    assert v.v.b.startswith(verify.File(static).b)
    original=src.motion()
    updated=v.v.motion()
    times=np.unique(np.concatenate([a for a,b in updated.values()]))
    assert len(times)==237 and len(updated)==len(original)
    ix=np.searchsorted(times,np.arange(205)/24,side="right")-1
    tracks=0
    for key,(t,vals) in updated.items():
        s,x=original[key]
        assert np.array_equal(t,s)
        if np.array_equal(x,vals):continue
        assert key[0].startswith("Arm__")
        tracks+=1
        actual=vals[np.maximum(0,np.searchsorted(t,times,"right")-1)]
        sampled=actual[ix]
        assert np.array_equal(sampled,sampled[::-1])
        assert np.array_equal(sampled[np.ceil(times*24-1.e-6).astype(int)],actual)
        assert np.array_equal(x[[0,102,204,205]],vals[[0,102,204,205]])
    # Verify seats, pin and all stage ends on the re-read float32 geometry.
    errors=[];steps=[];twist=[];holds=[]
    for row,desc in zip(nxt,study["arms"]):
        p=np.array(row["points"])
        stem="Arm__"+row["plate"][7:]+"__"
        target=v.world(np.arange(103)[:,None],np.array(row["faces"]))
        r=row["radius"]
        for j,link in enumerate(desc["links"]):
            name=stem+str(j)+"__"
            i=v.index[name+"SocketA"]
            aa=v.p[:,i];bb=v.p[:,v.index[name+"SocketB"]]
            if desc["segments"]==2:
                errors.append(norm(aa-v.p[:,v.index[stem+"Pin"]]).max())
                errors.append(norm(bb-target[:,j]).max())
            else:
                errors.extend([norm(aa-target[:,0]).max(),norm(bb-target[:,1]).max()])
            z=unit(bb-aa)
            steps.extend(np.degrees(np.arccos(np.clip((z[:-1]*z[1:]).sum(1),-1,1))).tolist())
            R=Rotation.from_matrix(v.r[:,i])
            twist.extend(np.degrees((R[:-1].inv()*R[1:]).magnitude()).tolist())
            edge=None
            for m in range(link["stages"]):
                n=v.index[name+"Slide%02d"%m]
                axis=v.r[:,n,:,2]
                start=v.p[:,n]
                end=start+axis*v.mesh[n].reshape(-1,3)[:,2].max()
                errors.append(norm(axis-z).max())
                if edge is None:errors.append(norm(start-aa-z*(3*r)).max())
                else:
                    dist=((edge-start)*z).sum(1)
                    holds.append(float(dist.min()))
                    errors.append(norm(edge-start-z*dist[:,None]).max())
                edge=end
            errors.append(norm(edge-bb+z*(3*r)).max())
    assert max(errors)<.0003 and min(holds)>0
    extra=study["counts"]["arm_triangles"]
    report=dict(source=src.sha,ball=study["ball"],motion=v.v.sha,changed=changes,tracks_changed=tracks,
                tracks=len(updated),panels=len(nxt),times=len(times),peak_before_deg=study["max_angle_step_deg"],
                peak_axis_deg=max(steps),peak_rotation_deg=max(twist),min_overlap_mm=min(holds),
                seat_error_mm=float(max(errors)),axis_rms_deg=float(np.mean(np.square(steps))**.5))
    print("angles",report["peak_before_deg"],max(steps),max(twist),"edits",len(changes),"seats",max(errors),flush=True)
    v.prepare(out)
    arm=np.empty((extra,3,4),"f")
    arm[:,:,:3]=v.local[-extra:]
    arm[:,:,3]=v.parts[-extra:,None]
    np.savez(out/"rig.npz",arms=arm,names=v.names)
    host.blender(old/"check_gpu.py",out)
    report["audit"]=audit=json.loads((out/"audit.json").read_bytes())
    store(out/"inspect.json",report)
    assert not audit["crossings"] and audit["arm_triangle_tests"]==extra*103
    assert report["peak_axis_deg"]<report["peak_before_deg"]
    make_vrm(k,motion,out,"r13")
    vrm="72TS"+k+"-Normal-r13-WIP.vrm"
    stats=json.loads((out/"readback.json").read_bytes())
    report.update(vrm=stats["vrm"],triangles=stats["triangles"],rigidSupports=study["counts"]["arm_nodes"])
    assert stats["triangles"]==study["counts"]["triangles"]
    store(out/"support.json",report)
    store(out/"mounts.json",json.dumps(nxt).encode())
    dest=here/k
    dest.mkdir(exist_ok=True)
    for path in ["mounts.json","CoreDeploy.glb","support.json","readback.json",vrm]:
        store(dest/path,(out/path).read_bytes())
if __name__=="__main__":
    assert host.LOCK.is_dir()
    k=sys.argv[1]
    work=Path(sys.argv[2]).resolve()
    out=work/sys.argv[3]
    out.mkdir()
    rebuild(k,work,out,set(sys.argv[4:]))
