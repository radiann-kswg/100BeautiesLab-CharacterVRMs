"""Read actual positions, faces, one-hot skin, albedo and motion from a single WIP VRM."""
import json
import sys
import struct
from collections import defaultdict
from pathlib import Path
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

    vrm,rest=decode(root/(model+"-WIP.vrm"))
    glb,read=vrm,rest
    nodes=glb["nodes"]
    indices=glb["skins"][0]["joints"]
    skin=read(glb["skins"][0]["inverseBindMatrices"])
    inv={i:Matrix(a.reshape(4,4).T.tolist()) for i,a in zip(indices,skin)}
    parents={child:i for i,n in enumerate(nodes) for child in n.get("children",[])}
    xyz0={}
    faces={}
    bind={}
    for i,n in enumerate(nodes):
        if "mesh" not in n:
            continue
        name=n['name']
        assert n['skin']==0
        g=glb['meshes'][n['mesh']]['primitives']
        assert len(g)==1
        a=g[0]['attributes']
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




import hashlib,bpy
class Capture:
    def __init__(self,folder):
        path=folder/(folder.name+'-WIP.vrm')
        doc,fetch=decode(path)
        self.source=hashlib.sha256(path.read_bytes()).hexdigest()
        self.nodes,self.bind,self.V,self.F,self.mats=read_rig(folder)
        self.parent={child:n['name'] for n in self.nodes if 'children' in n for child in n['children']}
        self.color={}
        for n in self.nodes:
            if 'mesh' not in n:continue
            p=doc['meshes'][n['mesh']]['primitives'][0]
            self.color[n['name']]=tuple(doc['materials'][p['material']].get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1]))
        self.rest={k:v[:,[0,2,1]]*[1,-1,1] for k,v in self.V.items()}
        self.conversion=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    def at(self,frame,resolve=False):
        mats=self.mats(frame-1)
        geom={}
        for k,v in self.V.items():
            i=self.bind[k];bone=self.nodes[i]['name']
            if resolve and bone.startswith('Guide'):bone=self.parent[i]
            a=mats[i]
            xyz=(v@a[:3,:3].T+a[:3,3])[:,[0,2,1]]*[1,-1,1]
            geom[k]=([Vector(p) for p in xyz],self.F[k],self.color[k],bone)
        return geom
    def create(self,s,parent=None):
        used={}
        self.objects={}
        for k,points in self.rest.items():
            m=bpy.data.meshes.new(k)
            m.from_pydata(points.tolist(),[],self.F[k]);m.update()
            if 'belt' in k or 'mantle' in k or 'guard' in k or 'wheel cap' in k:
                for poly in m.polygons:poly.use_smooth=True
                m.set_sharp_from_angle(angle=.4014)
            o=bpy.data.objects.new(k,m)
            s.collection.objects.link(o)
            o.parent=parent
            c=self.color[k]
            if c not in used:
                mat=bpy.data.materials.new('VRM albedo')
                mat.diffuse_color=c;used[c]=mat
            m.materials.append(used[c])
            bone=self.nodes[self.bind[k]]['name']
            o.vertex_groups.new(name=bone)
            if 'Pivot' in bone or (k.startswith('V2_') and any(t in k for t in ['tyre','wheel cap','carry ring','wheel disc',' hub','bit lamp']) and k[4:6] in ['L ','R ']):
                o['Storage']='Spherical sector'
            self.objects[k]=o
        return list(self.objects.values())
    def pose(self,frame):
        R=self.conversion
        transforms={i:R@Matrix(M.tolist())@R.transposed() for i,M in self.mats(frame-1).items()}
        for k,o in self.objects.items():o.matrix_basis=transforms[self.bind[k]]
def build_empty(folder):
    bpy.ops.wm.read_homefile(use_empty=True)
    s=bpy.context.scene
    s.world=bpy.data.worlds.new("Studio")
    take=Capture(folder)
    take.create(s)
    (folder/'capture.json').write_text(json.dumps(dict(source=folder.name+'-WIP.vrm',sha256=take.source,meshes=len(take.V),fps=24,action='CoreBay' if 'Armored' in folder.name else 'CoreDeploy'),indent=2))
    return s,take

