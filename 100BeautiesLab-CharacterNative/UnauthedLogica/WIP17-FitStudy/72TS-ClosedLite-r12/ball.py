"""Supported transfer core for r12. Static use only; no path or animation changes."""
from source12 import *
from skin import check_mesh

def anchors(k):
    rows=json.loads((R12/k/"mounts.json").read_bytes())
    return set(j for row in rows for j in row["faces"])

def dial(k):
    path=OLD/k/("rolling/CoreDeploy.glb" if k=="4052" else "CoreDeploy.glb")
    old=verify.File(path)
    study=json.loads((R11/k/"study.json").read_bytes())
    assert old.sha in study.values()
    return old

def bolt(n,k,old,spec,original,start,stats):
    # Rebuild the exact r11 indexing, then take a subset of the original rings.
    source=next(q for q in old.nodes if q["name"]==n["name"])
    ps=old.g["meshes"][source["mesh"]]["primitives"]
    v=old.array(ps[0]["attributes"]["POSITION"]).astype(float)*1000
    fs={p["material"]:old.array(p["indices"]).astype(int).reshape(-1,3) for p in ps}
    anchor=np.asarray(n["translation"])*1000-C
    count=Counter()
    xyz,groups=detail(spec,v,fs,anchor,count)
    xyz=(xyz*.001).astype("f").astype(float)*1000
    loc={}
    masks={}
    for m,x,f,u in original:
        indices=np.asarray(groups[m],int)
        assert np.array_equal(xyz[indices],x[f])
        loc[m]=np.arange(start,start+len(f))
        masks[m]=np.ones(len(f),bool)
        start+=len(f)
    dark=np.asarray(groups[4])
    vals,freq=np.unique(dark[:,2],return_counts=True)
    centers=vals[freq==12]
    assert len(centers)==count["bolts"],(n["name"],count,len(centers))
    stats["bolts"]+=len(centers)
    extra={3:[],4:[],5:[]}
    for c in centers:
        i=c-84
        for m in extra:
            faces=np.asarray(groups[m])
            masks[m]&=~((faces.max(1)>=i+12)&(faces.max(1)<=c))
        # Keep the complete 12-sided original opening and the hex socket.
        for j in range(6):
            a=i+(2*j-2)%12
            b=i+(2*j-1)%12
            d=i+2*j
            p=i+24+(2*j-2)%12
            q=i+24+2*j
            extra[4].extend([(a,b,p),(b,d,q),(b,q,p)])
            for delta,mat in [(36,3),(48,5),(60,3)]:
                a,b=p,q
                p=i+delta+12+(2*j-2)%12
                q=i+delta+12+2*j
                extra[mat].extend([(a,b,q),(a,q,p)])
            extra[4].append((p,q,c))
    closed={}
    result=[]
    for m,x,f,u in original:
        keep=masks[m]
        closed[m]=np.asarray(groups[m],int)[keep]
        result.append((m,x,f[keep],u,loc[m][keep]))
        if m in extra:
            nf=np.asarray(extra[m],int)
            closed[m]=np.vstack((closed[m],nf))
            result.append((m,xyz,nf,None,np.full(len(nf),-1,int)))
    check_mesh(xyz,closed)
    return result

