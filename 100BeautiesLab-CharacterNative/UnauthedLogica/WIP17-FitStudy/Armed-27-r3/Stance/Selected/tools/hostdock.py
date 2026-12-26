"""Reproject a verified Swivel playthrough on the new rigid hosts, in Blender."""
from pathlib import Path
import json, sys
import numpy as np
sys.dont_write_bytecode=True
selected=Path(__file__).resolve().parents[1]
fit=selected.parents[2]
sys.path.insert(0,str(fit/'LD1-fold/Receiver'))
import audit
from packet import File, digest, tag

def project(unit):
    key=tag(unit)
    dest=selected/key
    ref=fit/'LD1-fold/Swivel/Unity'/(unit+'-vs-LD1.json')
    old=json.loads(ref.read_bytes())
    desc=json.loads((dest/'assemblies.json').read_bytes())
    assert old['hostSha256']==desc['base']
    assert old['motionAndDriverSha256'][key+'-Armored-dock.json']==digest(dest/(key+'-Armored-dock.json'))
    names=audit.capture/(unit+'.txt')
    poses=audit.capture/(unit+'.bin')
    assert digest(names)==old['namesSha256'] and digest(poses)==old['posesSha256']
    keys=names.read_text(encoding='utf-8-sig').splitlines()
    raw=np.fromfile(poses,dtype=[('f','<i4'),('h','<i4'),('w','<f4',(len(keys),3,4))])
    assert len(raw)==old['samples']==366
    w=np.tile(np.eye(4),(len(raw),len(keys),1,1))
    w[:,:,:3,:]=raw['w']
    guest,g,_=audit.posed('LD1','LD1',keys,w)
    assert g==old['guestSha256']
    # Arms, grip and tray have unchanged local bind frames. Project LE2's
    # new rest offsets down the chain in the captured parent coordinate frame.
    name=key+'-Armored-WIP.vrm'
    assert digest(audit.packets/name)==desc['base']
    src=File(audit.packets/name)
    out=File(dest/name)
    offsets={}
    for side in ('left','right'):
        upper=side+'UpperLeg'
        dv=(np.array(out.nodes[out.lut[upper]]['translation'])-
            np.array(src.nodes[src.lut[upper]]['translation']))*[-1,1,1]
        offsets[side]=(dv*1000).round(4).tolist()
        for part in ('UpperLeg','LowerLeg','Foot'):
            w[:,keys.index('host/'+side+part),:3,3]+=w[:,keys.index('host/hips'),:3,:3]@dv
    orig=audit.packets
    try:
        audit.packets=dest
        host,h,count=audit.posed(unit,'host',keys,w,old['forearmVertices']>0)
    finally:
        audit.packets=orig
    assert h==desc['result'] and count==old['forearmVertices']
    fittings,delta=audit.fittings(keys,w)
    assert len(fittings)==old['fittings']['parts']
    hits=audit.pairs(host,guest,raw)
    hardware=audit.pairs(host,fittings,raw)
    moving={k:host[k] for k in ['rightHand','rightLowerArm','rightUpperArm','GunSocketR'] if k in host}
    fixed={k:host[k] for k in ['head','hips','chest','leftShoulder','rightShoulder','leftFoot','rightFoot'] if k in host}
    arm=audit.pairs(fixed,moving,raw)
    selected_nodes={s['node'] for s in desc['sections']}
    changed={}
    for node in out.nodes:
        if node.get('name') not in selected_nodes: continue
        p,=out.doc['meshes'][node['mesh']]['primitives']
        a=p['attributes']
        bone=out.nodes[out.joints[out.get(a['JOINTS_0'])[0,0]]]['name']
        v=out.get(a['POSITION'])*[-1000,1000,1000]
        idx=out.get(p['indices']).reshape(-1,3)
        changed[node['name']]=audit.group(host[bone][0],v,idx)
    assert len(changed)==len(selected_nodes)
    if unit=='LE2':
        for bone in ('leftFoot','rightFoot'): changed[bone]=host[bone]
    added=audit.pairs(changed,moving,raw)
    # Separate pre-existing joint contacts from new intersections.
    refHost,_,_=audit.posed(unit,'host',keys,w,old['forearmVertices']>0)
    reference=audit.pairs({k:refHost[k] for k in fixed if 'Foot' not in k and k in refHost},moving,raw)
    report=dict(unit=key,host=h,guest=g,source=digest(ref),capturedPoses=digest(poses),samples=len(raw),
        method='Blender projection of archived Swivel Unity matrices. No new joint Unity playthrough.',
        legOffsetsUnityMm=offsets,guardRebindVertices=count,hardwareParts=len(fittings),driftMm=delta,
        hostVsLD1=hits,hostVsHardware=hardware,changedVsRightArm=added,hostVsRightArm=arm,previousBodyVsRightArm=reference)
    (dest/'pickup.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf8')
    print(unit,'LD1',list(hits),'hardware',list(hardware),'arm',list(arm),'previous',list(reference),flush=True)
    assert not hits and not hardware and not added and arm==reference

if __name__=='__main__':
    for unit in ('LE2','LR1'):project(unit)
