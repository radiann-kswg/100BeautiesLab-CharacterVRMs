"""Gate R2 publication on original check.py, F1 core and CUDA replay."""
import sys, json, shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Armed-27/Tools'))
from gpu import inspect, digest, cache, tag, target

for unit in sys.argv[1:]:
    name=tag(unit)
    src=cache/'round2'/name
    out=here/name
    assert not out.exists()
    old=json.loads((target/name/'check.json').read_bytes())
    check=json.loads((src/'check.json').read_bytes())
    assert not check['armor_issues'] and check['triangles']<=250000
    assert check['core']==old['core']
    for k,gap in check['sweep']['radius_margin_lower_mm'].items():
        assert gap>=old['sweep']['radius_margin_lower_mm'][k]-.001,(k,gap)
    for motion in check['motion'].values():
        assert not motion['region_pair_hit_frames']
    files=[*src.glob(name+'-Armored-*')]
    assert len(files)==5 and all(check['sha256'][p.name]==digest(p) for p in files)
    gpu=inspect(unit,next(src.glob('*.vrm')))
    for label,clip in gpu['motion'].items():
        assert clip['orthogonal']<1e-5 and clip['returnMm']<.01
        if unit=='27':
            assert abs(clip['rest'][0][1]-60)<.01 and abs(clip['rest'][1][1]-1480)<.01
    out.mkdir()
    for p in [*files,src/'check.json']:shutil.copyfile(p,out/p.name)
    (out/'cuda.json').write_text(json.dumps(gpu,indent=2)+'\n',encoding='utf8')
    print(unit,gpu['device'],gpu['triangles'],gpu['motion']['CoreTray']['rest'])
