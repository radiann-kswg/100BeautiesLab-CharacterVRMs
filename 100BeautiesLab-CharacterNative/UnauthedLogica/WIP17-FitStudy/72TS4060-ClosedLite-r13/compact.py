"""4060 transfer only. Subset of original faces, identical winding, names and rigid poses."""
from source13 import *
DOCK=D.parent/"72TS4060-BodyDock-r12"/"4060"/"dock.glb"
DOCK_SHA="aa368ddf29eff02f55966383d94ff04e058b036d68888dfeddcc9cb82117ac45"

def countdock():
    model=verify.File(DOCK)
    assert model.sha==DOCK_SHA
    def count(n):
        if "mesh" not in n:return 0
        return sum(model.g["accessors"][p["indices"]]["count"]//3 for p in model.g["meshes"][n["mesh"]]["primitives"])
    total=sum(count(n) for n in model.nodes)
    core=sum(count(n) for n in model.nodes if n["name"]=="Transfer__Core")
    assert (total,core)==(355250,209268)
    return total-core

def scan(src):
    offset=0
    rows=[]
    pts=[]
    for n in src.nodes[1:]:
        r,t=verify.rigid(n)
        name=n["name"]
        for m,x,f,uv in geometry(src,n):
            xyz=(x@r.T+t*1000-C)[f]
            radius=np.linalg.norm(xyz,axis=2).max(1)
            skin=name.startswith(("Armor__","Landing__")) or name=="Head__Plaque"
            data=np.empty((len(f),3,4),float)
            data[:,:,:3]=xyz
            data[:,:,3]=1+m+50*skin
            pts.append(data)
            rows.append((n,m,x,f,uv,radius,slice(offset,offset+len(f))))
            offset+=len(f)
    return rows,np.vstack(pts)

def choose(rows,base):
    hits=np.load(D/"4060-visibility.npz")["hits"]
    assert len(hits)==len(base)==258412
    keep=np.zeros(len(hits),bool)
    protected=0
    weights=hits.astype(float)
    a,b,c=base[:,:,:3].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    weights+=np.minimum(.1,area*.0002)
    for n,m,x,f,uv,radius,s in rows:
        name=n["name"]
        high=radius>=174.5999
        protected+=int(high.sum())
        keep[s]=high
        if name.startswith("Landing__") or name=="Head__Plaque" or m in (9,16) or uv is not None:
            keep[s]=True
        if name.startswith(("Arm__","Link__","Strut")):
            weights[s]*=1.7
        # Keep every primitive and prefer large original surfaces on buried pieces.
        count=4 if name.startswith(("Arm__","Link__","Strut")) else 1
        if keep[s].sum()<count:
            keep[s][np.argsort(-weights[s],kind="stable")[:count]]=True
    # Keep an incident face for every extremal point even in recessed regions.
    cloud=base[:,:,:3].reshape(-1,3)
    surface=np.flatnonzero(np.linalg.norm(cloud,axis=1)>173.)
    edge=ConvexHull(cloud[surface])
    inner=-edge.equations[:,3].max()
    assert inner>173.
    extremal=surface[edge.vertices]
    keep[extremal//3]=True
    mandatory=int(keep.sum())
    print("outer",protected,"hull",len(extremal),"inner",inner,"mandatory",mandatory,flush=True)
    assert mandatory<=BUDGET
    candidates=np.flatnonzero(~keep)
    order=candidates[np.argsort(-weights[candidates],kind="stable")]
    keep[order[:BUDGET-mandatory]]=True
    assert keep.sum()==BUDGET
    return keep,dict(source=len(keep),total=int(keep.sum()),outer_faces=protected,
                     hull_vertices=len(extremal),inner_radius_mm=float(inner),mandatory=mandatory,
                     visible_samples=int(hits.sum()),retained_samples=int(hits[keep].sum()))

def write(src,rows,keep,path):
    g=deepcopy(src.g)
    del g["animations"]
    g["asset"]["generator"]="72TS4060 / transfer only r13"
    g.update(accessors=[],bufferViews=[])
    w=build.Writer(g)
    for image in g["images"]:
        image["bufferView"]=w.blob(src.view(image["bufferView"]))
    for mesh in g["meshes"]:mesh["primitives"]=[]
    for n,m,x,f,uv,radius,s in rows:
        fs=f[keep[s]]
        assert len(fs)>0
        i,j=np.unique(fs.ravel(),return_inverse=True)
        assert len(i)<65536
        attr={"POSITION":w.array(x[i]*.001,limits=True)}
        if uv is not None:attr["TEXCOORD_0"]=w.array(uv[i])
        g["meshes"][n["mesh"]]["primitives"].append(dict(material=m,attributes=attr,indices=w.array(j.reshape(-1,1),5123)))
    g["buffers"][0]["byteLength"]=len(w.buf)
    save(path,pack(g,w.buf))

def test(work):
    d=work/"4060"
    d.mkdir()
    src=source()
    body=countdock()
    rows,base=scan(src)
    keep,counts=choose(rows,base)
    path=d/"ball.glb"
    write(src,rows,keep,path)
    lite=verify.File(path)
    assert "animations" not in lite.g and "skins" not in lite.g
    for key in ("nodes","materials","textures","samplers","scenes"):
        assert lite.g.get(key)==src.g.get(key)
    for x,y in zip(src.g["images"],lite.g["images"],strict=True):
        assert src.view(x["bufferView"])==lite.view(y["bufferView"])
    reduced,test=scan(lite)
    assert np.array_equal(base[keep],test)
    assert len(test)==BUDGET
    counters=Counter()
    serial=[]
    for (n,m,x,f,uv,rad,s),(q,b,y,g,tex,r,_) in zip(rows,reduced,strict=True):
        assert n==q and m==b and np.array_equal(x[f[keep[s]]],y[g])
        assert keep[s][rad>=174.5999].all()
        if uv is not None:
            assert keep[s].all() and np.array_equal(uv[f],tex[g])
            serial.append((n["name"],len(f)))
        counters[n["name"].split("__")[0]]+=len(g)
    assert serial and serial[0][0]=="Armor__Coil07"
    maximum=float(np.linalg.norm(test[:,:,:3],axis=2).max())
    floor=float(test[:,:,2].min()+C[2])
    assert maximum<175 and abs(floor)<.0001 and len(lite.nodes)==1526
    print("saved",lite.sha,counts,counters,serial,maximum,floor,flush=True)
    np.savez(d/"vis.npz",original=base.astype("f").reshape(-1,4),lite=test.astype("f").reshape(-1,4))
    host.blender(D/"compare.py",work)
    os.environ["NODE_PATH"]=str(host.MAIL.parent/"72ius-vrm-r01"/"node_modules")
    host.run(shutil.which("node"),"--v8-pool-size=1",D/"validate.cjs",work)
    diff=json.loads((d/"difference.json").read_bytes())
    stats=dict(unit="4060",input=src.sha,normal_vrm=VRM,ball=lite.sha,sha256=lite.sha,dock_glb=DOCK_SHA,body_dock=body,
               estimated_total=body+len(test),reserve=250000-body-len(test),counts=counts,
               parts=len(lite.nodes)-1,parts_by_group=Counter(n["name"].split("__")[0] for n in lite.nodes[1:]),
               triangles_by_group=counters,serial=serial,closed_radius_mm=maximum,floor_mm=floor,views=diff["totals"])
    out=D/"review" if "--preview" in sys.argv else D
    out.mkdir(exist_ok=True)
    for fn in ("difference.json","ball.glb"):save(out/fn,(d/fn).read_bytes())
    save(out/"study.json",(json.dumps(stats,indent=2)+"\n").encode())
    buf=io.BytesIO()
    np.savez_compressed(buf,indices=np.flatnonzero(keep).astype("<i4"))
    save(out/"original-faces.npz",buf.getvalue())

if __name__=="__main__":execute(test)
