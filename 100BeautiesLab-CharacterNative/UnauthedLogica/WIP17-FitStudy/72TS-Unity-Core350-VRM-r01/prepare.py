"""Prepare a reference for the isolated Unity Play Mode test. No mesh or key changes."""
import json,hashlib,struct,sys
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
src=here.parent/'Armed37-Check-r07'/'Core350-VRM-r01'
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
pins={'4030':('e26561995bcf07ed10d7fcecb1a606b73ec7c3627d9a94f927ca8ccd19943b27',220583),
      '4052':('f791aca8220f9f7ef2958fbb1867182c1a0f06ebd6bdc9e238943015e9c9b351',203172),
      '4060':('affdc0fc7ccc08d2170da55b0baa2fe4ed20eec36f8b528ead94d4b94df19e79',204781)}
def prep(k):
    p=src/f'72TS{k}'/f'72TS{k}-Armored-WIP.vrm'
    info=json.loads((p.parent/'build.json').read_bytes())
    b=p.read_bytes();sha=hashlib.sha256(b).hexdigest()
    assert sha.startswith({'4030':'1f3d3e545e6e','4052':'b61780f3463c','4060':'749d89128978'}[k])
    assert sha==info['sha'] and info['r05c']==pins[k][0] and info['tri']==pins[k][1]
    for name,expected in info['files'].items():assert hashlib.sha256((p.parent/name).read_bytes()).hexdigest()==expected
    n=struct.unpack_from('<I',b,12)[0]
    d=json.loads(b[20:20+n]);ns=d['nodes'];a,=[an for an in d['animations'] if an['name']=='CoreDeploy']
    assert sorted(an['name'] for an in d['animations'])==['CoreDeploy','cycle']
    assert len(d['extensions']['VRMC_vrm']['humanoid']['humanBones'])==19
    assert len(ns)==info['nodes'] and len(a['channels'])==info['tracks']
    assert len({nd['name'] for nd in ns})==len(ns)
    assert sum(d['accessors'][pr['indices']]['count']//3 for m in d['meshes'] for pr in m['primitives'])==info['tri']
    assert a['name']=='CoreDeploy'
    def data(ix):
        x=d['accessors'][ix];v=d['bufferViews'][x['bufferView']]
        assert x['componentType']==5126 and 'byteStride' not in v
        return np.ndarray((x['count'],dict(SCALAR=1,VEC3=3,VEC4=4)[x['type']]),'<f',b,n+28+v.get('byteOffset',0)+x.get('byteOffset',0))
    parents=[-1]*len(ns)
    for i,nd in enumerate(ns):
        assert not {'matrix','scale'} & nd.keys()
        for child in nd.get('children',[]):parents[child]=i
    grid=np.arange(601,dtype='f')/np.float32(24)
    keys=np.unique(np.concatenate([data(j['input']).ravel() for j in a['samplers']]))
    times=np.r_[grid,np.setdiff1d(keys,grid)]
    assert keys.min()>=0 and keys.max()==25 and len(keys)==937 and len(times)==1328
    rest=[nd.get('translation',[0,0,0])+nd.get('rotation',[0,0,0,1]) for nd in ns]
    v=np.broadcast_to(np.array(rest,'<f'),(len(times),len(ns),7)).copy()
    for c in a['channels']:
        tar=c['target'];j=a['samplers'][c['sampler']]
        t=data(j['input']).ravel();y=data(j['output']);assert (np.diff(t)>0).all()
        if j['interpolation']=='STEP':z=y[np.maximum(0,np.searchsorted(t,times,side='right')-1)]
        else:
            assert j['interpolation']=='LINEAR'
            if tar['path']=='rotation':
                from scipy.spatial.transform import Rotation,Slerp
                z=Slerp(t,Rotation.from_quat(y))(times.clip(t[0],t[-1])).as_quat()
            else:z=np.stack([np.interp(times,t,col) for col in y.T],axis=-1)
        v[:,tar['node'],dict(translation=slice(3),rotation=slice(3,None))[tar['path']]]=z
    assert np.max(np.abs(np.array(rest)-v[0]))<1e-6
    v[:,:,[0,4,5]]*=-1 # VRM 1.0 importer reflects X
    assert np.isfinite(v).all()
    err=float(np.max(np.linalg.norm(v[:601,:,:3]-v[600::-1,:,:3],axis=-1))*1000)
    with (out/(k+'.bin')).open('wb') as f:
        f.write(struct.pack('<ii',len(ns),len(times)))
        for i,nd in enumerate(ns):
            name=nd['name'].encode(); f.write(struct.pack('<ii',parents[i],len(name)));f.write(name)
        times.astype('<f').tofile(f);v.tofile(f)
    print(k,len(ns),len(times),len(keys),'grid motion reversal max mm',err)
    return dict(id=k,sha=sha,tri=pins[k][1],file=p.relative_to(src).as_posix(),keys=len(keys),extra=len(times)-601,nodes=len(ns),channels=len(a['channels']),reversalMM=err,source=info['r05c'],exterior=info['base'],skins=len(d['skins']),player=hashlib.sha256((src/'TS350Player.cs.txt').read_bytes()).hexdigest(),files=info['files'])
m=dict(items=[prep(k) for k in pins])
(out/'inputs.json').write_text(json.dumps(m,indent=2)+'\n')
(out/'location.txt').write_text(str(src),encoding='utf8')
