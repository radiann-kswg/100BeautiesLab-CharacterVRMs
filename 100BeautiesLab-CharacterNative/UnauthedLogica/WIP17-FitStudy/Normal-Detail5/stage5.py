"""Stage matching copies in an existing disposable UniVRM test project."""
from common5 import *
from shutil import copyfile
lab=ROOT/'.cache/pr8-core35'
assets=lab/'Project/Assets'
results=lab/'DetailResults'
assert assets.is_dir()
lock=lab/'Project/Temp/UnityLockfile'
if lock.exists():
    # Some Windows editor runs leave a zero-byte file. Require it to be unlocked.
    import msvcrt
    with lock.open('rb') as stream:
        msvcrt.locking(stream.fileno(),msvcrt.LK_NBRLCK,1)
        msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
assert digest(assets/'AutomatonDeployment.cs')==digest(ROOT/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/AutomatonDeployment.cs')
if (assets/'DetailTrial').exists() and '--refresh' not in sys.argv:raise FileExistsError('Already staged')
(assets/'DetailTrial').mkdir(exist_ok=True)
results.mkdir(exist_ok=True)
for p in [OUT/'DetailPlay.cs',OUT/'CoreBalance.cs',OUT.parent/'Normal-Fleet27/FleetFloor.cs',OUT.parent/'Normal-Fleet27/FleetFloor.compute']:
    copyfile(p,assets/p.name)
for n in IDS:
    p=path(n,MODELS)
    assert digest(p)==read(name(n,'balance'))['trial']==read(name(n,'surface'))['trial']
    copyfile(p,assets/'DetailTrial'/p.name)
    for key in ['motion','balance']:
        j=name(n,key)
        copyfile(j,results/j.name)
print('Staged',len(IDS))
