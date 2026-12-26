"""Compare F1 source geometry to assembled rigid cores, then audit the Unity input bytes."""
from pathlib import Path
from hashlib import sha256
import json, sys, struct
import numpy as np
from scipy.spatial import cKDTree

root=Path(__file__).resolve().parents[1]
units=root/'Models'
centres=dict(zip('82 89 93 124 189 225 280'.split(),(985,1000,820,720,1000,959,816)))
def digest(p):return sha256(p.read_bytes()).hexdigest()
def compare(id):
    tag='7274IS'+id
    base=units/tag
    src=root.parent/'Normal-7B/Models'/tag/(tag+'-WIP.vrm')
    vrm=base/(tag+'-Armored-WIP.vrm')
    report=json.loads((base/'check.json').read_text(encoding='utf8'))
    assert not report['exterior_defects'] and report['reimport']['version']=='1.0'
    assert report['sampled'].startswith('all integer')
    for motion in ('cycle','tray'):
        assert not report[motion]['surface_hits'] and report[motion]['clearance_175_mm']>=1
    for file in [src,*base.glob('*-Armored-*')]:
        assert digest(file)==report['sha256'][file.name]
        if file!=src and file.suffix!='.blend':
            assert digest(file)==digest(Path(sys.argv[2])/file.name)
    b=vrm.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    d=json.loads(b[20:20+n])
    cloud=[]
    for m in d['meshes']:
        if not m['name'].startswith('Core '): continue
        for p in m['primitives']:
            a=d['accessors'][p['attributes']['POSITION']]
            view=d['bufferViews'][a['bufferView']]
            assert a['componentType']==5126 and a['type']=='VEC3'
            cloud.append(np.frombuffer(b,'<f4',a['count']*3,28+n+view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3))
    core=np.vstack(cloud).astype(float)[:,[0,2,1]]*[1000,-1000,1000]-[0,0,centres[id]]
    raw=np.load(Path(sys.argv[1])/(id+'.npz'))
    assert str(raw['sha'])==digest(src)
    matrices=raw['T'][0,raw['bind']]
    ref=np.vstack([raw['V'][i:j]@m[:3,:3].T+m[:3,3] for i,j,m in zip(raw['start'],raw['start'][1:],matrices)])-[0,0,174.7]
    # The exporter omits degenerate miniature facets in the translated float32
    # mesh. Require a sub-micron match on every exported vertex, then check
    # source -> output independently, including points on discarded slivers.
    to_source=float(cKDTree(ref).query(core,workers=4)[0].max())
    gaps=cKDTree(core).query(ref,workers=4)[0]
    maxdist=max(to_source,float(gaps.max()))
    count_removed=len(raw['F'])-sum(d['accessors'][p['indices']]['count']//3 for m in d['meshes'] if m['name'].startswith('Core ') for p in m['primitives'])
    print(id,round(maxdist,7),report['triangles'],report['core_radius_mm'],report['tray']['clearance_175_mm'],flush=True)
    print('to source',to_source,'removed',count_removed,'outliers',int(sum(gaps>.001)))
    assert to_source<.001 and maxdist<.01 and abs(report['tray']['core_stroke_mm']-490)<.001
    return dict(source=digest(src),vrm=digest(vrm),source_vertices=len(ref),assembled_vertices=len(core),
                max_distance_mm=maxdist,max_to_source_mm=to_source,over_1um=int(sum(gaps>.001)),removed_triangles=count_removed,triangles=report['triangles'],core_radius_mm=report['core_radius_mm'],
                min_clearance_mm=report['tray']['clearance_175_mm'],unity_input_match=True)
records={k:compare(k) for k in centres}
(root/'receipt.json').write_text(json.dumps(records,indent=2)+'\n')
