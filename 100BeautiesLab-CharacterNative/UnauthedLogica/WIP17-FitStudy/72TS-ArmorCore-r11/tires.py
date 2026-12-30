"""4052: reuse four existing rigid joints per sector; local Y is the axle."""
from collections import defaultdict
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial.transform import Rotation as R
from armor import verify, host, require, C
from retime import floats
from skin import check_mesh

N = 24
M = 69.
HALF = 3.75
CLEAR = .012
BODY = M-.30
AXIS = np.array([0.,1.,0.])


def shoe(name):
    layer = int(name[-1])
    colors = defaultdict(list)
    def quad(a,b,c,d,m=4):
        colors[m].extend([(a,b,c),(a,c,d)])
    if not layer:
        # A full lower face plugs into the last spoke. The end lips carry
        # the central strip and leave the two lateral strips free to slide.
        yz = [(-21,-.30),(21,-.30),(21,1.50),(19.50,1.50),(19.50,.30),
              (-19.50,.30),(-19.50,1.50),(-21,1.50)]
        pts = np.array([[x,y,z] for x in (-5.1,5.1) for y,z in yz])
        for j in range(8):
            b = (j+1)%8
            quad(j,b,8+b,8+j,3 if j in (2,6) else 4)
        for f in ((0,1,4,5),(1,2,3,4),(5,6,7,0)):
            quad(*[i+8 for i in f])
            quad(*f[::-1])
    else:
        # All three outer faces have the same radial crown and a continuous
        # recessed circumferential channel. The undersides remain planar.
        side = {1:-1,2:1,3:0}[layer]
        lo = -HALF+(CLEAR if side==-1 else 0)
        hi = HALF-(CLEAR if side==1 else 0)
        angles = np.linspace(lo,hi,N+1)
        width = 21.0 if layer==3 else 19.35
        row = [(-width,.12),(-width+.75,0),(-1.25,0),(-.69,.14),(.69,.14),
               (1.25,0),(width-.75,0),(width,.12)]
        vs = []
        for t in np.radians(angles):
            for y,relief in row:
                vs.append(((M-relief)*np.sin(t),y,(M-relief)*np.cos(t)-BODY))
        # theta x world-Y points out, and all end walls share radial planes.
        for i in range(N):
            for j in range(7):
                a = i*8+j
                quad(a,a+8,a+9,a+1,8 if j==3 else 4)
        bottom = [0,N*8,N*8+7,7]
        origin = len(vs)
        for ix in bottom:
            x,y,z = vs[ix]
            vs.append((x*(M-.6)/(z+BODY),y,-.30))
        sides = (range(0,N*8+1,8),range(N*8,N*8+8),range(N*8+7,6,-8),range(7,-1,-1))
        for j,line in enumerate(sides):
            k = (j+1)%4
            colors[4].append((origin+j,origin+k,line[-1]))
            for a,b in zip(line,line[1:]):
                colors[4].append((a,origin+j,b))
        quad(origin+3,origin+2,origin+1,origin)
        pts = np.array(vs)
    check_mesh(pts,colors)
    return pts,colors


def adjust(src,w,clip):
    motions = src.motion()
    index = {n["name"]:i for i,n in enumerate(src.nodes)}
    samplers = {src.nodes[c["target"]["node"]]["name"]:clip["samplers"][c["sampler"]]
                for c in clip["channels"] if c["target"]["path"]=="translation"}
    for j in range(4):
        for sector in range(16):
            key = f"Wheel{j}__sole{sector}__"
            rot = verify.rigid(src.nodes[index[key+"0"]])[0]
            base = motions[key+"0","translation"][1].astype(float)*1000
            hub = motions[f"Wheel{j}__tyre","translation"][1].astype(float)*1000
            phase = ((motions[key+"3","translation"][1].astype(float)*1000-base)@rot[:,0])/8.
            phase = np.where(phase<.0001,0.,np.where(phase>.9999,1.,phase))
            full = phase==1.
            for layer,sign in [(1,-1),(2,1),(3,0)]:
                name = key+str(layer)
                record = samplers[name]

                p = base+(sign*phase[:,None]*8.0)*rot[:,0]+.6*layer*rot[:,2]
                turn = np.zeros(len(p))
                if sign:
                    turn[full] = 7.5*sign
                    # Use the existing final STEP of the slide to lock both
                    # wings to the radial side faces of the central plate.
                    q = R.from_matrix(rot)*R.from_euler("y",turn[:,None],degrees=True)
                    values = q.as_quat()
                    rest = np.array(src.nodes[index[name]].get("rotation",[0.,0.,0.,1.]))
                    values[values@rest<0] *= -1
                    values[~full] = rest
                    p[full] = base[full]-66.9*rot[:,2]+BODY*q.as_matrix()[full,:,2]
                    clip["channels"].append(dict(sampler=len(clip["samplers"]),
                           target=dict(node=index[name],path="rotation")))
                    clip["samplers"].append(dict(input=record["input"],output=w.array(values),interpolation="STEP"))
                data = floats(w.g,w.buf,record["output"])
                data[phase>0] = p[phase>0]*.001
                require(np.array_equal(data[0],data[-1]),"repeat")
                del data


