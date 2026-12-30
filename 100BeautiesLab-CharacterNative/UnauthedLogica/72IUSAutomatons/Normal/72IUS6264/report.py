"""Verify both completed deliveries after media readback. Run with Python 3 from 72IUS6264."""
import json, hashlib, re
from pathlib import Path
here=Path(__file__).resolve().parent
normal=here.parent
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def readback(rows):
    assert len(rows)==6
    err=max(row['mean_absolute_error_8bit'] for row in rows)
    assert err<5
    return err
def links(folder):
    for path in re.findall(r'\]\(([^)]+)\)',(folder/'README.md').read_text(encoding='utf8')):
        assert (folder/path).is_file(),path
links(normal.parent)
turn=load(normal/'steering.json')
assert turn['sha256']==digest(normal/'steering.mp4') and turn['frames']==97
print('Bottom readback MAE',readback(turn['readback']))
shared=None
for i,unit in enumerate(('6264','62256')):
    folder=normal/('72IUS'+unit)
    links(folder)
    check,audit,links_report,video=[load(folder/(n+'.json')) for n in ('inspection','audit','supports','media')]
    sha=digest(folder/(folder.name+'.blend'))
    assert check['blend_sha256']==audit['blend_sha256']==links_report['blend_sha256']==turn['blend_hashes'][i]==sha
    assert check['tested_frames']==len(check['source_frames'])==len(check['moving_pair_counts'])==video['frames']==271
    assert not any(check['moving_pair_counts']) and not check['possible_containment']
    assert check['steering']['frames']==turn['motion']['frames']
    assert audit['panes_per_shelf']==[i+1]*8
    common=(audit['shared_meshes_including_helmet'],audit['shared_transforms'],audit['shared_groups'])
    if shared is not None: assert common==shared
    shared=common
    assert video['sha256']==digest(folder/'transform.mp4')
    assert len(video['png'])==11
    for name,item in video['png'].items(): assert item['sha256']==digest(folder/name)
    sheet=folder/(folder.name+'-sheet.png')
    with sheet.open('rb') as data:
        data.seek(16)
        assert data.read(8)==bytes.fromhex('0000096000000daa')
    print(unit,check['triangles'],sha,'Transform readback MAE',readback(load(folder/'readback.json')))
    lines=[]
    for step in ['sweep','check','audit','render','verify']+(['bottom','encode'] if i==0 else []):
        log=folder/(step+'.log')
        if not log.is_file(): continue
        lines.append('['+step+']')
        data=log.read_bytes()
        for line in data.decode('utf16' if data.startswith(b'\xff\xfe') else 'utf-8-sig').splitlines():
            if re.search(r'^(BOUND|parts |GPU ONLY|topology|Rolling clearance|moving |STEERING|contacts |AUDIT|LINKS|VIDEO|Blender [0-9]|Blender quit)|Video append frame (1|97|271)$|(?:pose|bottom)-(?:0001|0088|0158)\.png',line):
                lines.append(line)
    (folder/'render.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')