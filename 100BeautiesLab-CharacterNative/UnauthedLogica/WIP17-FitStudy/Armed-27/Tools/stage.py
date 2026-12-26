"""Stage only the verification copy. Never touch Unity project assets in the checkout."""
from packet import *
import shutil
project=cache.parent/'Unity'
assert (project/'Packages/manifest.json').is_file() and not (project/'Temp/UnityLockfile').exists()
assets=project/'Assets'
batch=assets/'Batch27'
batch.mkdir(exist_ok=True)
for f in ('Play27.cs','ArmedMotion.cs'):shutil.copyfile(Path(__file__).with_name(f),assets/f)
rows=[]
for n in '00 07 11 82 89 189 93 124 225 05 06 14 20 27 30 112 273 280 181 381 182 382 LE2 LR1 LR3 LD1 ID1'.split():
    p=packet(n)
    assert cache not in p.parents and (p.parent.parent==target or n in '00 07 11 82 89 189'.split())
    paths=[p,*sorted(p.parent.glob('*-Armored-*.json'))]
    for src in paths:
        dst=batch/src.name
        if not dst.exists() or digest(dst)!=digest(src):shutil.copyfile(src,dst)
        assert digest(dst)==digest(src)
    rows.append(dict(id=n,source=p.parent.relative_to(root).as_posix(),files={a.name:digest(a) for a in paths}))
(cache/'input.json').write_text(json.dumps(rows,indent=2)+'\n')
print(len(rows),len(list(batch.glob('*.vrm'))))
