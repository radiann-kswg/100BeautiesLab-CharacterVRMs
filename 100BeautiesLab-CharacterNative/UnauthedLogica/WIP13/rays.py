"""Radial silhouette and visual solidity from actual VRM surfaces. Values in mm."""
from pathlib import Path
import re
import sys,json,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture,decode
def probe(path):
    x=Capture(path)
    doc,read=decode(path/(path.name+'-WIP.vrm'))
    assert not any('Pivot' in node.get('name','') for node in x.nodes)
    assert all(not re.match(r'^(LTI_)?[LR](belt|guard|mantle)\d',k) for k in x.V)
    assert all('weights' not in m and not any('targets' in p for p in m['primitives']) for m in doc['meshes'])
    assert all(ch['target']['path'] in ('translation','rotation') for a in doc['animations'] for ch in a['channels'])
    assert any(k.startswith("LTI_V2_") for k in x.V)
    M=x.mats(0);v=[];f=[];num=0
    for k,t in x.V.items():
        m=M[x.bind[k]]
        p=(t@m[:3,:3].T+m[:3,3])*1000-[0,174.7,0]
        f.append(np.array(x.F[k])+num);v.append(p)
        num+=len(p)
    v=np.vstack(v);f=np.vstack(f)
    b=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    i=np.arange(6000)
    a=i*(np.pi*(3-5**.5));z=1-(2*i+1)/len(i)
    r=np.sqrt(1-z*z)
    views=np.c_[r*np.cos(a),r*np.sin(a),z]
    d=[]
    for vec in views:
        u=Vector(vec)
        dist=b.ray_cast(u*190,-u,190)[3]
        d.append(190-dist if dist!=None else 0)
    d=np.array(d)
    return dict(model=path.name,meshes=len(x.V),triangles=len(f),sha256=x.source,diameter_bound_mm=float(2*np.linalg.norm(v,axis=1).max()),spans_mm=np.round(np.ptp(v,axis=0)[[0,2,1]],2).tolist(),mean_radius_mm=round(d.mean(),2),percent_at_90=round(float(100*np.mean(d>=174.6*.9)),2),percent_at_80=round(float(100*np.mean(d>=174.6*.8)),2),empty=int(sum(d==0)))
allrows=[]
for root in sorted(Path("series13").glob("7274IS*")):
    row=probe(root);print(root.name,row['spans_mm'],row['percent_at_90'],row['empty'],flush=True);allrows.append(row)
Path('rays.json').write_text(json.dumps(allrows,indent=2))
