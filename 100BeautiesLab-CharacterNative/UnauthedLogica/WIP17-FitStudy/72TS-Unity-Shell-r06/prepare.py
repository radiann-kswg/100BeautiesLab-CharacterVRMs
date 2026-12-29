"""Prepare a reference for the isolated Unity Play Mode test. No mesh or key changes."""
import json,hashlib,struct,sys
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
src=here.parent/'72TS-ShellSupport-r06'
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
reports=json.loads((src/'results.json').read_text('utf8'))
pins={r['file'][4:-10]:(r['sha256'],r['triangles']) for r in reports}
assert list(pins)==['4030','4052','4060','4060-drive']
def prep(k):
    p=src/f'72TS{k}-Shell.glb'
    b=p.read_bytes();sha=hashlib.sha256(b).hexdigest()
    assert sha==pins[k][0]
    n=struct.unpack_from('<I',b,12)[0]
    d=json.loads(b[20:20+n]);ns=d['nodes'];a,=d['animations']
    feed=k.endswith('-drive')
    assert a['name']==('Feed_29' if feed else 'CoreDeploy')
    def data(ix):
        x=d['accessors'][ix];v=d['bufferViews'][x['bufferView']]
        assert x['componentType']==5126 and 'byteStride' not in v
        return np.ndarray((x['count'],dict(SCALAR=1,VEC3=3,VEC4=4)[x['type']]),'<f',b,n+28+v.get('byteOffset',0)+x.get('byteOffset',0))
    parents=[-1]*len(ns)
    for i,nd in enumerate(ns):
        assert not {'matrix','scale'} & nd.keys()
        for child in nd.get('children',[]):parents[child]=i
    grid=np.arange(523 if feed else 243,dtype='f')/np.float32(24)
    detail=np.arange(697 if feed else 969,dtype='f')/np.float32(32 if feed else 96)
    keys=np.unique(np.concatenate([data(j['input']).ravel() for j in a['samplers']]))
    times=np.r_[grid,np.setdiff1d(np.r_[keys,detail],grid)]
    assert keys.min()>=0 and abs(float(keys.max())-float(grid[-1]))<1e-6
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
    assert np.array_equal(np.asarray(rest,'<f'),v[0])
    v[:,:,[2,3,4]]*=-1 # glTF -> Unity, UniGLTF default Z reflection
    assert np.isfinite(v).all()
    if feed:assert np.array_equal(v[0],v[len(grid)-1])
    else:assert np.array_equal(v[:len(grid)],v[len(grid)-1::-1])
    with (out/(k+'.bin')).open('wb') as f:
        f.write(struct.pack('<ii',len(ns),len(times)))
        for i,nd in enumerate(ns):
            name=nd['name'].encode(); f.write(struct.pack('<ii',parents[i],len(name)));f.write(name)
        times.astype('<f').tofile(f);v.tofile(f)
    print(k,len(ns),len(times),len(keys),flush=True)
    rots=sum(c['target']['path']=='rotation' and a['samplers'][c['sampler']]['interpolation']=='STEP' for c in a['channels'])
    return dict(id=k,sha=sha,tri=pins[k][1],file=p.name,keys=len(keys),grid=len(grid),samples=len(times),nodes=len(ns),clip=a['name'],rotations=rots)
m=dict(items=[prep(k) for k in pins])
(out/'inputs.json').write_text(json.dumps(m,indent=2)+'\n')
(out/'location.txt').write_text(str(src),encoding='utf8')
