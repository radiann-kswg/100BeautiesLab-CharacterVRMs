"""4030 r08. Replace rigid part geometry in the r07 GLB, retaining its motion."""
import os
import sys
import json
from pathlib import Path

sys.dont_write_bytecode = True
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
if os.name == "nt":
    import ctypes
    if not ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000):
        raise OSError("priority")

import numpy as np
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "72TS4030-Detail-r07"
SWEEP = HERE.parent / "72TS-Sweep-Normal-r06"
sys.path[:0] = [str(OLD), str(SWEEP)]
import detail
from detail import build, verify, pack, unpack, digest, require
import sweep

GLB = "72TS4030-CoreDeploy205-r08.glb"
VRM = "72TS4030-Normal-r08-WIP.vrm"
SOURCE = json.loads((OLD / "checks.json").read_bytes())
BORE, PIN = 3.58, 3.45
TENON, SOCKET, INSERT = 2.4, 2.48, .85
# Widths perpendicular to each blade, from hub towards tip.
WIDTHS = {"lower": [9,9,9,9,9,12,13,14,14,14],
          "upper": [12,12,12,12,12,13,13,14,14,14]}


def loft(rings, colors, end=None):
    """Closed ring strip or capped solid. Orient and check each shell in mm."""
    n = len(rings[0])
    v = np.vstack(rings)
    faces, mats = [], []
    for j, color in enumerate(colors):
        for k in range(n):
            a, b = n*j+k, n*j+(k+1)%n
            c, d = (a+n)%len(v), (b+n)%len(v)
            faces.extend([(a,b,d),(a,d,c)])
            mats.extend([color]*2)
    if end:
        t = len(v)-n
        for i in range(1,n-1):
            faces.extend([(0,i+1,i),(t,t+i,t+i+1)])
            mats.extend(end)
    f = np.asarray(faces)
    edges = {(a,b) for a,b,c in faces for a,b in ((a,b),(b,c),(c,a))}
    require(len(edges)==3*len(f) and all((b,a) in edges for a,b in edges), "open")
    require(len(v)-len(edges)//2+len(f)==(2 if end else 0), "topology")
    a,b,c = v[f].transpose(1,0,2)
    norm = np.cross(b-a,c-a)
    volume = (a*norm).sum()/6
    require(abs(volume)>1 and np.linalg.norm(norm,axis=1).min()>1e-5, "area")
    return v*.001, f if volume>0 else f[:,::-1], np.asarray(mats)


def turned(profile, side, colors, caps):
    a = np.arange(32)*np.pi/16
    return loft([np.column_stack([r*np.cos(a),r*np.sin(a),np.full(32,side*z)])
                 for z,r in profile], colors, caps)


def bearing(outline, center, depth, main, edge, ankle=0):
    # Intersect rays from the journal with the outline. Include every corner.
    p = np.array(outline,dtype=float)-center
    theta = np.unique(np.round(np.r_[np.arctan2(p[:,1],p[:,0])%(2*np.pi),
                                     np.arange(32)*np.pi/16],9))
    rays = np.column_stack([np.cos(theta),np.sin(theta)])
    delta = np.roll(p,-1,axis=0)-p
    perp = np.column_stack([delta[:,1],-delta[:,0]])
    lim = np.sum(perp*p,axis=1)
    # The flared ankle is star shaped about the bore, with a convex outline.
    require(np.all(lim>0), "outline orientation")
    dist = (lim/np.maximum(rays@perp.T,1e-12)).min(axis=1)
    require(dist.min()>4.61, "thin rim")
    def ring(radius, y):
        xz = center+rays*np.broadcast_to(radius,(len(theta),))[:,None]
        side = np.full(len(theta),y)
        if ankle and ankle*y>0:
            side -= ankle*np.maximum(0,-xz[:,1]-4)/6
        return np.column_stack([xz[:,0],side,xz[:,1]])
    h = depth/2
    return loft([ring(BORE,-h),ring(4.5,-h),ring(dist,-h),ring(dist,h),
                 ring(4.5,h),ring(BORE,h)], [5,main,edge,main,5,3])


def blade(stage, direction):
    x = WIDTHS[direction][stage-1]/2
    def section(y, inset):
        w, z, q = x-inset,11-inset,1.1
        return np.array([(a,y,b) for a,b in [(w,-z+q),(w,z-q),(w-q,z),(-w+q,z),
                                               (-w,z-q),(-w,-z+q),(-w+q,-z),(w-q,-z)]])
    color = 5 if stage==10 else (3 if stage%2 else 2)
    return loft([section(-1,.25),section(-.75,0),section(.75,0),section(1,.25)],
                [2,6 if stage%3==0 else 3,2], (color,color))


def shape(key, s):
    if key=="common":
        return turned([(-4-INSERT,TENON),(-4,TENON),(-4,PIN),(-2,PIN),(-2,4.4),
                       (2,4.4),(2,PIN),(4,PIN),(4,TENON),(4+INSERT,TENON)],
                      1,[3,3,3,5,5,5,3,3,3],(3,3))
    if key=="shaft":
        return turned([(-15+INSERT,SOCKET),(-15,SOCKET),(-15,4.4),(-14.15,4.4),
                       (-13.85,3.5),(15,3.5)],s,[3,5,5,5,3],(3,3))
    if key=="cross":
        return bearing([(5,-20),(5,20),(3,22),(-3,22),(-5,20),(-5,-20),
                        (-3,-22),(3,-22)],(0,0),2,6,3)
    if key.endswith("Pin"):
        # Local +Z of the two pin bones always points along the foot's +Y.
        return turned([(-1,5.1),(.7,5.1),(1,4.8),(1,PIN),(5,PIN),(5,TENON),
                       (5+INSERT,TENON)],s,[5,2,5,3,3,3],(5,3))
    if key.endswith("Cap"):
        return turned([(-1+INSERT,SOCKET),(-1,SOCKET),(-1,5.3),(.35,5.3),(.85,4.8),
                       (.85,3.4),(1,3.15)],s,[3,6,6,6,6,5],(3,5))
    if key=="lowerEnd":
        outline = [(16,-10),(7,5),(5,8),(2,10),(-2,10),(-5.5,7),(-5.5,-10)]
        # Outside edge sits inside the shoe bevel. Toe of the brace points inward.
        return bearing([(s*x,z) for x,z in outline[::s]], (0,4),4,1,6,ankle=s)
    if key=="upperEnd":
        return bearing([(34,-4),(34,5),(32,6.5),(-32,6.5),(-34,5),(-34,-4),
                        (-31,-6.5),(31,-6.5)], (26*s,-.5),4,0,1)
    if key.startswith(("lower","upper")):
        return blade(int(key[5:]), key[:5])


def generate(out):
    raw = detail.GLB.read_bytes()
    require(digest(raw)==SOURCE["shell"] and digest(detail.VRM.read_bytes())==SOURCE["vrm"],
            "r07 changed")
    d, buf = unpack(raw)
    writer = build.Writer(d)
    writer.buf = buf
    require([m["name"] for m in d["materials"][:7]]==
            ["ivory","sakura","mist","steel","graphite","gold","red"],"palette")
    cache, edited = {}, set()
    for node in d["nodes"]:
        name = node["name"]
        if not name.startswith("X"):
            continue
        tokens = name.split("__")
        key = tokens[-1]
        if key!="common" and (len(tokens)!=3 or key.startswith("rail")):
            continue
        s = 1 if key=="common" else int(tokens[1])
        if (key,s) not in cache:
            v, f, mats = shape(key,s)
            pos = writer.array(v,limits=True)
            cache[key,s] = [dict(attributes=dict(POSITION=pos),material=int(m),
                                 indices=writer.array(f[mats==m].reshape(-1,1),5125))
                            for m in np.unique(mats)]
        d["meshes"][node["mesh"]]["primitives"] = cache[key,s]
        edited.add(name)
    require(len(edited)==228,"part count")
    d["buffers"][0]["byteLength"] = len(buf)
    d["asset"]["generator"] = "72TS4030 r08 / CoreDeploy205"
    (out/GLB).write_bytes(pack(d,buf))
    template = (HERE.parent/"72TS-Unity-r01/Models/72TS4030-Normal-A/72TS4030-Normal-A-WIP.vrm").read_bytes()
    require(digest(template)==SOURCE["template"],"template")
    w, bind = build.skeleton(unpack(template)[0],d,buf)
    totals = build.skinned(w,d,buf,bind)
    require(not totals["source_zero"] and not totals["bind_zero"], "degenerate")
    w.g["asset"]["generator"] = d["asset"]["generator"]
    w.g["extensions"]["VRMC_vrm"]["meta"]["version"] = "WIP-TS350-r08"
    w.g["buffers"] = [dict(byteLength=len(w.buf))]
    (out/VRM).write_bytes(pack(w.g,w.buf))
    return edited