def compact(k,folder):
    src=verify.File(R12/k/"ball.glb")
    assert src.sha==SOURCE[k]
    old=dial(k)
    hits=np.load(D/(k+"-visibility.npz"))["hits"]
    anchor=anchors(k)
    must=set(anchor)
    stats=Counter()
    specs={s[0]:s for s in layouts(k)}
    rows=[]
    fixed=0
    candidates=[]
    offset=0
    for n in src.nodes[1:]:
        name=n["name"]
        pieces=list(geometry(src,n))
        start=offset
        data=[]
        for m,x,f,u in pieces:
            ids=np.arange(offset,offset+len(f))
            data.append((m,x,f,u,ids))
            offset+=len(f)
        if name.startswith("Armor__"):
            data=bolt(n,k,old,specs[name[7:]],pieces,start,stats)
        elif name.startswith("Arm__"):
            stats["arm_nodes"]+=1
        elif not name.startswith("Landing__") and name!="Head__Plaque":
            # Carry at least one original surface per rigid part and every seat.
            must.add(start+int(hits[start:offset].argmax()))
        rows.append([])
        for m,x,f,u,ids in data:
            mask=np.ones(len(f),bool)
            optional=np.zeros(len(f),bool)
            if name.startswith("Armor__"):
                if m==4:
                    pt=x+np.array(n["translation"])*1000-C
                    optional=np.linalg.norm(pt,axis=1)[f].max(1)<173.71
            elif name.startswith("Arm__"):
                if "__Slide" in name:
                    # Only the outer skin of each nested barrel. Same full length and radius.
                    rad=np.linalg.norm(x[:,:2],axis=1)
                    mask=rad[f].min(1)>rad.max()-.00001
                    mask&=np.ptp(x[f,2],axis=1)>.00001
                stats["arm_triangles"]+=int(mask.sum())
            elif not name.startswith("Landing__") and name!="Head__Plaque":
                optional[:]=True
            assert np.all(ids[optional]>=0)
            candidates.extend(ids[optional].tolist())
            mask&=~optional
            fixed+=int(mask.sum())
            rows[-1].append((m,x,f,u,ids,mask,optional))
    assert offset==len(hits)
    budget=BUDGET[k]-500
    print(k,"fixed",fixed,"capacity",budget-fixed,"anchors",len(anchor),stats,flush=True)
    assert budget>fixed+len(must)
    priorities=hits.astype(float)
    priorities[list(must)]=1.e9
    order=np.asarray(candidates,int)
    order=order[np.argsort(-priorities[order],kind="stable")]
    picked=np.zeros(offset+1,bool)
    picked[order[:budget-fixed]]=True
    stats["selected_hits"]=int(hits[order[:budget-fixed]].sum())
    stats["available_hits"]=int(hits[order].sum())
    stats["source"]=offset
    stats["seats"]=len(anchor)
    stats["fixed"]=fixed
    g=deepcopy(src.g)
    g.update(accessors=[],bufferViews=[])
    g["asset"]["generator"]="72TS r12 closed transfer only"
    w=build.Writer(g)
    for image in g["images"]:
        image["bufferView"]=w.blob(src.view(image["bufferView"]))
    for n,row in zip(g["nodes"][1:],rows):
        bymat={}
        for m,x,f,u,ids,mask,optional in row:
            keep=mask|(optional&picked[ids])
            must.difference_update(ids[keep])
            if not keep.any():continue
            bymat.setdefault(m,[]).append((x,f[keep],u))
        prim=[]
        assert bymat,n["name"]
        for m,parts in bymat.items():
            x,f,u=parts[0]
            for y,ff,_ in parts[1:]:
                assert u is None
                f=np.vstack((f,ff.astype(int)+len(x)))
                x=np.vstack((x,y))
            i,j=np.unique(f.ravel(),return_inverse=True)
            assert len(i)<65536
            attr={"POSITION":w.array(x[i]*.001,limits=True)}
            if u is not None:attr["TEXCOORD_0"]=w.array(u[i])
            prim.append(dict(attributes=attr,indices=w.array(j.reshape(-1,1),5123),material=int(m)))
            stats["total"]+=len(f)
        g["meshes"][n["mesh"]]["primitives"]=prim
    assert not must,must
    assert stats["total"]==budget
    g["buffers"][0]["byteLength"]=len(w.buf)
    print(k,stats,flush=True)
    save(folder/"ball.glb",pack(g,w.buf))
    return stats

def run(work):
    for k in SOURCE:
        folder=work/k
        folder.mkdir()
        compact(k,folder)

if __name__=="__main__":execute(run)
