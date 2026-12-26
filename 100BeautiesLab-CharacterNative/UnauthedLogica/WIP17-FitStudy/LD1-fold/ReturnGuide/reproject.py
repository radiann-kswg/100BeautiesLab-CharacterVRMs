"""Use the tested host poses for the one remeshed LD1 leaf only.
Blender, from the repository root. The changed candidate is NOT a Unity capture.
"""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent
sys.path[:0]=[str(home),str(home.parent/'Receiver')]
import audit
from trial import File,src,target,digest
session=Path('.cache/ld1-selected-coop')
unity=session/'.cache/wip17/Unity'
original=unity/'Assets/DockTrial'
audit.capture=unity/'DockResults'
audit.packets=original
a=File(src)
b=File(target)
assert digest(original/src.name)==digest(src)
assert a.nodes==b.nodes and a.skin==b.skin and a.doc['animations']==b.doc['animations']
assert a.bin==b.bin[:len(a.bin)]
idx=next(n['mesh'] for n in a.nodes if n['name']=='Service FoldL0_0 150')
assert [k for k,(x,y) in enumerate(zip(a.doc['meshes'],b.doc['meshes'])) if x!=y]==[idx]
assert len(a.doc['meshes'])==len(b.doc['meshes'])
units={}
for unit in ('LE2','LR1','LR3'):
    track=original/('755IU-LD1-Armored-'+('twin' if unit=='LR3' else 'gatling')+'.json')
    assert digest(track)==digest(target.parent/track.name)
    initial=json.loads((session/'Audit'/(unit+'-vs-LD1.json')).read_bytes())
    assert initial['guestSha256']==digest(src)
    assert initial['posesSha256']==digest(audit.capture/(unit+'.bin'))
    assert initial['namesSha256']==digest(audit.capture/(unit+'.txt'))
    assert initial['surfaceClear']
    keys=(audit.capture/(unit+'.txt')).read_text(encoding='utf-8-sig').splitlines()
    raw=audit.np.fromfile(audit.capture/(unit+'.bin'),dtype=[('f','<i4'),('h','<i4'),('w','<f4',(len(keys),3,4))])
    assert len(raw)==initial['samples']
    matrices=audit.np.tile(audit.np.eye(4),(len(raw),len(keys),1,1))
    matrices[:,:,:3,:]=raw['w']
    host,h,num=audit.posed(unit,'host',keys,matrices,initial['forearmVertices']>0)
    assert h==initial['hostSha256'] and num==initial['forearmVertices']
    try:
        audit.packets=target.parent
        candidate,g,_=audit.posed('LD1','LD1',keys,matrices)
        assert digest(target)==g
    finally:audit.packets=original
    parts,drift=audit.fittings(keys,matrices)
    assert len(parts)==initial['fittings']['parts']
    leaf={'FoldL0_0':candidate['FoldL0_0']}
    direct=audit.pairs(host,leaf,raw);metal=audit.pairs(leaf,parts,raw)
    units[unit]=dict(hostSha256=h,poses=initial['samples'],posesSha256=initial['posesSha256'],
                     leafVsHost=direct,leafVsFittings=metal)
    print(unit,len(raw),len(direct),len(metal))
rep=dict(method='Reproject changed rigid leaf on Swivel poses in Unity. No Unity play of candidate.',
         testedGuest=digest(src),candidate=digest(target),units=units)
(home/'reprojection.json').write_text(json.dumps(rep,indent=2)+'\n',encoding='utf8')
