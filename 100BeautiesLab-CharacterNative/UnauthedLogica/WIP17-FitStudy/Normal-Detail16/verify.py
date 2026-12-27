"""Verify the compiled VRM, its two Unity clips, and optional source comparison."""
from compose import *
from scipy.spatial.transform import Slerp

def check(folder,study=None):
    n=folder.name
    r=read(folder/'model.json')
    p=next(folder.glob('*.vrm'));m=VRM(p);doc=m.doc
    mo=next(folder.glob('*-motion.json'));ro=next(folder.glob('*-roll.json'))
    assert (digest(p),digest(mo),digest(ro))==(r['sha256'],r['motion'],r['roll'])
    d=read(mo);b=read(ro)
    a,h=doc['animations']
    assert (a['name'],h['name'])==('CoreDeploy','CoreRoll')
    assert doc['extensions']['VRMC_vrm']['meta']['name']==d['model']==b['model']==r['model']
    assert len(doc['images'])==4
    for i,x in enumerate(doc['images']):
        view=doc['bufferViews'][x['bufferView']];start=view.get('byteOffset',0)
        im=Image.open(io.BytesIO(m.bin[start:start+view['byteLength']]))
        assert im.size==((2048,2048)if i<2 else (1024,1024))
        im.verify()
    edits={}
    for obj in doc['nodes']:
        if 'mesh'not in obj:continue
        pr=doc['meshes'][obj['mesh']]['primitives'][0]
        if pr['material']!=len(doc['materials'])-1:continue
        name=obj['name'];A=pr['attributes'];uv=m.get(A['TEXCOORD_0'])
        assert len(uv)==len(m.get(A['POSITION']))
        q=r['parts'][name]['tile']
        t=uv*2-[q%2,q//2]
        assert (t>.05).all() and (t<.95).all()
        edits[name]=len(uv)
    assert set(edits)==set(r['parts'])
    assert d['fps']==b['fps']==24 and d['frames']==205 and b['frames']==625
    def decode(track):
        flag=track['rotation']
        return np.asarray(track['data']).reshape(205,4 if flag else 3)*([1,-1,-1,1] if flag else [-1,1,1])
    tracks={(x['bone'],x['rotation']):decode(x) for x in d['tracks']}
    hip=doc['skins'][0]['joints'][0];err=[];rotErr=[]
    assert len(tracks)==len(a['channels'])
    for ch in a['channels']:
        j=ch['target']['node'];k=ch['target']['path'];nm=doc['nodes'][j]['name'];isq=k=='rotation'
        x=m.get(a['samplers'][ch['sampler']]['output'])
        y=tracks[nm,isq]
        assert len(x) in (1,205)
        if isq:rotErr.append(float((Rotation.from_quat(x)*Rotation.from_quat(y).inv()).magnitude().max()))
        else:err.append(float(abs(x-y).max()))
        if j!=hip:assert np.array_equal(m.get(sample(m,h,j,k)['output']),x[:1])
    q=Rotation.from_quat(np.array(b['rotation']).reshape(-1,4)*[1,-1,-1,1])
    pos=np.asarray(b['position']).reshape(-1,3)*[-1,1,1]
    assert abs(pos[0]).max()<1e-7 and abs(pos[-1,1])<1e-7
    def first(k,default):
        s=sample(m,a,hip,k)
        return m.get(s['output'])[0] if s else doc['nodes'][hip].get(k,default)
    q0=first('rotation',[0,0,0,1]);x0=first('translation',[0,0,0])
    qs=sample(m,h,hip,'rotation');ts=sample(m,h,hip,'translation')
    assert np.max(abs(m.get(qs['input']).ravel()-np.arange(625)/24))<1e-6
    assert ts['input']==qs['input']
    rotErr.append(float((Rotation.from_quat(m.get(qs['output']))*(q*Rotation.from_quat(q0)).inv()).magnitude().max()))
    err.append(float(abs(m.get(ts['output'])-q.apply(x0)-pos).max()))
    assert max(err)<1.e-6 and max(rotErr)<1.e-6
    if study:
        sr=study/r['source'];old=VRM(sr)
        assert digest(sr)==r['sourceHash']
        assert m.bin[:len(old.bin)]==old.bin
        for key in ('nodes','skins','scenes'):assert doc[key]==old.doc[key]
        for left,right in zip(doc['meshes'],old.doc['meshes'],strict=True):
            u=left['primitives'][0];v=right['primitives'][0]
            assert u['indices']==v['indices']
            for key,value in v['attributes'].items():assert u['attributes'][key]==value
        assert a==old.doc['animations'][0]
        if r['bank']:
            bank=study/r['bank']
            assert digest(bank)==r['bankSHA']
            x=read(bank)
            for key,width in [('position',3),('rotation',4)]:assert b[key][24*width:-24*width]==x[key]
    return dict(id=n,sha256=r['sha256'],plates=len(edits),uvVertices=sum(edits.values()),maxPos_mm=max(err)*1000,maxRot_deg=float(np.degrees(max(rotErr))),baseCompared=bool(study),travel_mm=float(np.linalg.norm(pos[-1])*1e3))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--study',type=Path)
    ap.add_argument('--folder',type=Path,default=Path(__file__).resolve().parent)
    ap.add_argument('--log',type=Path)
    args=ap.parse_args();rows=[]
    for n in IDS:
        row=check(args.folder/n,args.study)
        rows.append(row);print(n,row['plates'],round(row['maxPos_mm'],7),flush=True)
    if args.log:save(args.log,rows)

