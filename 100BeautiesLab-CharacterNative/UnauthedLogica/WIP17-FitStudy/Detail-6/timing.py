"""py -3.12 -B timing.py <機番>...  Deploy-35 の時刻配分と体の高さの計算を、この6機にそのまま使う → timing-<機番>.json"""
import sys,json,importlib.util
from pathlib import Path
here=Path(__file__).resolve().parent; s=importlib.util.spec_from_file_location('deploy_timing',here.parent/'Deploy-35/timing.py'); t=importlib.util.module_from_spec(s); s.loader.exec_module(t); t.cache=here.parents[3]/'.cache/detail6'
for n in sys.argv[1:]:
    t.HOP={'112':6.,'00':2.}.get(n,0.)   # 4脚の2機は、底から足へ支えが移る所に時間を回す
    (here/f'timing-{n}.json').write_text(json.dumps(t.solve(n),ensure_ascii=False),encoding='utf8')
