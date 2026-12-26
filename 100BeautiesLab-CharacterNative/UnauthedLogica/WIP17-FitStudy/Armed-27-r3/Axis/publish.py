from axis import *
for n in allnum:
    p=cache/'axis'/tag(n)
    final=here/tag(n)
    if not (p/'pairs.json').exists() or final.exists():continue
    check=json.loads((p/'pairs.json').read_bytes())
    if any(q['hit_pairs'] for q in check['clips'].values()):continue
    assert {name:q['frames'] for name,q in check['clips'].items()}=={'CoreTray':205,'ArmsCycle':96}
    stats=json.loads((p/'axis.json').read_bytes())
    assert digest(p/check['file'])==stats['output']==check['sha256']
    assert digest(packet(n))==stats['source']
    for suffix in ('tray','cycle','lights'):
        sidecar=tag(n)+'-Armored-'+suffix+'.json'
        assert digest(p/sidecar)==digest(packet(n).parent/sidecar)
    shutil.copytree(p,final)
    print('Published',n)
