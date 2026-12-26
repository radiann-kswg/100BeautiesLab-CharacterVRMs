"""Verify the four Outline trials. With --collect, import the isolated Play Mode results."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNITY = HERE.parents[5] / '.cache/wip17/Unity'
IDS = ('89', '189', 'LE2', 'LR1')
SHOTS = ('Group1-87.png', 'Group1-235.png')


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def check(unit, row, staged=None):
    host = unit in ('LE2', 'LR1')
    name = ('755IU-' if host else '7274IS') + unit
    folder = HERE.parent / ('Hosts' if host else 'Ports') / name
    frames = {'tray': 205, 'cycle': 96, 'lights': 96}
    if host:
        frames['dock'] = 145
    assert row['id'] == unit and row['play'] and row['humanoid'] and row['ok'], unit
    assert row['pipeline'] == 'Built-in' and 'Error' not in row['shader'], unit
    assert row['gatling'] == row['twin'] == 0 and row['dock'] == frames.get('dock', 0)
    assert row['hold'] < .02 and row['drift'] < .02 and row['travel'] > 100
    assert row['cycleMovement'] > .01 and (not host or row['extraMovement'] > 1)
    assert row['returnError'] < .05 and row['scale'] < .00003 and row['trackError'] < .05
    assert row['lampError'] < .0001 and abs(row['low']) < .05
    files = [folder / (name + '-Armored-WIP.vrm')]
    for key, count in frames.items():
        path = folder / (name + '-Armored-' + key + '.json')
        files.append(path)
        data = json.loads(path.read_bytes())
        assert data['model'] == name + '-Armored' and data['fps'] == 24 and data['frames'] == count, path
        if key == 'lights':
            assert len(data['expressions']) == row['expressions'] == row['expectedLights'] == (10 if host else 0)
            assert len(data['weights']) == count and all(len(w) == row['expressions'] for w in data['weights'])
        else:
            assert row[key] == count and data['tracks'], key
            for track in data['tracks']:
                assert len(track['data']) == count * (4 if track['rotation'] else 3), (unit, key, track['bone'])
    hashes = {p.name: sha(p) for p in files}
    if staged:
        for filename, digest in hashes.items():
            assert sha(staged / filename) == digest, filename
        row['sha256'] = hashes
    else:
        assert row['sha256'] == hashes, name
    return row['tray'] + row['cycle'] + row['dock']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collect', action='store_true')
    collect = parser.parse_args().collect
    report = HERE / 'play.json'
    results = UNITY / 'PlayOutlineResults'
    if collect:
        assets = UNITY / 'Assets'
        for code in (HERE / 'PlayOutline.cs', HERE.parents[2] / 'Armed-27/Tools/ArmedMotion.cs'):
            assert sha(code) == sha(assets / code.name), code
        rows = [json.loads((results / (unit + '.json')).read_bytes()) for unit in IDS]
        staged = assets / 'Outline4'
    else:
        rows = json.loads(report.read_bytes())
        staged = None
    total = sum(check(unit, row, staged) for unit, row in zip(IDS, rows, strict=True))
    assert total == 1494
    if collect:
        assert {f.name for f in staged.iterdir() if f.suffix in ('.vrm', '.json')} == {
            f for row in rows for f in row['sha256']}
        for shot in SHOTS:
            shutil.copyfile(results / shot, HERE / shot)
        report.write_text(json.dumps(rows, indent=2) + '\n', encoding='utf8', newline='\n')
    for shot in SHOTS:
        assert (HERE / shot).read_bytes()[:8] == b'\x89PNG\r\n\x1a\n'
    print(f'{len(rows)} VRMs, {sum(len(r["sha256"]) - 1 for r in rows)} JSON files, {total} poses')
    for row in rows:
        print(row['id'], row['tray'], row['cycle'], row['dock'], row['trackError'])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable verification.')
    main()
