"""One fixed return near the left belt. All original tracks remain byte-identical."""
from pathlib import Path
import sys,json
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File,digest
parent=here.parent/'Swivel/755IU-LD1'
dest=here/'755IU-LD1'
src=parent/'755IU-LD1-Armored-WIP.vrm'
target=dest/src.name
assert digest(src)=='54fe58a9f5be8362d4cfc5021ace22262956d6113e8ead100bd0d5d211c8a148'

def generate():
    m=File(src)
    node,=[n for n in m.nodes if n.get('name')=='Service FoldL0_0 150']
    p,=m.doc['meshes'][node['mesh']]['primitives']
    attr=p['attributes']
    assert set(attr)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
    v=m.get(attr['POSITION']).astype(float)*1000
    lo,hi=v.min(0),v.max(0)
    assert v.shape==(36,3)
    j=m.get(attr['JOINTS_0'])[0,0]
    assert m.nodes[m.joints[j]]['name']=='FoldL0_0'
    dx,dy=1.7365,9.8481
    sections=[]
    for s,offset in [(0,0),(.21,1),(.79,1),(1,0)]:
        z=lo[2]+s*(hi[2]-lo[2])
        sections.extend([(x+dx*offset,y+dy*offset,z) for x,y in
            [(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])]])
    quads=[(3,2,1,0),(12,13,14,15)]+[(k,k//4*4+(k+1)%4,k//4*4+(k+1)%4+4,k+4) for k in range(12)]
    faces=[t for a,b,c,d in quads for t in ((a,b,c),(a,c,d))]
    xyz=np.array(sections)[faces]*.001
    norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    assert np.einsum('ij,ij->',xyz[:,0],norm)>0
    norm=norm/np.linalg.norm(norm,axis=1,keepdims=True)
    nv=len(faces)*3
    attr.update(POSITION=m.put(xyz.reshape(-1,3),bounds=True),NORMAL=m.put(norm.repeat(3,0)),
        JOINTS_0=m.put(np.tile([j,0,0,0],(nv,1)),5123),WEIGHTS_0=m.put(np.tile([1,0,0,0],(nv,1))))
    p['indices']=m.put(np.arange(nv)[:,None],5125)
    dest.mkdir(exist_ok=True)
    m.write(target)
    for path in parent.glob('*-Armored-*.json'):
        (dest/path.name).write_bytes(path.read_bytes())
    a,b=File(src),File(target)
    assert b.bin[:len(a.bin)]==a.bin
    for k in ('animations','skins','nodes','materials','extensions','scenes'):
        assert a.doc[k]==b.doc[k]
    changed=[i for i,(x,y) in enumerate(zip(a.doc['meshes'],b.doc['meshes'])) if x!=y]
    assert changed==[node['mesh']] and len(a.doc['meshes'])==len(b.doc['meshes'])
    g=b.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
    pts=b.get(g['POSITION']).astype(float)*1000
    delta=max(min(np.linalg.norm(pts-u,axis=1)) for u in v)
    assert delta<.0001
    manifest=dict(base=digest(src),candidate=digest(target),node=node['name'],addedTriangles=len(faces)-12,
        offsetsMm=[dx,dy],endFaceCornerErrorMm=delta,
        motion={u.name:digest(u) for u in parent.glob('*-Armored-*.json')})
    for file,expected in manifest['motion'].items():assert digest(dest/file)==expected
    (here/'candidate.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    print(manifest['candidate'],delta)
def gpu_readback():
    from gpu import inspect
    result=inspect('LD1-ReturnGuide',target)
    base=json.loads((parent/'cuda.json').read_bytes())
    assert result['sha']==digest(target) and result['triangles']==244568
    for k,v in result['motion'].items():
        old=base['motion'][k]
        print(k,v['frames'],v['orthogonal'],v['floor'])
        assert v['frames']==old['frames'] and v['orthogonal']<1.e-5
        assert np.allclose(v['floor'],old['floor'],atol=.001)
    (dest/'cuda.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    if '--cuda' in sys.argv:gpu_readback()
    else:generate()
