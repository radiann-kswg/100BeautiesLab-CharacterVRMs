"""Run from project root with CUDA PyTorch and the Armed-27 toolset."""
import json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'Armed-27/Tools'))
from gpu import inspect
out={}
for p in sorted(here.parent.glob('*/*/*.vrm')):
    n=p.parent.name[6:]
    g=inspect(n,p)
    assert g['triangles']<=250000
    for k,t in g['motion'].items():
        assert t['orthogonal']<1e-5
        if k in ('CoreTray','ArmsCycle'):
            assert t.get('nextSeatMm',t['returnMm'])<.05,(n,k,t)
    out[n]=g
    print(n,g['triangles'],flush=True)
assert len(out)==18
(here/'cuda.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n')
