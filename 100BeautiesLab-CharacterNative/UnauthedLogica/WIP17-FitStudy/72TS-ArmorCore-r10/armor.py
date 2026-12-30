"""72TS r10 | closed structural panels, dimensions in mm. No old shell meshes."""
import sys
from pathlib import Path
from copy import deepcopy
import json
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
R08 = HERE.parent/"72TS-Normal-Detail-r08"
sys.path[:0] = [str(R08), str(HERE.parent/"72TS-NormalVRM-r06")]
import run as host
import build, verify
from retime import pack, digest, require
import numpy as np
from scipy.spatial.transform import Rotation as R

C = np.array([0.,0.,174.7])
A,B = 173.7,174.9
def source(k):
    root = R08 if k=="4030" else R08/k
    cert = json.loads((root/"checks.json").read_bytes())
    path, = root.glob("72TS"+k+"*.glb")
    src = verify.File(path)
    require(src.sha==cert.get("readback",cert)["shell"],"source")
    return src


def radial(a,t=90):
    a,t = np.radians([a,t])
    return np.array([np.cos(a)*np.sin(t),np.sin(a)*np.sin(t),np.cos(t)])


def layouts(k):
    yield "Crown",0,360,0,33,16
    for j in range(4):
        a = j*90+(45 if k=="4030" else 0)
        if k=="4030":
            yield f"Shoulder{j}",a,90,33,56,0
            for i in range(4):
                yield f"Scissor{j}_{i}",a+(i-1.5)*22.5,22.5,56,133,[1,0,0,1][i]
        else:
            for h,start in enumerate([73,33]):
                for i in range(3):
                    yield f"Contact{j}_{h}_{i}",a+(i-1)*30,30,start,start+40,[0,1,0][i]
        for i in range(3):
            name = "Instep" if k=="4030" else "Fender"
            yield f"{name}{j}_{i}",a+(i-1)*30,30,133 if k=="4030" else 113,176.6,0


