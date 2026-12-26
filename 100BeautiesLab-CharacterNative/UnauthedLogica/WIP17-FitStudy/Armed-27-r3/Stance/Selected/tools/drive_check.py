"""Check rigid shoe clearances at every saved key and halfway to the next."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.spatial.transform import Rotation
out=Path(__file__).resolve().parents[1]/'755IU-ID1'
sys.path.insert(0,str(out.parents[1]))
from review import File,poses
from packet import digest
src,=out.glob('*.vrm')
m=File(src)
rig=[m.nodes[j]['name'] for j in m.joints]
bind=-m.get(m.skin['inverseBindMatrices'])[:,12:15]*1000.
clip,=[x for x in m.doc['animations'] if x['name']=='TrackDrive']
pose=poses(m,clip)
report={'vrm':digest(src),'keys':len(pose),'halfSteps':len(pose)-1,'side':{}}
for side in ('Port','Starboard'):
    ids=[rig.index(side+'Shoe%02d'%k) for k in range(72)]
    corners=[[] for _ in ids]
    for mesh in m.doc['meshes']:
        if not mesh['name'].startswith((side+'Tread',side+'Pin')):continue
        p,=mesh['primitives']
        a=p['attributes']
        j=m.get(a['JOINTS_0'])[:,0]
        xyz=m.get(a['POSITION'])*1000.
        for i,k in enumerate(ids):corners[i].append(xyz[j==k]-bind[k])
    local=np.stack([np.vstack(c) for c in corners]).astype(float)
    assert np.isfinite(local).all()
    mat=pose[:,ids]
    c=mat[:,:,:3,3]*1000+np.einsum('fnij,nj->fni',mat[:,:,:3,:3],bind[ids])
    angle=np.unwrap(np.arctan2(mat[:,:,2,1],mat[:,:,1,1]),axis=0)
    rate=np.linalg.norm(np.diff(c,axis=0),axis=-1)
    delta=np.max(np.abs(c[-1]-c[0]))
    assert rate.min()>19 and rate.max()<20 and delta<.001
    lows=[];sep=[];highs=[];contacts=[]
    # A sufficient separating direction between consecutive links is the line of
    # centres. Projection includes the pin, shoe body and both raised pads.
    for step in range(2*len(mat)-1):
        lo,hi=step//2,(step+1)//2
        v=(c[lo]+c[hi])*.5
        a=(angle[lo]+angle[hi])*.5
        r=Rotation.from_euler('x',a[:,None]).as_matrix()
        p=local@r.transpose(0,2,1)+v[:,None,:]
        d=np.roll(v,-1,axis=0)-v
        d/=np.linalg.norm(d,axis=1)[:,None]
        left=np.einsum('nkx,nx->nk',p,d).max(1)
        right=np.einsum('nkx,nx->nk',np.roll(p,-1,axis=0),d).min(1)
        low=p[:,:,1].min(axis=1)
        lows.append(low.min());highs.append(p[:,:,1].max())
        contacts.append(int((np.abs(low)<.01).sum()))
        sep.append(float(np.min(right-left)))
    report['side'][side]=dict(count=len(ids),minimumShoeGapMm=min(sep),
        minStepMm=float(rate.min()),maxStepMm=float(rate.max()),groundMinMm=float(min(lows)),
        groundMaxMm=float(max(lows)),minContactShoes=min(contacts),upperHeightMm=float(max(highs)),
        lowerGuardGapMm=float(435-max(highs)),closureMm=float(delta))
    print(side,report['side'][side])
(out/'drive-proof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
assert all(i['minimumShoeGapMm']>0 and i['groundMinMm']>-.1 and i['lowerGuardGapMm']>0
           and i['minContactShoes']>0 for i in report['side'].values())
