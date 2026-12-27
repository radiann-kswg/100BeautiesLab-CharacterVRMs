"""93・280 の武装 VRM のコアを Normal-35 の F1（約35 cm）へ入れ替える。Blender 5.3.1、--factory-startup。
作り方は Codex の Armed-Followup/fit_core.py（codex-training ec77ee9）そのまま。元の置き場所だけ読み替える。
  blender -b --factory-startup -P build.py -- 93 280
"""
import subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
REV = 'ec77ee9'
s = subprocess.run(['git', 'show', REV + ':100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-Followup/fit_core.py'],
                   cwd=here, capture_output=True, check=True).stdout.decode('utf8')
SRC = {'93': ('Armed-27-r3/Axis', 'Armed-27-r3/Blender/Axis'), '280': ('Armed-27-r2', 'Armed-27-r2')}
for a, b in [
    ("folder = fit / 'Armed-27-r3/Stance/Selected' / tag", "folder = fit / SRC[n][0] / tag"),
    ("sys.path.insert(0,str(folder.parent/'tools'))", "sys.path.insert(0,str(fit/'Armed-27-r3/Stance/Selected/tools'))"),
    ("original = next(folder.glob('*-jointed.blend'))", "original = next((fit / SRC[n][1] / tag).glob('*-jointed.blend'))"),
    # 同じ3点を使う三角形が重なっていると Blender の原本へ移せないので、部品ごとに1枚だけ残す（93 で2枚、280 で3枚）。
    ("        part = v[f]\n", "        part = v[f]\n        part = part[np.sort(np.unique(np.sort(np.unique(((part+center)*.001).astype('f').reshape(-1,3),axis=0,return_inverse=True)[1].reshape(-1,3),axis=1),axis=0,return_index=True)[1])]\n"),
]:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
exec(compile(s, str(here / 'fit_core.py'), 'exec'), {'__file__': str(here / 'fit_core.py'), '__name__': '__main__', 'SRC': SRC})
