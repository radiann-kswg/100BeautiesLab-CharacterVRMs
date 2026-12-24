"""Validate BOTH exported files, then sample their shared rig at 96 Hz in Blender Python.
Run with blender -b --factory-startup --python-exit-code 1 --python check_export.py -- MODEL_DIR
"""
import json
import sys
import struct
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
from itertools import combinations

import numpy as np
from mathutils import Quaternion, Matrix, Vector
from mathutils.bvhtree import BVHTree


def decode(path):
    raw=path.read_bytes()
    magic,version,length,n,tag=struct.unpack_from("<4sIII4s",raw)
    assert (magic,version,length,tag)==(b"glTF",2,len(raw),b"JSON")
    doc=json.loads(raw[20:20+n])
    def fetch(idx):
        a=doc["accessors"][idx]
        v=doc["bufferViews"][a["bufferView"]]
        assert "byteStride" not in v and not a.get("sparse")
        width={"MAT4":16,"VEC3":3,"VEC4":4,"SCALAR":1}[a["type"]]
        fmt={5126:"<f4",5121:"u1",5123:"<u2",5125:"<u4"}[a["componentType"]]
        pos=28+n+v.get("byteOffset",0)+a.get("byteOffset",0)
        return np.frombuffer(raw,fmt,width*a["count"],pos).reshape(-1,width)
    return doc,fetch


def read_rig(root):
    model=root.name
    glb,read=decode(root/(model+"-motion.glb"))
    vrm,rest=decode(root/(model+"-WIP.vrm"))
    nodes=glb["nodes"]
    indices=glb["skins"][0]["joints"]
    skin=read(glb["skins"][0]["inverseBindMatrices"])
    assert np.array_equal(skin,rest(vrm["skins"][0]["inverseBindMatrices"]))
    assert indices==vrm["skins"][0]["joints"]
    inv={i:Matrix(a.reshape(4,4).T.tolist()) for i,a in zip(indices,skin)}
    parents={child:i for i,n in enumerate(nodes) for child in n.get("children",[])}
    xyz0={}
    faces={}
    bind={}
    for i,n in enumerate(nodes):
        if "mesh" not in n:
            if i in indices:
                assert n==vrm["nodes"][i]
            continue
        name=n["name"]
        assert all(vrm["nodes"][i][k]==v for k,v in n.items())
        assert n["skin"]==0
        g,v=[j["meshes"][n["mesh"]]["primitives"] for j in (glb,vrm)]
        assert len(g)==len(v)==1
        a,b=g[0]["attributes"],v[0]["attributes"]
        for attrib in ("POSITION","NORMAL","WEIGHTS_0","JOINTS_0"):
            assert np.array_equal(read(a[attrib]),rest(b[attrib])),(name,attrib)
        assert np.array_equal(read(g[0]["indices"]),rest(v[0]["indices"]))
        assert np.all(read(a["WEIGHTS_0"])==[1,0,0,0])
        joint,=np.unique(read(a["JOINTS_0"])[:,0])
        bind[name]=indices[joint]
        xyz0[name]=read(a["POSITION"])
        faces[name]=read(g[0]["indices"]).reshape(-1,3).tolist()

    # Ignore only the tiny unit-scale roundoff excluded by extract_motion.py.
    anim,=vrm["animations"]
    read=rest
    tracks={}
    for channel in anim["channels"]:
        target=channel["target"]
        sampler=anim["samplers"][channel["sampler"]]
        data=read(sampler["output"])
        prop=target["path"]
        if prop=="scale":
            assert np.max(abs(data-1))<.00005
            continue
        times=read(sampler["input"]).ravel()
        if len(times)==2:
            assert np.max(abs(data[1]-data[0]))<.000002
            data=np.repeat(data[:1],205,axis=0)
        else:
            assert sampler["interpolation"]=="LINEAR"
            assert np.max(abs(times*24-np.arange(205)))<.0001
        tracks[target["node"],prop]=data


    def q(a):
        return Quaternion((a[3],a[0],a[1],a[2])).normalized()


    def matrices(frame):
        step=min(int(frame),203)
        u=frame-step
        cache={}
        def pose(i):
            if i not in cache:
                node=nodes[i]
                p=tracks.get((i,"translation"))
                translation=Vector(node.get("translation",[0,0,0])) if p is None else Vector(p[step]).lerp(Vector(p[step+1]),u)
                rot=tracks.get((i,"rotation"))
                rotation=q(node.get("rotation",[0,0,0,1])) if rot is None else q(rot[step]).slerp(q(rot[step+1]),u).normalized()
                local=Matrix.Translation(translation) @ rotation.to_matrix().to_4x4()
                cache[i]=pose(parents[i]) @ local if i in parents else local
            return cache[i]
        return {i:np.array(pose(i) @ inv[i]) for i in indices}
    return nodes,bind,xyz0,faces,matrices



