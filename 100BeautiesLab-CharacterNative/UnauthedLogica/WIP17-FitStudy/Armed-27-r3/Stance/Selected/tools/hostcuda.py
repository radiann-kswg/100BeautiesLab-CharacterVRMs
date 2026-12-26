"""All-vertex replay of the selected host VRMs with PyTorch CUDA."""
import json,sys
from pathlib import Path
sys.dont_write_bytecode=True
selected=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(selected.parents[2]/'Armed-27/Tools'))
from gpu import inspect,tag

if __name__=='__main__':
    for n in ('LE2','LR1'):
        path=selected/tag(n)
        model,=path.glob('*.vrm')
        out=inspect(n,model)
        assert out['sha']==json.loads((path/'assemblies.json').read_bytes())['result']
        for key,clip in out['motion'].items():
            assert clip['orthogonal']<1e-5 and max(abs(f) for f in clip['floor'])<.01
            print(n,key,clip['frames'],clip['returnMm'],clip['floor'],flush=True)
        (path/'cuda.json').write_text(json.dumps(out,indent=1)+'\n',encoding='utf8')
