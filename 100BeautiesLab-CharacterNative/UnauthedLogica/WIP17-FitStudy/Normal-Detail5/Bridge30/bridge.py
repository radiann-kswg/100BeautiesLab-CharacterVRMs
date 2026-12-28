"""Fit SeatStrong lids to Cradle30. All geometric edits are in closed-pose glTF millimetres."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SS=Path(os.environ.get('SEATSTRONG',ROOT.parent/'SeatStrong'))
C=ROOT.parent/'Cradle30'
sys.path.insert(0,str(ROOT.parent/'SeatBrake'))
from build30 import V,base,save,read,np

def generate(folder=ROOT,amount=.60,original=True):
    src=V.path('30',C/'Models')
    r=V.Rig(src);f=V.File(src)
    s=V.Rig(V.path('30',SS/'Models'))
    assert s.sha=='744fe74e12445a3213c4e5b4445163254cc3d3d821870eda82be48712668ac41' and r.sha.startswith('84c2c24f830b')
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    ids=[n['mesh'] for n in f.nodes if 'mesh' in n]
    for i in [49,50,51,52,175,177,214,216]+([39,40] if original else []):
        p=(s if i<100 else r).parts[i]
        assert all(p[k]==r.parts[i][k] for k in ('name','bone','mat'))
        v=p['v'].copy()
        if i>200:
            z=base(p,sk)[:,2]
            v[z>z.max()-.02]+=amount*sk[p['bone']][0,2,:3]*.001
        prim=f.doc['meshes'][ids[i]]['primitives'][0]
        prim['attributes'].update(POSITION=f.put(v,bounds=True),NORMAL=f.put(p['n']),JOINTS_0=f.put(np.tile([f.joints.index(p['bone']),0,0,0],(len(v),1)),5123),WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(v),1))))
        prim['indices']=f.put(p['f'].ravel(),5125)
    out=V.path('30',folder/'Models');out.parent.mkdir(exist_ok=True,parents=True)
    f.write(out);m=V.Rig(out)
    for old in src.parent.glob('*.json'):
        data=read(old)
        if 'trial' in data:data['trial']=m.sha
        save(out.parent/old.name,data)
    print(m.sha,flush=True)
    return m
if __name__=='__main__':generate()
