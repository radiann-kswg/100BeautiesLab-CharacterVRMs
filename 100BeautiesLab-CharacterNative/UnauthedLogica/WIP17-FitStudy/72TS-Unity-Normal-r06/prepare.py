"""Prepare a reference for the isolated Unity Play Mode test. No mesh or key changes."""
import json,hashlib,struct,sys
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
mode=sys.argv[2] if len(sys.argv)>2 else 'r06'
rev='r07' if mode=='detail' else mode
src=here.parent/{'r06':'72TS-NormalVRM-r06','r07':'72TS4060-Pivot-r07','detail':'.'}[mode]
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
if mode=='detail':
    pins={}
    for k in ('4030','4052'):
        detail=json.loads((src/f'72TS{k}-Detail-r07'/'checks.json').read_bytes())
        pins[k]=detail.get('readback',detail)
else:
    pins=json.loads((src/'readback.json').read_bytes())
def prep(k):
    folder=src/f'72TS{k}-Detail-r07' if mode=='detail' else src
    p=folder/f'72TS{k}-Normal-{rev}-WIP.vrm'
    info=pins[k]
    b=p.read_bytes();sha=hashlib.sha256(b).hexdigest()
    assert sha==info['vrm']
    n=struct.unpack_from('<I',b,12)[0]
    d=json.loads(b[20:20+n]);ns=d['nodes'];a,=[an for an in d['animations'] if an['name']=='CoreDeploy']
    assert sorted(an['name'] for an in d['animations'])==['CoreDeploy']
    assert len(d['extensions']['VRMC_vrm']['humanoid']['humanBones'])==19
    assert len(ns)==20+info['parts']+info['skins'] and len(a['channels'])==info['tracks']
    assert len({nd['name'] for nd in ns})==len(ns)
    assert sum(d['accessors'][pr['indices']]['count']//3 for m in d['meshes'] for pr in m['primitives'])==info['triangles']
    assert a['name']=='CoreDeploy'
    def data(ix):
        x=d['accessors'][ix];v=d['bufferViews'][x['bufferView']]
        assert x['componentType']==5126 and 'byteStride' not in v
        return np.ndarray((x['count'],dict(SCALAR=1,VEC3=3,VEC4=4)[x['type']]),'<f',b,n+28+v.get('byteOffset',0)+x.get('byteOffset',0))
    parents=[-1]*len(ns)
    for i,nd in enumerate(ns):
        assert not {'matrix','scale'} & nd.keys()
        for child in nd.get('children',[]):parents[child]=i
    grid=np.arange(205,dtype='f')/np.float32(24)
    keys=np.unique(np.concatenate([data(j['input']).ravel() for j in a['samplers']]))
    # Test the representable float immediately before and after each STEP too.
    edges=np.r_[np.nextafter(keys[1:], np.float32(0)), keys, np.nextafter(keys[:-1], np.float32(9))]
    times=np.r_[grid,np.setdiff1d(edges,grid)]
    assert keys.min()==0 and keys.max()==8.5 and len(keys)>325
    assert np.array_equal(times[:205],grid) and np.isin(edges,times).all()
    rest=[nd.get('translation',[0,0,0])+nd.get('rotation',[0,0,0,1]) for nd in ns]
    v=np.broadcast_to(np.array(rest,'<f'),(len(times),len(ns),7)).copy()
    for c in a['channels']:
        tar=c['target'];j=a['samplers'][c['sampler']]
        t=data(j['input']).ravel();y=data(j['output']);assert (np.diff(t)>0).all()
        assert j['interpolation']=='STEP'
        z=y[np.maximum(0,np.searchsorted(t,times,side='right')-1)]
        v[:,tar['node'],dict(translation=slice(3),rotation=slice(3,None))[tar['path']]]=z
    assert np.max(np.abs(np.array(rest)-v[102]))<1e-6
    v[:,:,[0,4,5]]*=-1 # VRM 1.0 importer reflects X
    assert np.isfinite(v).all()
    err=float(np.max(np.linalg.norm(v[:205,:,:3]-v[204::-1,:,:3],axis=-1))*1000)
    with (out/(k+'.bin')).open('wb') as f:
        f.write(struct.pack('<ii',len(ns),len(times)))
        for i,nd in enumerate(ns):
            name=nd['name'].encode(); f.write(struct.pack('<ii',parents[i],len(name)));f.write(name)
        times.astype('<f').tofile(f);v.tofile(f)
    print(k,len(ns),len(times),len(keys),'grid motion reversal max mm',err)
    assert err==0 and np.array_equal(v[:205],v[204::-1])
    return dict(id=k,sha=sha,tri=info['triangles'],file=p.relative_to(src).as_posix(),keys=len(keys),
                extra=len(times)-205,nodes=len(ns),channels=len(a['channels']),reversalMM=err,
                skins=len(d['skins']),player=hashlib.sha256((here/'TSNormalPlayer.cs.txt').read_bytes()).hexdigest())
m=dict(items=[prep(k) for k in pins])
(out/'inputs.json').write_text(json.dumps(m,indent=2)+'\n')
(out/'location.txt').write_text(str(src),encoding='utf8')
