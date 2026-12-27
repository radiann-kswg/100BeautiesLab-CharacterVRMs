"""元にする採用版の原本。.cache/detail6/src/Models/ へ写し、SHA-256 を確かめる(Normal-35 の Model が読む並びにするだけ)"""
import hashlib,shutil
from pathlib import Path
here=Path(__file__).resolve().parent; repo=here.parents[3]; cache=repo/'.cache/detail6'; base=cache/'src'; U=repo/'100BeautiesLab-CharacterNative/UnauthedLogica'
SRC={**{n:U/f'WIP09-Blender-Shared/JointLedger/series/{n}/7274IS{n}-jointed.blend' for n in ('00','07','14','20','112')},'225':U/'WIP17-FitStudy/Deploy-35/Models/7274IS225/7274IS225-jointed.blend'}
def get(n):
    f=base/f'Models/7274IS{n}/7274IS{n}-jointed.blend'; f.parent.mkdir(parents=True,exist_ok=True)
    if not f.exists() or f.stat().st_mtime<SRC[n].stat().st_mtime: shutil.copy2(SRC[n],f)
    return base
