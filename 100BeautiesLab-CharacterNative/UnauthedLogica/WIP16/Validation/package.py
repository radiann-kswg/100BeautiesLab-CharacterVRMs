"""Build the local Unity playback bundle from the verified WIP16 files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib, json

W = Path(__file__).resolve().parents[1]
dest = W / '7274-WIP16.zip'
driver = W.parents[2] / 'Assets/100BeautiesLab-CharacterVRM/7274Automata/AutomatonDeployment.cs'
manifest = json.loads((W / 'Validation/manifest.json').read_text())
expected = {}
for key, row in manifest.items():
    expected[row['path']] = row['sha256']
    expected[row['path'].replace('-WIP.vrm', '-motion.json')] = row['motion_sha256']
assert len(expected) == 52 and len(manifest) == 26
files = ['README.md', *expected]
for name in ('index.html', 'play.json', 'play.csv', 'manifest.json', 'clearance.json', 'floor.json',
             'proof-181.json', '181-cycle.mp4', '181-studio.png'):
    files.append('Validation/'+name)
for key in manifest:
    for f in ('001','042','088'):
        files.append(f'Validation/shots/{key}-F{f}.png')
with ZipFile(dest, 'x', compression=ZIP_DEFLATED, compresslevel=3) as z:
    z.write(driver, 'Runtime/AutomatonDeployment.cs')
    for name in files:
        z.write(W/name, name)
with ZipFile(dest) as z:
    assert z.testzip() is None
    assert set(z.namelist()) == set(files) | {'Runtime/AutomatonDeployment.cs'}
    assert z.read('Runtime/AutomatonDeployment.cs') == driver.read_bytes()
    for name, sha in expected.items():
        assert hashlib.sha256(z.read(name)).hexdigest() == sha, name
    print(len(z.namelist()), 'files, CRC and 52 model/motion hashes OK', dest.stat().st_size, 'bytes')
