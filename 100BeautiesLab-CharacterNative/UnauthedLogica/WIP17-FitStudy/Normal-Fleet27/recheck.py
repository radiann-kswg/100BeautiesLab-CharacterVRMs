"""Supplementary test of Claude's rebuilt Deploy-35, separate from all 27 candidates."""
import sys,json
from snapshot import OUT, LAB, PROJ, digest
import audit

stage = LAB/'RebuiltResults'
def prepare(src):
    assert not (PROJ/'Temp/UnityLockfile').exists()
    baseline = json.loads((OUT/'input.json').read_bytes())
    assert baseline['driver'] == digest(PROJ/'Assets/AutomatonDeployment.cs')
    evidence = json.loads((src/'checks.json').read_bytes())
    stage.mkdir(exist_ok=True)
    dest = PROJ/'Assets/RebuiltTrial'
    dest.mkdir(exist_ok=True)
    units = []
    for old in baseline['units']:
        n = old['id']
        if n not in ('82','93','225','280'):continue
        model = '7274IS'+n
        folder = src/'Models'/model
        vrm = folder/(model+'-WIP.vrm')
        motion = folder/(model+'-motion.json')
        assert digest(vrm)==evidence[n]['vrm']
        assert json.loads(motion.read_bytes())['model']==model
        for p,d in [(vrm,dest/vrm.name),(motion,stage/motion.name)]:
            if not d.exists():d.write_bytes(p.read_bytes())
            assert digest(d)==digest(p)
        units.append(dict(id=n,version='Deploy-35-137ece5',model=model,sha=digest(vrm),
                     motion=digest(motion),file='Assets/RebuiltTrial/'+vrm.name,trial=old['sha']))
    assert len(units)==4
    (stage/'input.json').write_text(json.dumps(dict(units=units,driver=baseline['driver']),indent=2)+'\n')
    # Only the result directory differs in the editor script.
    (PROJ/'Assets/FleetPlay.cs').write_bytes((OUT/'FleetPlay.cs').read_bytes().replace(b'"FleetResults"',b'"RebuiltResults"'))

def verify():
    audit.RES=stage
    archive=OUT/'rebuilt'
    archive.mkdir(exist_ok=True)
    for r in json.loads((stage/'input.json').read_bytes())['units']:
        a=audit.unit(r)
        (archive/(r['id']+'.json')).write_text(json.dumps(a,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')

if __name__=='__main__':
    if len(sys.argv)==2:prepare(audit.Path(sys.argv[1]))
    else:verify()
