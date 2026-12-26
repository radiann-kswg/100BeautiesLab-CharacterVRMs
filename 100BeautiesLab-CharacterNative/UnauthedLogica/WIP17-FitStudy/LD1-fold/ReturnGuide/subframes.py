"""Interpolated surface audit of the changed leaf and both bearings against the left belt."""
from pathlib import Path
import json,sys
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import here,src,target,File,digest
N=64

def sample(values,quat):
    t=np.arange(N)[None,:,None]/N
    a,b=values[:-1,None],values[1:,None]
    if quat:
        dot=(a*b).sum(-1,keepdims=True)
        b=np.where(dot<0,-b,b)
        phase=np.arccos(np.minimum(abs(dot),1.))
        d=np.sinc(phase/np.pi)
        frames=(a*(1-t)*np.sinc((1-t)*phase/np.pi)+b*t*np.sinc(t*phase/np.pi))/d
    else:frames=a+(b-a)*t
    return np.vstack((frames.reshape(-1,values.shape[-1]),values[-1:]))

def rot(q):
    x,y,z,w=(q/np.linalg.norm(q,axis=1,keepdims=True)).T
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),
        1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(-1,3,3)

def audit(path):
    m=File(path)
    obj='Service FoldL0_0 '
    belt='BeltL'
    inv=m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    nodes=m.nodes
    parent={ch:i for i,node in enumerate(nodes) for ch in node.get('children',[])}
    vertices=[];faces=[];offset=0;pieces={}
    for node in nodes:
        if 'mesh' not in node:continue
        for p in m.doc['meshes'][node['mesh']]['primitives']:
            a=p['attributes']
            key=nodes[m.joints[m.get(a['JOINTS_0'])[0,0]]]['name']
            if key!=belt and not node['name'].startswith(obj):continue
            v=m.get(a['POSITION']).astype(float)*1000
            f=m.get(p['indices']).astype(int).reshape(-1,3)
            if key==belt:
                vertices.append(v);faces.append(f+offset);offset+=len(v)
            else:
                assert key=='FoldL0_0'
                pieces[node['name']]=(v,f.tolist())
    assert len(pieces)==4
    body=BVHTree.FromPolygons(np.vstack(vertices).tolist(),np.vstack(faces).tolist(),all_triangles=True)
    result={'sha256':digest(path)}
    for clip in m.doc['animations']:
        if not clip['name'].startswith('To'):continue
        tracks={}
        for channel in clip['channels']:
            t=channel['target'];sampler=clip['samplers'][channel['sampler']]
            assert sampler.get('interpolation','LINEAR')=='LINEAR' and t['path']!='scale'
            tracks[t['node'],t['path']]=m.get(sampler['output']).astype(float)
        count=(145-1)*N+1
        def pose(k):
            node=nodes[k]
            a=np.tile(np.eye(4),(count,1,1))
            for p,identity in (('rotation',[0,0,0,1]),('translation',[0,0,0])):
                data=tracks.get((k,p))
                vals=sample(data,p=='rotation') if data is not None else np.array([node.get(p,identity)])
                if p=='rotation':a[:,:3,:3]=rot(vals)
                else:a[:,:3,3]=vals
            return pose(parent[k])@a if k in parent else a
        def skin(key):
            i=m.lut[key]
            return pose(i)@inv[m.joints.index(i)]
        relation=np.linalg.inv(skin(belt))@skin('FoldL0_0')
        data={}
        for part,(leaf,triangles) in pieces.items():
            points=leaf@relation[:,:3,:3].transpose(0,2,1)+1000*relation[:,None,:3,3]
            hits=[1+i/N for i,v in enumerate(points) if body.overlap(BVHTree.FromPolygons(v.tolist(),triangles,all_triangles=True))]
            data[part]=hits
        combined=sorted({f for frames in data.values() for f in frames})
        result[clip['name']]=dict(samples=count,hits=combined,byPart=data)
    return result
report=dict(pairs=['BeltL','FoldL0_0'],steps=N,before=audit(src),trial=audit(target))
(here/'subframes.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
for a in ('before','trial'):
    for k in ('ToGatling','ToTwin'):
        h=report[a][k]['hits']
        print(a,k,len(h),h[:1],h[-1:])