def verify_wheels(v,path,folder):
    import rolling
    from sweep11 import verify_internal
    # Recompute the three groups of swept cylinders against every r11 panel.
    clearances = rolling.envelope(path)
    for row in clearances:
        row.pop("height_gap_at_minus_10_429_deg_mm")
    boxes = verify_internal(v,folder)
    a = v.motion()
    times = np.unique(np.concatenate([t for t,x in a.values()]))
    nodes = {n["name"]:n for n in v.nodes}
    def pose(key):
        n = nodes[key]
        def field(tag,default):
            if (key,tag) in a:
                t,x = a[key,tag]
                return x[np.maximum(0,np.searchsorted(t,times,"right")-1)]
            return np.tile(n.get(tag,default),(len(times),1))
        return field("translation",[0,0,0]).astype(float)*1000,R.from_quat(field("rotation",[0,0,0,1])).as_matrix()
    def vertices(key):
        n = nodes[key]
        return np.vstack([v.array(p["attributes"]["POSITION"]).astype(float)*1000
                          for p in v.g["meshes"][n["mesh"]]["primitives"]])
    def length(x):
        return np.linalg.norm(x,axis=-1)
    errors,results = [],[]
    for j in range(4):
        prefix = f"Wheel{j}__"
        hub,_ = pose(prefix+"tyre")
        deployed = np.abs(hub[:,2]-69)<.0001
        rim = []
        folding = []
        for s in range(16):
            key = f"{prefix}sole{s}__"
            base,rot = pose(key+"0")
            tip,tr = pose(f"{prefix}tread{s}__4")
            errors.append(abs(rot-tr).max())
            errors.append(abs((np.einsum("tji,tj->ti",rot,base-tip))-[0,20,7.3]).max())
            # Local boxes suffice in storage. In use, test the two radial
            # seams instead of treating the curved sectors as rectangular.
            for layer in range(4):
                name = key+str(layer)
                pts = vertices(name)
                p,r = pose(name)
                xyz = np.einsum("tij,nj->tni",r,pts)+p[:,None,:]
                frame = np.einsum("tji,tnj->tni",rot,xyz-hub[:,None,:])
                # Each spoke owns a 22.5-degree sector. No pad enters its neighbour's.
                spread = frame[:,:,2]*np.tan(np.pi/16)-abs(frame[:,:,0])
                require(spread.min()>0,"sector separation "+name+" "+str(spread.min()))
                folding.append(float(spread.min()))
                d = np.einsum("tji,tj->ti",rot,p-base)
                require(abs(d[:,1]).max()<.0001,"axial slip")
                if layer:
                    errors.append(abs(d[~deployed,2]-.6*layer).max())
                    require(abs(r[~deployed]-rot[~deployed]).max()<1.e-6,"early turn")
                    if layer==3:
                        errors.append(abs(d-[0,0,1.8]).max())
                    else:
                        require(abs(pts[:,1]).max()<19.4,"guide width")
                rim.append(xyz[deployed][0])
                require(abs((xyz[deployed]-xyz[deployed][0])).max()<.0001,"locked")
                if layer in (1,2,3):
                    ang = np.degrees(np.arctan2(frame[deployed,:,0],frame[deployed,:,2]))
                    l,h = [(-11.25+CLEAR,-3.75),(3.75,11.25-CLEAR),(-3.75,3.75)][layer-1]
                    errors.extend([abs(ang.min(1)-l).max(),abs(ang.max(1)-h).max()])
        # Max vertical support = max projection of the XZ hull. The minimum
        # over a revolution occurs at an outward normal of one of its edges.
        from scipy.spatial import ConvexHull

        frame = (np.vstack(rim)@R.from_euler("z",90*j,degrees=True).as_matrix())[:,[0,2]]-[212.,69.]
        hull = ConvexHull(frame)
        radii = -hull.equations[:,2]
        worst = float(69-radii.min())
        best = float(69-length(frame).max())
        down = float(69+frame[:,1].min())
        results.append(dict(wheel=j,full_turn_low_mm=best,full_turn_high_mm=worst,
                            rest_mm=down,hull_vertices=len(hull.vertices),sector_margin_mm=min(folding)))
        require(best>-.0001 and worst<.0005 and abs(down)<.0001,"rolling floor "+str(results[-1]))
    require(max(errors)<.0002,"engagement "+str(max(errors)))
    return dict(wheels=results,seat_max_error=float(max(errors)),swept_envelopes=clearances,internal=boxes)
