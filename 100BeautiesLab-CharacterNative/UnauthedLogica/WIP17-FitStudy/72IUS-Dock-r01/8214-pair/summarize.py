"""Lightweight delivery verification. Call after both runs with the two output folders."""
import hashlib,json,sys
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
here=Path(__file__).resolve().parent
def summarize(root):
    report=read(root/'check.json')
    load=read(root/'WithCore/check.json')
    images=read(root/'views.json')
    src=read(root/'sources.json')
    for f,h in report['files'].items():assert sha(root/f)==h
    assert load['sha256']==sha(root/'WithCore'/load['file'])==images['loaded']
    assert load['armed']==images['armed']==sha(next(root.glob('*.vrm')))
    assert load['coreSource']==images['normal']==next(h for f,h in src.items() if f.endswith('Normal-WIP.vrm'))
    assert not report['moving'] and not report['roundTrip']['invalidSolids']
    assert report['fit']['clearanceLowerMm']>0 and report['fit']['maxContactDistanceMm']<.001
    for group in [root,root/'WithCore']:
        check=read(group/'gltf.json')
        assert check['sha256']==sha(group/check['name'])
        assert check['issues']['numErrors']==check['issues']['numWarnings']==0
    for f,h in images['views'].items():assert sha(root/f)==h
    # GPU renders may vary by one RGB level even when the transform keys match exactly.
    from PIL import Image
    import numpy as np
    def frame(f):
        with Image.open(root/f) as img:return np.array(img,dtype=np.int16)
    initial=frame('F001.png')
    delta={name:abs(frame(name)-initial) for name in images['views']}
    assert delta['F205.png'].max()<=1
    assert all(delta[name].mean()>1 for name in ('F033.png','F063.png','F088.png'))
    visibility={k:dict(mean=float(v.mean()),max=int(v.max())) for k,v in delta.items()}
    return dict(root=str(root.relative_to(here).as_posix()),model=report['model'],socket='DockSocket',
                source=src,armed=images['armed'],loaded=images['loaded'],fixedPairs=len(report['fixed']),rgbFromF1=visibility,
                movingPairs=len(report['moving']),fit=report['fit'],triangles=[report['triangles'],load['triangles']],
                output={p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()})
if __name__=='__main__':
    models=[summarize((here/p).resolve()) for p in sys.argv[1:]]
    assert len(models)==2 and [x['model'][5:9] for x in models]==['8214','8216']
    (here/'delivery.json').write_text(json.dumps(models,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    for record in models: print(record['model'],record['triangles'],record['fixedPairs'],record['loaded'])