def points(folder):
    nodes,b,V,F,mats=read_rig(folder)
    m=mats(0)
    geom={n:(v@m[b[n]][:3,:3].T+m[b[n]][:3,3])*1000 for n,v in V.items()}
    return nodes,b,V,F,mats,geom
def verify(folder):
    nodes,b,V,F,mats,geom=points(folder)
    name=folder.name
    armed=name.endswith("-Armored")
    audit=json.loads((folder/"audit.json").read_text("utf8"))
    info=dict(model=name,samples=817,shared_vertex_data=True,parts=len(b),sample_hz=96)
    ids=list(b)
    indices=list(dict.fromkeys(b.values()))
    offsets=np.array([indices.index(b[k]) for k in ids])
    motion=np.array([[m[i] for i in indices] for m in (mats(j*.25) for j in range(817))])
    rot=motion[:,:,:3,:3]
    delta=(motion[:,:,:3,3]-motion[0,:,:3,3])*1000
    # Both actions must be Euclidean isometries at every sampled time.
    info["orthogonality_error"]=float(abs(rot.transpose(0,1,3,2)@rot-np.eye(3)).max())
    info["rotation_drift"]=float(abs(rot-rot[0]).max())
    info["return_mm"]=float(np.linalg.norm(delta[-1],axis=-1).max())
    assert np.linalg.det(rot).min()>.9999 and info["orthogonality_error"]<1e-4 and (not armed or info["rotation_drift"]<1e-4) and abs(rot[-1]-rot[0]).max()<1e-5 and info["return_mm"]<.01,info
    low=np.array([g.min(axis=0) for g in geom.values()])
    high=np.array([g.max(axis=0) for g in geom.values()])
    dy=delta[348,offsets,1]
    info["height_mm"]=float((high[:,1]+dy).max()-(low[:,1]+dy).min())
    info["bottom_mm"]=float((low[:,1]+dy).min())
    info["lowest_in_cycle_mm"]=float((low[None,:,1]+delta[:,offsets,1]).min())
    if not armed:
        def pose_at(i):
            return {n:(v@motion[i,offsets[j],:3,:3].T+motion[i,offsets[j],:3,3])*1000 for j,(n,v) in enumerate(V.items())}
        final=pose_at(348)
        info['height_mm']=max(p[:,1].max() for p in final.values())-min(p[:,1].min() for p in final.values())
        info['bottom_mm']=min(p[:,1].min() for p in final.values())
        info['lowest_in_cycle_mm']=min(float(np.min(delta[:,offsets[i],1]+low[i,1])) if abs(rot[:,offsets[i]]-rot[0,offsets[i]]).max()<1e-5 else min(float((v@M[1,:3]+M[1,3]).min()*1000) for M in motion[:353:4,offsets[i]]) for i,v in enumerate(V.values()))
        import hashlib
        src=folder.resolve().parent.parent.parent/'WIP10/Source'/(name+'-normal-design-v2.glb')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==audit['source_sha256']
        sys.path.insert(0,str(src.parent.parent))
        from readsource import source
        raw=source(src)
        all_pts=np.vstack([v for v,_,_ in raw.values()])
        points_new=np.vstack([v for n,v in final.items() if n.startswith('V2_')])[:,[0,2,1]]*[1,-1,1]
        info['bounds_delta_mm']=float(max(abs(all_pts.max(0)-points_new.max(0)).max(),abs(all_pts.min(0)-points_new.min(0)).max()))
        info['skin']=json.loads((folder.resolve().parent.parent.parent/'WIP13/series13'/name/'machining.json').read_text())
    exp=audit["spec"]["height_mm"] if armed else audit["height_mm"]
    assert abs(info["height_mm"]-exp)<.01 and abs(info["bottom_mm"]-(60 if name.startswith("7274IS27-") else 16 if name=="7274IS27" else 0))<.01,info
    if armed:
        ref=folder.parent.parent/name.split("-")[0]
        _,bb,_,ff,_,gg=points(ref)
        assert {"Core_"+k for k in bb}=={k for k in b if k.startswith("Core_")}
        offset=np.array([0,audit["center_mm"][2]-174.7,0])
        e=0
        for k,p in gg.items():
            q=geom["Core_"+k]
            assert len(ff[k])==len(F["Core_"+k])
            p=p+offset
            if p.shape!=q.shape or abs(q-p).max()>.005:
                from mathutils.kdtree import KDTree
                def compare(x,y):
                    tree=KDTree(len(y))
                    for i,v in enumerate(y):tree.insert(v,i)
                    tree.balance()
                    return max(tree.find(v)[2] for v in x)
                diff=max(compare(p,q),compare(q,p))
            else:diff=float(np.linalg.norm(p-q,axis=1).max())
            e=max(e,diff)
        info.update(core_delta_mm=e,core_objects=len(bb))
        assert e<.01,(name,e)
        tray=indices.index(next(b[n] for n in b if n.startswith("Core_")))
        info["extraction_mm"]=float(np.max(abs(delta[:,tray,2])))
        assert abs(info["extraction_mm"]-490)<.01
        # A moving bounding sphere for the entire core, tested against every
        # exterior AABB including the shutter shoes and guides on each sample.
        center=np.array([0,audit["center_mm"][2],0])+delta[:,tray,:]
        outside=[i for i,n in enumerate(ids) if not n.startswith("Core_")]
        gaps={}
        for i in outside:
            p=center-delta[:,offsets[i]]
            gap=np.linalg.norm(p-np.clip(p,low[i],high[i]),axis=1).min()-audit["core_radius_mm"]
            if gap<=0:gaps[ids[i]]=round(float(gap),4)
        info["core_obstacles"]=gaps
    else:
        info["diameter_mm"]=2*max(float(np.linalg.norm(g-[0,174.7,0],axis=1).max()) for g in geom.values())
        assert info["diameter_mm"]<350
    # Surface intersection scan at whole frames, skipping pairs whose relative
    # trajectory is constant. Place each BVH only when needed.
    x,y=np.triu_indices(len(b),1)
    varied=np.max(abs(delta[348,offsets[x]]-delta[348,offsets[y]]),axis=1)>.01
    if armed:
        varied &= np.array([not ids[i].startswith("Core_") for i in x]) & np.array([not ids[i].startswith("Core_") for i in y])
    x,y=x[varied],y[varied]
    seen={}
    summary={}
    for i in (range(0,351,4) if armed else [0,100,164,220,244,300,348]):
        d=delta[i,offsets,:]
        l,h=low+d,high+d
        if not armed:
            cloud=pose_at(i)
            l=np.array([p.min(axis=0) for p in cloud.values()])
            h=np.array([p.max(axis=0) for p in cloud.values()])
        stats=[0,0,0]
        hits=np.all((l[x]+.01<h[y])&(l[y]+.01<h[x]),axis=1)
        trees={}
        def tree(a):
            if a not in trees:
                k=ids[a]
                trees[a]=BVHTree.FromPolygons((geom[k]+d[a] if armed else cloud[k]).tolist(),F[k],all_triangles=True)
            return trees[a]
        for a,c in zip(x[hits],y[hits]):
            pair=ids[a]+" / "+ids[c]
            if armed and pair in seen:continue
            if tree(a).overlap(tree(c)):
                stats[int(ids[a].startswith("V2_"))+int(ids[c].startswith("V2_"))]+=1
                seen.setdefault(pair,i//4+1)
        if not armed:summary[i//4+1]=stats
    info['overlapping_pairs_by_sample_aux_mixed_skin']=summary
    info["moving_surface_pairs"]=seen
    (folder/"export-audit.json").write_text(json.dumps(info,indent=2,default=float)+"\n")
    print(name,len(seen),str(info.get("core_obstacles",summary))[:220],info.get("bounds_delta_mm"),flush=True)
if __name__=="__main__":
    for arg in sys.argv[sys.argv.index("--")+1:]:
        verify(Path(arg))
