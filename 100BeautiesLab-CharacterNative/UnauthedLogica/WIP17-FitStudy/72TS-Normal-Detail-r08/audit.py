"""Prepare the r08 STEP sweep and test the manufactured interfaces on saved meshes."""
from model import (HERE, SWEEP, GLB, VRM, SOURCE, detail, verify, sweep, generate,
                   require, json, np, PIN, BORE, WIDTHS, INSERT, TENON, SOCKET)
from pathlib import Path
import sys


def saved(v):
    parts, _, _ = verify.geometry(v)
    return {v.nodes[i]["name"]: np.vstack([t for t,_ in chunks])*1000
            for i,chunks in parts.items()}


def fixtures(data, tri):
    # Face intersections on the saved VRM in each joint's own coordinates.
    errors, laps, seats, radial, margins, expected = [], [], [], [], [], []
    gaps, feet, sockets, fits = {}, [], [], []
    def patch(name, axis, plane, uv):
        faces = tri[name][:,:,[(axis+1)%3,(axis+2)%3,axis]]
        z = detail.height(faces,plane,np.atleast_2d(uv))
        errors.append(float(np.max(abs(z-plane))))

    def offset(a,b):
        c,r,_,_ = data[a]
        d,_,_,_ = data[b]
        return np.einsum("tji,tj->ti",r,d-c)

    def pivot(hole, pin, stop, center, side, middle):
        s = side
        depth = 2 if middle else 4
        shoulder = 4.4 if middle else 4.8
        # Use the center of the axle as the common frame, independent of blade roll.
        for name, z in [(pin,-3*s),
                        (stop,16*s if middle else 3*s)]:
            c = offset(hole,name)-[center[0],z,center[1]]
            errors.append(float(np.linalg.norm(c,axis=1).max()))
            dot = np.sum(data[hole][1][:,:,1]*data[name][1][:,:,2],axis=1)
            require(np.max(abs(dot-1))<1e-7,"axial alignment")
        # Inner bore edges cover the full length. Bound clearance using chord
        # distance, not the circumradius of the faceted hole.
        faces = tri[hole]
        xz = faces[:,:,[0,2]]-center
        radii = np.linalg.norm(xz,axis=2)
        wall = (abs(radii-BORE)<.0001).all(axis=1)
        require(wall.any() and np.ptp(faces[wall,:,1])>depth-.0001,"bore")
        a = xz[wall]
        angles = np.arctan2(a[:,:,1],a[:,:,0])
        steps = (np.roll(angles,1,axis=1)-angles+np.pi)%(2*np.pi)-np.pi
        require(abs(steps).max()<.197,"bore segmentation")
        inner = radii[wall].min()*np.cos(abs(steps).max()/2)
        axle = tri[pin].reshape(-1,3)
        axial = axle[:,2]*s
        journal = axle[axial>(2 if middle else 1)+.0001]
        end, seat = (4,-15) if middle else (5,-1)
        require(len(journal)>=32 and abs(axial.max()-end-INSERT)<.0001, "pin")
        radius = np.linalg.norm(journal[:,:2],axis=1).max()
        require(abs(radius-PIN)<.0001,"pin radius")
        radial.append(float(inner-radius))
        expected.append(sorted([pin,hole]))
        # Both retaining shoulders and the mating annulus are sampled on 16 rays.
        t = np.arange(16)*np.pi/8
        sample = np.column_stack([np.cos(t),np.sin(t)])*4.05
        for face in (-1,1):
            patch(hole,1,face*depth/2,(sample+center)[:,::-1])
        patch(pin,2,(2 if middle else 1)*s,sample)
        patch(stop,2,seat*s,sample)
        patch(pin,2,end*s,sample*3/4.05)
        patch(stop,2,seat*s,sample*3/4.05)
        patch(stop,2,(seat+INSERT)*s,[[0,0]])
        patch(pin,2,(end+INSERT)*s,[[0,0]])
        tip = np.linalg.norm(axle[axial>end+.0001,:2],axis=1).max()
        mate = tri[stop].reshape(-1,3)
        hole_r = np.linalg.norm(mate[mate[:,2]*s<seat+INSERT+.0001,:2],axis=1).min()
        require(abs(tip-TENON)<.0001 and abs(hole_r-SOCKET)<.0001,"socket")
        fits.append(float(hole_r*np.cos(np.pi/32)-tip-.0002))
        sockets.append(sorted([pin,stop]))
        margins.append(min(shoulder,4.4 if middle else 5.3)*np.cos(np.pi/32)-BORE)

    contacts = []
    for j in range(4):
        contacts.extend(detail.support(j,data,tri))
        boot = f"X{j}__boot"
        for s in (-1,1):
            bottom = f"X{j}__toe{s}-0"
            origin,axes,_,_ = data[bottom]
            require(abs(axes-axes[0]).max()<1e-7,"sole turns")
            ground = origin[:,2]+(tri[bottom].reshape(-1,3)@axes[0,2]).min()
            require(ground.min()>-.0001 and abs(ground[len(ground)//2])<.0001,"ground")
            feet.append(float(abs(ground[len(ground)//2])))
            prefix = f"X{j}__{s}__"
            cross = prefix+"cross"
            pivot(cross,f"X{j}__common",prefix+"shaft",[0,0],s,True)
            end = prefix+"lowerEnd"
            # A rectangular patch inside both real sole flange and flared brace.
            corners = np.array([(s*x,s*y) for x in (-5,15) for y in (-1.8,.8)])
            patch(end,2,-10,corners)
            patch(boot,2,1.5,corners+[-26*s,28*s])
            seats.append(20*2.6)
            # The upper bearing rests under the last telescoping roof rail.
            top = prefix+"upperEnd"
            rail = prefix+"rail4"
            errors.append(float(np.linalg.norm(offset(top,rail)-[0,0,8.1],axis=1).max()))
            patch(top,2,6.5,[[0,0],[-18,0],[18,0]])
            patch(rail,2,-1.6,[[0,0],[-18,0],[18,0]])
            for k,direction in [(-1,"lower"),(1,"upper")]:
                base = prefix+direction
                # A square around the round shaft can hit the first blade's box.
                # Project ALL shaft corners onto that blade's long axis at each key.
                first = base+"1"
                unit = k*data[first][1][:,:,2]
                for shaft in (prefix+"shaft",f"X{j}__common"):
                    axis = np.einsum("tji,tj->ti",data[shaft][1],unit)
                    points = np.unique(tri[shaft].reshape(-1,3),axis=0)
                    extent = (points@axis.T).max(axis=0)
                    gap = (k*tri[first][:,:,2]).min()-k*offset(first,shaft)[:,2]-extent
                    require(gap.min()>.001,"shaft clearance")
                    gaps[" / ".join(sorted([shaft,first]))] = float(gap.min()-.0002)
                previous = cross
                for level,width in enumerate(WIDTHS[direction],1):
                    part = base+str(level)
                    delta = offset(previous,part)
                    require(abs(data[part][1]-data[previous][1]).max()<1e-6, "roll")
                    errors.append(float(abs(delta[:,:2]-[0,2*s]).max()))
                    half = 22 if level==1 else 10.75
                    lap = half+10.75-k*delta[:,2]
                    require(lap.min()>2 and (k*delta[:,2]).min()>0, "lap")
                    # Patch center in the actual intersection of the two flat faces.
                    lo = np.maximum(-half,k*delta[:,2]-10.75)
                    hi = np.minimum(half,k*delta[:,2]+10.75)
                    z = k*(lo+hi)/2
                    for x in (-2.,2.):
                        patch(previous,1,s,np.column_stack([z,np.full(len(z),x)]))
                        patch(part,1,-s,np.column_stack([z-delta[:,2],x-delta[:,0]]))
                    laps.append(float(np.min(hi-lo)))
                    previous = part
                pin = base+"Pin"
                errors.append(float(np.linalg.norm(offset(previous,pin)-[0,2*s,0],axis=1).max()))
                patch(previous,1,s,[[0,0],[0,4],[0,-4]])
                patch(pin,2,-s,[[0,0],[4,0],[-4,0]])
                pivot(base+"End",pin,base+"Cap",[0,4] if k<0 else [26*s,-.5],s,False)

    require(max(errors)<.0001 and max(contacts)[0]<.0001 and min(radial)>.1,"interface")
    require(min(fits)>.06,"socket clearance")
    return dict(bore_pairs=sorted(expected),bore_count=len(expected),
                sockets=sorted(sockets),socket_depth_mm=INSERT,socket_radial_mm=min(fits),
                blade_to_shaft_mm=gaps, min_blade_to_shaft_mm=min(gaps.values()),
                deployed_sole_error_mm=max(feet), upper_rail_pairs=8,
                radial_clearance_lower_mm=min(radial)-.0002,
                retainer_radial_overlap_lower_mm=min(margins)-.0002,
                slider_pairs=len(laps),min_flat_lap_mm=min(laps)-.0002,
                ankle_patches=len(seats),ankle_patch_mm2=min(seats),
                sole_pairs=len(contacts)-len(seats),min_leaf_mm2=min(a for _,a in contacts if a>12),
                max_sole_plane_error_mm=max(contacts)[0],max_joint_error_mm=max(errors))


def prepare(out, v, tri, edited):
    # Keep the verified r07 shell and rail paths. Bound every changed triangle
    # against the inner wall while parked, then against the open split planes.
    prior = json.loads((HERE.parent/"72TS-Check-Detail-r07/sweep.json").read_bytes())["4030"]
    require(prior["vrm"]==SOURCE["vrm"] and not prior["overlap_pairs"],"r07 sweep")
    indices = [i for i,n in enumerate(v.nodes) if n["name"] in tri]
    names = [v.nodes[i]["name"] for i in indices]
    times,p,r = sweep.evaluate(v,indices)
    require(all(x.startswith("Head__") for x in names[:21]),"head order")
    basis = sweep.Rotation.from_euler("z",22,degrees=True).as_matrix()
    travel = (p[:,names.index("Shell__1")]@basis)[:,0]
    parked = travel<252-.0005
    wall = np.inf
    for s in (-1,1):
        f = tri[f"Shell__{s}"]-sweep.CENTER
        axis = f.mean(axis=1)
        wall = min(wall,np.einsum("tvi,ti->tv",f,axis/sweep.norm(axis)[:,None]).min())
    boxes, labels = [], []
    clearance, floor, opening, rail = [], [], [], []
    for i,n in enumerate(names):
        if n.startswith(("Shell__","ShellRail__")):
            continue
        faces = tri[n]
        groups = [(n,faces)]
        if n.endswith("__boot"):
            top = faces[:,:,2].max(axis=1)>1.5005
            groups = [(n,faces[~top]),(n+"/crown",faces[top])]
        for label, chunk in groups:
            x = chunk.reshape(-1,3)
            half = np.ptp(x,axis=0)/2
            c = p[:,i]+r[:,i]@(x.min(axis=0)+half)
            box = np.empty((len(times),4,4),"f")
            box[:,0,:3],box[:,0,3] = c,sweep.norm(half)
            box[:,1:,:3],box[:,1:,3] = r[:,i].transpose(0,2,1),half
            boxes.append(box)
            labels.append(label)
            if n in edited:
                require(abs(box[parked]-box[0]).max()<.0005,"moves in shell")
                radius = sweep.norm(x@r[0,i].T+p[0,i]-sweep.CENTER).max()
                clearance.append(wall-radius)
                opening.append(252-(abs(c@basis[:,0])+abs(basis[:,0]@r[:,i])@half).max())
                bottom = c[:,2]-abs(r[:,i,2])@half
                floor.append(bottom.min())
                rail.append((bottom-9.7).min())
    require(min(clearance+opening+rail)>.001,"changed part shell clearance")
    require(len(labels)==455,"count")
    info = dict(keys=len(times),interior=len(labels),vrm=v.sha,changed=len(edited),
                changed_wall_mm=min(clearance),changed_opening_mm=min(opening),
                changed_floor_mm=min(floor),changed_rail_mm=min(rail))
    np.savez(out/"4030.npz",table=np.stack(boxes,axis=1),names=labels,times=times,info=json.dumps(info))


def undercarriage():
    """Read only the deployed r07 ground interfaces of the other two units."""
    result = {}
    for unit, dirname, filename, manifest, key in [
        ("4052","72TS4052-Detail-r07","72TS4052-CoreDeploy205-r07.glb","checks.json","readback"),
        ("4060","72TS4060-Pivot-r07","72TS4060-Pivot-r07.glb","readback.json","4060")]:
        root = HERE.parent/dirname
        doc = verify.File(root/filename)
        require(doc.sha==json.loads((root/manifest).read_bytes())[key]["shell"],"r07 GLB")
        tracks = doc.motion()
        limits, boxes = {}, {}
        for node in doc.nodes:
            name = node["name"]
            if not name.startswith(("Wheel","Original__Shoe","Original__Road wheel","Landing__pad")) and "__return" not in name:
                continue
            pose = node.copy()
            for path in ["rotation","translation"]:
                if (name,path) in tracks:
                    t,x = tracks[name,path]
                    pose[path] = x[max(0,np.searchsorted(t,102/24,"right")-1)]
            r,c = verify.rigid(pose)
            xyz = np.vstack([(doc.array(p["attributes"]["POSITION"])[doc.array(p["indices"]).ravel()]@r.T+c)*1000
                             for p in doc.g["meshes"][node["mesh"]]["primitives"]])
            z = xyz[:,2]
            boxes[name] = xyz.min(axis=0),xyz.max(axis=0)
            limits[name] = (float(z.min()),float(z.max()))
        record = result[unit] = dict(shell=doc.sha,frame=102,pad_mm=limits["Landing__pad"][0])
        if unit=="4052":
            record["wheel_min_mm"] = [min((z[0],n) for n,z in limits.items() if n.startswith(f"Wheel{j}__")) for j in range(4)]
        else:
            gaps = {}
            for wheel,(a,b) in boxes.items():
                if wheel.startswith("Original__Road wheel"):
                    gaps[wheel] = min((float(np.maximum(c-b,a-d).max()),name)
                                      for name,(c,d) in boxes.items() if "__return" in name)
            record["return_box_axis_gap_mm"] = gaps
            for token, label in [("Original__Shoe","original_shoes"),("Original__Road wheel","wheels"),("__return","returns")]:
                values = np.array([z for n,z in limits.items() if token in n])
                record[label] = dict(count=len(values),bottom_mm=float(values[:,0].min()),
                                     top_mm=float(values[:,1].max()),touching=int((abs(values[:,0])<.0005).sum()))
    return result


def run(out):
    edited = generate(out)
    verify.GLB = out
    report = verify.inspect(out/VRM,"4030")
    require(2*report["closed_radius_mm"]<=349.864,"diameter")
    new, old = verify.File(out/VRM),verify.File(detail.VRM)
    verify.check_tracks(new,old)
    require(new.nodes==old.nodes and new.g["materials"]==old.g["materials"],"rig or palette")
    tri, original = saved(new),saved(old)
    require({n for n in tri if not np.array_equal(tri[n],original[n])}==edited,"scope")
    data,clock = detail.boxes(new,tri)
    require(len(clock)==359,"STEP")
    report.update(source_vrm=old.sha,source_glb=SOURCE["shell"],unchanged=len(tri)-len(edited),
                  joints=fixtures(data,tri),other_r07=undercarriage())
    prepare(out,new,tri,edited)
    (out/"checks.json").write_text(json.dumps(report,indent=2)+"\n","utf8",newline="\n")
    print("READY",report["vrm"],report["triangles"],flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
