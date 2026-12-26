"""Check that every fitting reaches its own rigid carrier, via a chain of contacts.

Run in Blender with -- paired numbers. Surface contact is intentional here;
region_pairs.py separately tests intersections between parts that move apart.
"""
from pathlib import Path
from collections import defaultdict
import sys
import json
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paired import File,packet,tag,scratch,digest,numbers,np


def run(n):
    src=packet(n)
    folder=scratch/tag(n)
    path=folder/src.name
    base=File(src)
    trial=File(path)
    manifest=json.loads((folder/'details.json').read_bytes())
    assert digest(path)==manifest['result']
    audit=defaultdict(list)
    base_geometries=defaultdict(list)
    for node in base.nodes:
        if 'mesh' not in node: continue
        for primitive in base.doc['meshes'][node['mesh']]['primitives']:
            attr=primitive['attributes']
            bone=base.nodes[base.joints[base.get(attr['JOINTS_0'])[0,0]]]['name']
            if bone=='Core' or bone=='GuestCore':continue
            points=base.get(attr['POSITION'])*1000
            faces=base.get(primitive['indices']).reshape(-1,3)
            base_geometries[bone].append((points,faces))
    for mesh in manifest['assemblies']:
        node=next(nd for nd in trial.nodes if nd['name']==mesh['mesh'])
        primitive,=trial.doc['meshes'][node['mesh']]['primitives']
        attr=primitive['attributes']
        points=trial.get(attr['POSITION'])*1000
        faces=trial.get(primitive['indices']).reshape(-1,3)
        start=0
        for item in mesh['parts']:
            f=faces[start:start+item['triangles']]
            used, ix=np.unique(f,return_inverse=True)
            audit[mesh['bone']].append((item['part'],points[used],ix.reshape(-1,3)))
            start+=len(f)
        assert start==len(faces)
    loose=[]
    counts={}
    for k,parts in audit.items():
        V,F=[],[]
        offset=0
        for v,f in base_geometries[k]:
            V.extend(v.tolist())
            F.extend((f+offset).tolist())
            offset+=len(v)
        base_tree=BVHTree.FromPolygons(V,F,all_triangles=True)
        trees=[BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True) for _,v,f in parts]
        reached={i for i,a in enumerate(trees) if base_tree.overlap(a)}
        direct=len(reached)
        while True:
            extra={i for i,a in enumerate(trees) if i not in reached and any(a.overlap(trees[j]) for j in reached)}
            if not extra:break
            reached.update(extra)
        for i,(label,v,f) in enumerate(parts):
            if i not in reached:loose.append([k,label,v.mean(0).round(1).tolist()])
        counts[k]=dict(direct=direct,joined=len(reached),total=len(trees))
    report=dict(model=path.name,sha256=manifest['result'],carriers=counts,loose=loose)
    (folder/'mounts.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf8',newline='\n')
    print(n,'loose',len(loose),str(loose[:3]),flush=True)
    return loose


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else numbers
    results=[run(x) for x in args]
    assert not any(results)
