"""Pass BodyDock build folder, then unit IDs after Blender --."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion,measure
from route import write_once

root,*units=sys.argv[sys.argv.index('--')+1:]
assert '5060 Ti' in measure.gpu.dev
for k in units:
    src=Path(root)/k/'dock.glb'
    report,table=measure.analyse(k,src)
    if k!='4030':
        d=motion.Dock(src)
        assert d.sha==report['sha']
        report['motion']={'4052':motion.rotor,'4060':motion.ramp}[k](d)
    name=k+'-'+report['sha'][:8]
    write_once(name+'.json',(json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
    write_once(name+'.csv',table.encode())
    if k=='4060':
        from auxiliary import validate
        aux=dict(sha=d.sha,device=measure.gpu.dev,tests=validate(d))
        write_once(name+'-aux.json',(json.dumps(aux,indent=2,allow_nan=False)+'\n').encode())
        if len(d.tri[motion.CORE])>200000:
            from closed import analyse
            closed=dict(sha=d.sha,device=measure.gpu.dev,tests=analyse(d))
            write_once(name+'-closed.json',(json.dumps(closed,indent=2,allow_nan=False)+'\n').encode())
