"""Measure the assembled core from stored VRM positions against each normal F1 capture."""
from pathlib import Path
import sys,hashlib,json,struct,numpy as np
from scipy.spatial import cKDTree

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inspect(n):
    tag='7274IS'+n
    folder=Path(sys.argv[1])/tag
    proof=json.loads((folder/'check.json').read_text(encoding='utf8'))
    normal=Path(sys.argv[2])/tag/(tag+'-WIP.vrm')
    bfile=folder/(tag+'-Armored-WIP.vrm')
    for path in [normal,bfile,*folder.glob(tag+'-Armored-*.json'),*folder.glob('*-jointed.blend')]:
        assert sha(path)==proof['sha256'][path.name],path.name
    b=bfile.read_bytes()
    length=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+length])
    def position(k):
        acc=doc['accessors'][k];view=doc['bufferViews'][acc['bufferView']]
        assert acc['componentType']==5126 and acc['type']=='VEC3'
        return np.ndarray((acc['count'],3),dtype='<f4',buffer=b,offset=28+length+view.get('byteOffset',0)+acc.get('byteOffset',0),strides=(view.get('byteStride',12),4))
    cloud=[]
    for node in doc['nodes']:
        if 'mesh' not in node or not node['name'].startswith('Core '): continue
        assert not set(node)&{'matrix','rotation','translation','scale'}
        for prim in doc['meshes'][node['mesh']]['primitives']:cloud.append(position(prim['attributes']['POSITION']))
    core=np.vstack(cloud).astype(float)[:,[0,2,1]]*[1000,-1000,1000]-proof['core']['center_mm']
    d=np.load(Path(sys.argv[3])/(n+'.npz'))
    assert sha(normal)==str(d['sha'])
    x=d['T'][0,d['bind']]
    body=np.vstack([d['V'][i:j]@m[:3,:3].T+m[:3,3] for i,j,m in zip(d['start'],d['start'][1:],x)])-[0,0,174.7]
    gap=cKDTree(body).query(core)[0]
    back=cKDTree(core).query(body)[0]
    assert max(gap.max(),back.max())<.001 and np.linalg.norm(core,axis=1).max()<175
    print(n,len(cloud),len(core),len(body),np.linalg.norm(core,axis=1).max(),np.quantile(gap,[.50,.99,1]),np.quantile(back,[.50,.99,1]),flush=True)
    return dict(armed_sha256=sha(bfile),normal_sha256=sha(normal),armed_core_vertices=len(core),source_vertices=len(body),
                radius_mm=float(np.linalg.norm(core,axis=1).max()),max_to_source_mm=float(gap.max()),max_from_source_mm=float(back.max()),
                checked_inputs=True,animations=[x['name'] for x in doc['animations']],
                source_components=proof['core']['source_parts'],kept_components=proof['core']['kept_parts'],
                removed_tiny_triangles=proof['core']['removed_tiny_triangles'])
results={n:inspect(n) for n in ['182','382']}
if len(sys.argv)>4:Path(sys.argv[4]).write_text(json.dumps(results,indent=2)+'\n')
