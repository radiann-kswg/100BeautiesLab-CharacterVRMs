"""Cross-check candidate surfaces against the recorded LE2 and LR1 poses.

The captures belong to Paired VRMs. Verify their hashes, then reuse the
unchanged skeletons and trajectories for a geometric check of the new parts.
"""
import json, shutil, sys
from pathlib import Path

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outline import dest, digest, here, packet, r3, tag
receiver=r3.parent/'LD1-fold/Receiver'
sys.path.insert(0,str(receiver))
import audit


def inspect(n):
    folder=dest/tag(n)
    path=folder/packet(n).name
    details=json.loads((folder/'details.json').read_bytes())
    seats=json.loads((folder/'mounts.json').read_bytes())
    checks=json.loads((folder/'pairs.json').read_bytes())
    assert digest(packet(n))==details['source']
    assert details['result']==digest(path)==seats['sha256']==checks['sha256']
    assert not seats['loose']
    assert sum(d['frames'] for d in checks['clips'].values())==446
    assert not any(d['hit_pairs'] for d in checks['clips'].values())
    for name,value in details['motions'].items():
        assert digest(folder/name)==value==digest(packet(n).parent/name)
    assert details['blender']['result']==digest(next(folder.glob('*.blend')))
    ref=json.loads((receiver/'Verification'/(n+'-vs-LD1.json')).read_bytes())
    assert ref['hostSha256']==details['source']
    assert ref['posesSha256']==digest(audit.capture/(n+'.bin'))
    assert ref['namesSha256']==digest(audit.capture/(n+'.txt'))
    for name,value in ref['motionAndDriverSha256'].items():
        assert digest(rig/name)==value,name
    assert digest(rig/'755IU-LD1-Armored-WIP.vrm')==ref['guestSha256']
    assert digest(rig/path.name)==details['source']
    # No writes to Unity, the capture, the Paired model or the earlier report.
    audit.packets=dest/'replay'
    audit.packets.mkdir(exist_ok=True)
    for name in ref['motionAndDriverSha256']:
        shutil.copyfile(rig/name,audit.packets/name)
    for file in (rig/'755IU-LD1-Armored-WIP.vrm',path):
        shutil.copyfile(file,audit.packets/file.name)
    result=audit.compare(n)
    assert result['playMode']==ref['playMode']
    assert result['hostSha256']==details['result']
    assert result['guestSha256']==ref['guestSha256']
    del result['playMode']
    result['captureHostSha256']=ref['hostSha256']
    result['method']='Geometry replay from existing Paired bone records only. No Unity run on the candidate.'
    (folder/'replay.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(n,'VRM',list(result['hits']),'fittings',list(result['fittings']['host']),
          'LD1',list(result['fittings']['guest']),flush=True)
    assert result['surfaceClear'] and result['fittings']['maxSizeDriftMm'] < .001
    return folder


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if args and args[0]!='publish':
        audit.capture=rig=Path(args[0]).resolve()
    else:
        rig=audit.packets
    folders=[inspect(n) for n in ('LE2','LR1')]
    if 'publish' in args:
        if any((here/f.name).exists() for f in folders):
            raise FileExistsError('Candidate folder already exists')
        for folder in folders:
            shutil.copytree(folder,here/folder.name)
