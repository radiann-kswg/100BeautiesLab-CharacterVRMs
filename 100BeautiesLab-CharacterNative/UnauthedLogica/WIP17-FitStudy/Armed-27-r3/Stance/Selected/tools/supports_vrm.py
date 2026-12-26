"""Export the author's four reviewed support profiles. One material and joint per appended mesh."""
from pathlib import Path
import json,sys,runpy
from collections import defaultdict
import numpy as np
sys.dont_write_bytecode=True
out=Path(__file__).resolve().parents[1]
studies=out.parent/'Supports'
sys.path.insert(0,str(studies))
from studio import Study, digest, repo
from packet import File,tag

def build(n):
    choice={'07':'B','124':'B','14':'B','82':'mix'}[n]
    study=Study(n)
    design=studies/n/'design.py'
    report=json.loads((design.parent/'motion.json').read_bytes())
    assert digest(design)==report['design'] and study.info['sha256']==report['source']
    runpy.run_path(str(design))['build'](study,choice)
    assert not study.removed
    approved=report['variants'][choice]
    assert not approved['movingSurfaceHits'] and not approved['noStaticSurfacePath']
    assert len(study.extras)==approved['added']
    folder=out/tag(n)
    folder.mkdir(exist_ok=True)
    dst=folder/study.path.name
    assert dst!=study.path and not dst.exists(),dst
    m=File(study.path)
    groups=defaultdict(list)
    for bone,c,v,normal,t in study.extras:
        assert np.array_equal(t.ravel(),np.arange(len(v)))
        groups[bone,study.colors[c]].append((v,normal))
    record=dict(model=tag(n),variant=choice,source=digest(study.path),design=report['design'],
                sourceFile=study.path.relative_to(repo).as_posix(),sections=[],motion={})
    for (bone,mat),pieces in groups.items():
        v=np.vstack([x for x,_ in pieces])*.001
        normal=np.vstack([a for _,a in pieces])
        assert np.max(abs(np.linalg.norm(normal,axis=1)-1))<1e-6
        m.add(bone,mat,v,normal,np.arange(len(v)).reshape(-1,1))
        record['sections'].append(dict(name=m.nodes[-1]['name'],bone=bone,material=mat,
            triangles=[len(x)//3 for x,_ in pieces]))
    m.write(dst)
    base=study.m
    model=File(dst)
    assert model.bin[:len(base.bin)]==base.bin
    for k in ('nodes','meshes','accessors','bufferViews'):
        assert model.doc[k][:len(base.doc[k])]==base.doc[k]
    for k in ('animations','skins','extensions','materials','textures','images'):
        assert base.doc.get(k)==model.doc.get(k)
    points=[]
    count=0
    for i,node in enumerate(model.nodes):
        if 'mesh' not in node:continue
        p,=model.doc['meshes'][node['mesh']]['primitives']
        a=p['attributes']
        ix=model.get(p['indices']).ravel()
        q=model.get(a['POSITION'])[ix].astype(float)*1000
        assert len(q)%3==0 and np.isfinite(q).all()
        assert np.all(model.get(a['WEIGHTS_0'])==[1,0,0,0])
        if i>=len(base.nodes):
            row=record['sections'][i-len(base.nodes)]
            b=row['bone']
            assert np.all(model.get(a['JOINTS_0'])[:,0]==model.joints.index(model.lut[b]))
            assert model.doc['materials'][p['material']]['name']==row['material']
            expected=np.vstack([x for x,norm in groups[b,row['material']]])
            assert np.max(abs(q-expected))<.0002
        count+=len(q)//3
        points.append(q)
    added=sum(sum(x['triangles']) for x in record['sections'])
    full=np.vstack(points)
    bounds=np.array([full.min(0),full.max(0)])
    height=float(np.ptp(bounds[:,1]))
    assert abs(height-{'07':1470,'124':1460,'14':1450,'82':1540.3}[n])<.11,(height,bounds)
    assert abs(bounds[0,1])<.01
    assert count<=250000 and len(model.doc['materials'])<=40
    for kind in ('cycle','lights','tray'):
        src,=study.path.parent.glob('*-Armored-'+kind+'.json')
        path=folder/src.name
        if not path.exists():path.write_bytes(src.read_bytes())
        assert digest(path)==digest(src)
        record['motion'][kind]=digest(path)
    record.update(output=digest(dst),triangles=count,addedTriangles=added,addedParts=len(study.extras),
        boundsMm=bounds.round(4).tolist(),heightMm=round(height,4),bones=len(model.joints),materials=len(model.doc['materials']))
    (folder/'candidate.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    print(n,choice,record['output'][:12],count,added,record['materials'],record['heightMm'],flush=True)
if __name__=='__main__':
    for key in sys.argv[1:]:build(key)
