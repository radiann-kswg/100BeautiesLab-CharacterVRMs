"""Stage only matched VRM and CoreDeploy files under the disposable Unity project."""
from pathlib import Path
import csv,hashlib,json,sys
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
LAB=ROOT/'.cache/pr8-core35'
PROJ=LAB/'Project'
RESULT=LAB/'FleetResults'
MODELS=PROJ/'Assets/FleetTrial'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def stage(study,claude,update):
    assert not (PROJ/'Temp/UnityLockfile').exists()
    assert digest(PROJ/'Assets/AutomatonDeployment.cs')==digest(ROOT/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/AutomatonDeployment.cs')
    MODELS.mkdir(exist_ok=True)
    (PROJ/'Assets/SurfaceTrial').mkdir(exist_ok=True)
    RESULT.mkdir(exist_ok=True)
    rows=list(csv.reader((study/'measurements.csv').read_text(encoding='utf-8-sig').splitlines()))[1:]
    assert len(rows)==len(set(r[0] for r in rows))==27
    pairs=[]
    for row in rows:
        n=row[0]
        if row[11]:
            version='Normal35-I' if n in ('89','124','189') else 'Finish-13'
            src=study/version/n
            sha=row[11]
        elif n in ('11','273','30','27','280'):
            version='Normal-Surface'
            src=OUT.parent/version/'Models'/('7274IS'+n)
            sha=json.loads(next(src.glob('*-surface.json')).read_bytes())['trial']
        else:
            version='Detail-6'
            src=claude/'Models'/('7274IS'+n)
            proof=json.loads((claude/f'check-{n}.json').read_bytes())
            sha=proof['vrm']
            assert row[1]==proof['base'],n
        model,=src.glob('*.vrm')
        motion,=src.glob('*-motion.json')
        tag=motion.name[:-12]
        data=json.loads(motion.read_bytes())
        assert tag==data['model'] and data['fps']==24 and data['frames']==205,(tag,data['model'])
        assert model.name==tag+'-WIP.vrm' and digest(model)==sha,(n,model,sha)
        srcmesh='SurfaceTrial' if version=='Normal-Surface' else 'FleetTrial'
        entry=dict(id=n,version=version,model=tag,file=f'Assets/{srcmesh}/{model.name}',
                   sha=sha,motion=digest(motion),base=row[1],baseFloor=float(row[4]))
        pairs.append(entry)
        for path,dst,ref in ((model,PROJ/entry['file'],sha),(motion,RESULT/motion.name,entry['motion'])):
            if dst.exists():
                if digest(dst)==ref:continue
                if not update or dst.parent.name=='SurfaceTrial':raise ValueError(f'Stale test file: {dst}')
            dst.write_bytes(path.read_bytes())
            assert digest(dst)==ref
        print(n,version,sha[:12],len(data['tracks']),len(data.get('supports',[]) or []))
    (RESULT/'input.json').write_text(json.dumps(dict(units=pairs,driver=digest(PROJ/'Assets/AutomatonDeployment.cs')),indent=2)+'\n')
if __name__=='__main__':stage(Path(sys.argv[1]),Path(sys.argv[2]),'--refresh' in sys.argv)
