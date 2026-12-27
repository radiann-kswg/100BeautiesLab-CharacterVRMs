import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import shutil
import common5 as c
sys.path.insert(0,str(c.OUT.parent/'Normal-Fleet27'))
from snapshot import PROJ,LAB,digest,OUT
from relative import matrices, rigid_pairs,measure
import audit
stage=LAB/'FuseResults'
target=PROJ/'Assets/FuseTrial'
ids='00 07 14 20 112 225 82 93 280'.split()
sig='d7b6adf50652 700eb4f2f536 e334ea0f22a9 eb76fae1c4e1 42280fa4dd20 90bd19bf5066 2cf80648b582 615468837fa7 07f9f941f03e'.split()
if len(sys.argv)>1:
    assert not (PROJ/'Temp/UnityLockfile').exists()
    stage.mkdir(exist_ok=True);target.mkdir(exist_ok=True)
    units=[]
    for n,sha in zip(ids,sig):
        v='Detail-6' if n in ids[:6] else 'Deploy-35'
        tag='7274IS'+n
        p=c.path(n,Path(sys.argv[1])/v/'Models')
        j=p.with_name(tag+'-motion.json')
        assert digest(p).startswith(sha) and c.read(j)['model']==tag
        for r,d in [(p,target/p.name),(j,stage/j.name)]:
            if not d.exists():shutil.copyfile(r,d)
            assert digest(r)==digest(d)
        units.append(dict(id=n,model=tag,version=v+'-733a14f',file='Assets/FuseTrial/'+p.name,sha=digest(p),motion=digest(j)))
        print(n,digest(p)[:12],flush=True)
    c.save(stage/'input.json',dict(units=units,driver=digest(PROJ/'Assets/AutomatonDeployment.cs')))
    (PROJ/'Assets/FleetPlay.cs').write_bytes((OUT/'FleetPlay.cs').read_bytes().replace(b'"FleetResults"',b'"FuseResults"'))
else:
    audit.RES=stage
    rows=[]
    for r in c.read(stage/'input.json')['units']:
        n=r['id']
        a=audit.unit(r);c.save(stage/(n+'.json'),a)
        ref=c.Rig(c.path(n))
        b=c.Rig(PROJ/r['file'])
        names=[k for k in ref.ids if k in b.ids]
        pairs=list(rigid_pairs(matrices(ref,names,False)))
        row=dict(id=n,pairs=len(pairs),before=measure(ref.src,names,pairs),trial=measure(b.src,names,pairs))
        print(n,len(pairs),row['before']['quarter']['mm'],row['trial']['quarter']['mm'],flush=True)
        rows.append(row)
    c.save(stage/'relative.json',rows)
