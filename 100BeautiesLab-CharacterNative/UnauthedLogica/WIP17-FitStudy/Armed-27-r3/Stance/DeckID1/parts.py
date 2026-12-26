"""Read the posed, rigid r3 model in glTF coordinates, millimetres."""
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from review import File, np, poses, assets, json, hashlib, basis
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
path, = assets.glob('*/Armed/755IU-ID1/*.vrm')
sha=hashlib.sha256(path.read_bytes()).hexdigest()
assert sha==json.loads((here.parent/'Review/review.json').read_bytes())['units']['ID1']['sha256']
m=File(path)
lights=json.loads(next(path.parent.glob('*-lights.json')).read_bytes())
clips={c['name']:poses(m,c) for c in m.doc['animations']}
bones=[m.nodes[j]['name'] for j in m.joints]
materials=m.doc['materials']
names=[t['name'].removeprefix('ID1 ') for t in materials]

def sections():
    for i,mesh in enumerate(m.doc['meshes']):
        p,=mesh['primitives']
        a=p['attributes']
        j=m.get(a['JOINTS_0'])[:,0]
        assert j.min()==j.max() and np.allclose(m.get(a['WEIGHTS_0'])[:,0],1)
        xyz=m.get(a['POSITION'])*1000
        normals=m.get(a['NORMAL'])
        tri=m.get(p['indices']).astype('i4').reshape(-1,3)
        yield i,mesh['name'],int(j[0]),xyz,normals,tri,p['material']

def islands(v,tri):
    points,ix=np.unique(np.round(v,3),axis=0,return_inverse=True)
    edges=ix.reshape(-1)[tri]
    graph=coo_matrix((np.ones(edges.size), (edges.ravel(),np.roll(edges,1,axis=1).ravel())),shape=(len(points),)*2)
    count,y=connected_components(graph,directed=False)
    for i in range(count):
        t=tri[y[edges[:,0]]==i]
        vv=v[t.ravel()]
        yield t,vv.min(0),vv.max(0)