def panel(spec):
    name,az,span,top,base,mat = spec
    cap = name=="Crown"
    # Paired radial layers, narrow chamfer at rim. Close all four cut faces.
    u = np.linspace(-span/2+.32,span/2-.32,int(span/2.5)+2)
    v = np.linspace(top+.32,base-.32,int((base-top)/2.4)+2)
    if cap:
        u = np.arange(144)*2.5
        v = np.linspace(1.5,base-.32,19)
    x,y = np.meshgrid(np.radians(u+az),np.radians(v))
    d = np.stack([np.cos(x)*np.sin(y),np.sin(x)*np.sin(y),np.cos(y)],axis=-1)
    h,w = x.shape
    count = w*h
    radius = np.full_like(x,B)
    radius[-1,:] -= .44
    if not cap:
        radius[0,:] -= .44
        radius[:,[0,-1]] = B-.44
    vs = [*(d*radius[:,:,None]).reshape(-1,3),*(d*A).reshape(-1,3)]
    fs = {}
    def face(m,a,b,c,d=None):
        fs.setdefault(m,[]).append([a,b,c])
        if d is not None:
            fs[m].append([a,c,d])
    for j in range(h-1):
        for i in range(w if cap else w-1):
            p,q = j*w+i,j*w+(i+1)%w
            m = mat
            if j==h-2 or not cap and (i in (0,w-2) or j==0):
                m = 3
            elif cap:
                m = 5 if j==h-3 else 16
            elif name.startswith("Shoulder") and j in (h-4,h-3):
                m = 1
            elif name.startswith("Contact") and j==2:
                m = 5 if "_1_" in name else 6
            elif name.startswith("Scissor") and j in (h//2,h//2-1):
                m = 6
            elif name.startswith(("Fender","Instep")) and j in (1,2):
                m = 1
            if not cap and j in (3,4) and i in (2,w-4):
                m = 5
            face(m,p,p+w,q+w,q)
            face(4,p+count,q+count,q+w+count,p+w+count)
    if cap:
        vs.extend([[0.,0.,B],[0.,0.,A]])
        for i in range(w):
            face(16,2*count,i,(i+1)%w)
            face(4,2*count+1,(i+1)%w+count,i+count)
    # Stitch each boundary edge in reverse orientation.
    if not cap:
        for i in range(w-1):
            face(3,i,i+1,i+1+count,i+count)
        for j in range(h-1):
            p,q = j*w,j*w+w-1
            face(3,p+w,p,p+count,p+w+count)
            face(3,q,q+w,q+w+count,q+count)
    for i in range(w if cap else w-1):
        p,q = (h-1)*w+i,(h-1)*w+(i+1)%w
        face(3,q,p,p+count,q+count)
    v = np.array(vs)
    f = np.vstack(list(fs.values()))
    edges = np.sort(np.asarray([f.ravel(),np.roll(f,-1,axis=1).ravel()]),axis=0)
    require(np.all(np.unique(edges[0]*len(v)+edges[1],return_counts=True)[1]==2),"open rim")
    n = radial(az,0 if cap else (top+base)*.5)
    return v,fs,n


def new_core(k,animate=False):
    src = source(k)
    g = {key:deepcopy(src.g[key]) for key in ("asset","materials","images","textures","samplers")}
    g["asset"]["generator"] = "72TS armor study r10"
    g.update(nodes=[dict(name="72TS"+k,rotation=src.nodes[0]["rotation"])],meshes=[],
             buffers=[],bufferViews=[],accessors=[],scene=0,scenes=[dict(nodes=[0])])
    w = build.Writer(g)
    for image in g["images"]:
        image["bufferView"] = w.blob(src.view(image["bufferView"]))
    motion = src.motion()
    clip = dict(name="CoreDeploy",channels=[],samplers=[])
    if animate:
        g["animations"] = [clip]
    def track(i,kind,t,x):
        clip["channels"].append(dict(sampler=len(clip["samplers"]),target=dict(node=i,path=kind)))
        clip["samplers"].append(dict(input=w.array(np.asarray(t).reshape(-1,1),limits=True),
                                     output=w.array(x),interpolation="STEP"))
    def add(n,primitives):
        n["mesh"] = len(g["meshes"])
        g["meshes"].append(dict(name=n["name"],primitives=primitives))
        g["nodes"].append(n)
    inner = 0.
    for n in src.nodes[1:-40]:
        assert not n["name"].startswith("Shell")
        node = deepcopy(n)
        for kind in ("translation","rotation"):
            key = n["name"],kind
            if key in motion:
                ts,x = motion[key]
                node[kind] = x[0].tolist()
                if animate:
                    track(len(g["nodes"]),kind,ts,x)
        rot,pos = verify.rigid(node)
        ps = []
        for prim in src.g["meshes"][n["mesh"]]["primitives"]:
            attrib = {tag:w.array(src.array(ix),limits=tag=="POSITION") for tag,ix in prim["attributes"].items()}
            f = src.array(prim["indices"]).reshape(-1,1)
            ps.append(dict(attributes=attrib,indices=w.array(f,5125),material=prim["material"]))
            pts = (src.array(prim["attributes"]["POSITION"])@rot.T+pos)*1000
            if n["name"]!="Landing__pad":
                inner = max(inner,np.linalg.norm(pts-C,axis=1).max())
        add(node,ps)
    cavity = A
    armor = []
    for spec in layouts(k):
        name = "Armor__"+spec[0]
        v,fs,n = panel(spec)
        faces = v[np.vstack(list(fs.values()))]
        ctr = faces.mean(axis=1)
        cavity = min(cavity,np.einsum("ijk,ik->ij",faces,ctr/np.linalg.norm(ctr,axis=1)[:,None]).min())
        anchor = n*A
        idx = w.array((v-anchor)*.001,limits=True)
        ps = []
        for m,f in fs.items():
            attr = dict(POSITION=idx)
            if m==16:
                uv = v[:,:2]*[1/185,-1/185]+[.5,.716145814]
                uv[:,1] = uv[:,1].clip(.623,.900)
                attr["TEXCOORD_0"] = w.array(uv)
            ps.append(dict(attributes=attr,indices=w.array(np.asarray(f).reshape(-1,1),5123),material=m))
        node = dict(name=name,translation=((anchor+C)*.001).tolist())
        if animate:
            from deploy import path
            times,positions,rotations = path(k,spec,anchor)
            track(len(g["nodes"]),"translation",times,positions*.001)
            track(len(g["nodes"]),"rotation",times,rotations)
        armor.append(name)
        add(node,ps)
    require(inner<cavity and A*np.sin(np.radians(180-176.6))>9.1,"clearance")
    g["nodes"][0]["children"] = list(range(1,len(g["nodes"])))
    g["buffers"] = [dict(byteLength=len(w.buf))]
    return pack(g,w.buf),dict(source=src.sha,armor=armor,inner_radius_mm=inner,
                              cavity_radius_mm=cavity,gap_mm=cavity-inner)


def save(dest,data):
    if dest.exists():
        require(dest.read_bytes()==data,"different existing file "+dest.name)
    else:
        with dest.open("xb") as f:
            f.write(data)


def closed(k):
    raw,info = new_core(k)
    root = HERE/k
    root.mkdir(exist_ok=True)
    save(root/"ball.glb",raw)
    v = verify.File(root/"ball.glb")
    outer,low = 0.,100.
    for n in v.nodes[1:]:
        rot,t = verify.rigid(n)
        for p in v.g["meshes"][n["mesh"]]["primitives"]:
            x = (v.array(p["attributes"]["POSITION"])@rot.T+t)*1000
            outer = max(outer,np.linalg.norm(x-C,axis=1).max())
            low = min(low,x[:,2].min())
    require(outer<174.932 and abs(low)<.0005,"closed bounds")
    info.update(sha256=v.sha,outer_mm=outer,floor_mm=low,nodes=len(v.nodes)-1)
    save(root/"ball.json",(json.dumps(info,indent=2)+"\n").encode())
    print(k,info["sha256"],len(info["armor"]),outer,low,info["gap_mm"],flush=True)


if __name__=="__main__":
    require((host.MAIL/"main-ready.txt").exists(),"readiness")
    host.LOCK.mkdir()
    try:
        for unit in ("4030","4052"):
            closed(unit)
    finally:
        host.LOCK.rmdir()
