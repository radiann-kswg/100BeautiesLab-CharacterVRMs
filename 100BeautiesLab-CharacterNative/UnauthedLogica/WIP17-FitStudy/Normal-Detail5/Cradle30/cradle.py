"""SeatBrake window slides with relocated ServiceLite bearing pairs, mm at F1."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'SeatBrake'))
from build30 import V,base,read,save,np
ROOT=Path(__file__).resolve().parent
def build(shift=3.35,tip=-83.35):
    src=V.path('30',ROOT.parent/'SeatBrake/Models')
    r=V.Rig(src);f=V.File(src)
    lite=V.Rig(V.path('30',ROOT.parent/'ServiceLite/Models'))
    assert lite.sha.startswith('654c60a6e827') and r.sha.startswith('f076b81f8174')
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    mids=[n['mesh'] for n in f.nodes if 'mesh' in n]
    for i in (119,121,175,177,214,216):
        p=lite.parts[i]
        assert p['name']==r.parts[i]['name'] and p['bone']==r.parts[i]['bone']
        if i in (175,177):p=r.parts[i]
        K=sk[p['bone']][0,:3,:3]
        v=p['v'].copy()
        if i in (119,121):
            v=r.parts[i]['v'].copy()
            z=base(r.parts[i],sk)[:,2]; keep=z>-85
            v[keep]+=(tip-z[keep,None])*K[2,:]*.001
            p=r.parts[i]
        else:
            v-=(4.05 if i in (214,216) else shift)*K[2,:]*.001
        prim=f.doc['meshes'][mids[i]]['primitives'][0]
        prim['attributes'].update(POSITION=f.put(v,bounds=True),NORMAL=f.put(p['n']),JOINTS_0=f.put(np.tile([f.joints.index(p['bone']),0,0,0],(len(v),1)),5123),WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(v),1))))
        prim['indices']=f.put(p['f'].ravel(),5125)
    out=V.path('30',ROOT/'Models');out.parent.mkdir(exist_ok=True,parents=True)
    f.write(out);v=V.Rig(out)
    for old in src.parent.glob('*.json'):
        data=read(old)
        if 'trial' in data:data['trial']=v.sha
        save(out.parent/old.name,data)
    print(v.sha,flush=True)
if __name__=='__main__':build(*map(float,sys.argv[1:]))
