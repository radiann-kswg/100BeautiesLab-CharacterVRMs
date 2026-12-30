"""Index checked files only. Run after verify_vrm.py, validate.cjs and vrm_gallery.py."""
import hashlib, json, struct
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def entry(path):
    return dict(file=path.relative_to(ROOT).as_posix(),sha256=sha(path))
stamp=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
versions={'Normal':{id:'WIP-IUS350-'+('r03' if id in ('8214','8216') else 'r02')
                    for id in ('8214','8216','6264','62256')},'Armed':'WIP-IUS350-r02'}
index=dict(version='WIP-IUS350-r03',versions=versions,vrmSpecVersion='1.0',createdJST=stamp,branch='codex-training',models=[],media=[])
validation=read(ROOT/'gltf-check.json')
for id in ('8214','8216','6264','62256'):
    for form in ('Normal','Armed'):
        unit='72IUS'+id
        folder=ROOT/('Armed/r02' if form=='Armed' else form)/unit
        check=folder/'vrm-check.json'
        r=read(check)
        expected=versions[form] if form=='Armed' else versions[form][id]
        assert r['version']==expected and r['movingPairs']==0
        source=(folder if form=='Armed' else ROOT/'Normal'/expected[-3:]/unit)/(unit+'.blend')
        assert r['source']==sha(source)
        model=r['model']
        p=folder/(model+'-WIP.vrm')
        val=validation[p.name]
        assert val['sha256']==sha(p) and val['errors']==val['warnings']==0
        b=p.read_bytes();g=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
        ext=g['extensions']['VRMC_vrm']
        assert ext['specVersion']=='1.0' and ext['meta']['version']==r['version'] and ext['meta']['name']==model
        doc=dict(unit=unit,form=form,model=model,version=r['version'],vrm=entry(p),motions=[],source=entry(source),inspection=entry(check))
        for name,h in r['files'].items():
            f=folder/name
            assert sha(f)==h
            if f.suffix=='.json':
                clip=read(f)
                doc['motions'].append(dict(**entry(f),version=r['version'],role=f.stem[len(model)+1:],frames=clip['frames'],fps=clip['fps'],model=clip['model']))
        assert len(doc['motions'])==(3 if form=='Armed' else 2 if id.startswith('6') else 1)
        doc['measurements']={k:r[k] for k in ('triangles','bones','weightedBones','heightMm','bodyMm','diameterMm','frames','movingPairs','fixedPairs','maxVertexErrorMm','fit')}
        if form=='Normal':
            assert r['materials']==len(g['materials'])
            doc['measurements']['materials']=r['materials']
            doc['stamp']=entry(source.parent/'stamp.json')
            if expected.endswith('r03'):
                dock=source.parent/'dock.json'
                assert read(dock)['normalSHA256']==doc['vrm']['sha256']
                doc['dock']=entry(dock)
                doc['delta']=entry(source.parent/'delta.json')
        index['models'].append(doc)
        print(model,doc['measurements'])
index['media'].append(entry(ROOT/'compat-number.png'))
index['previousMediaR02']=[entry(ROOT/name) for name in ['vrm-top.png','vrm-normal.png','vrm-core.png','vrm-open.png','vrm-guard.png','vrm-rear.png','vrm-dock.png','vrm-sheet.png','vrm-cycle.mp4']]
index['gltfValidation']=entry(ROOT/'gltf-check.json')
index['fixedContacts']=entry(ROOT/'fixed-contacts.json')
(ROOT/'models.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(stamp,len(index['models']),sum(len(x['motions']) for x in index['models']))

