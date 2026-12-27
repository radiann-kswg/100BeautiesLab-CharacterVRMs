"""Compare per-mesh bounding boxes of evaluated Blender objects with the actual GLB animation keys."""
from bore import *
import hashlib
def inspect(n):
    tag='7274IS'+n
    path=V.path(n,HERE/'Models')
    m=V.Rig(path);f=V.File(path)
    root=HERE/'Blender'
    report=read(root/(tag+'.json'))
    assert report['sha']==m.sha and report['objects']==len(m.parts) and report['bones']==len(m.joints)
    assert hashlib.sha256((root/(tag+'-Service.blend')).read_bytes()).hexdigest()==report['blend']
    data=read(TMP/'edit'/(n+'.json'))
    diffs={}
    for clip in f.doc['animations']:
        keys=[k for k in data if k.startswith(clip['name']+'_')]
        ts=np.array([int(k.split('_')[1])-1 for k in keys])/24.
        tr={}
        for c in clip['channels']:
            samp=clip['samplers'][c['sampler']]
            t=f.get(samp['input']).ravel()
            ids=np.array([np.argmin(abs(t-x)) for x in ts])
            assert len(t)==1 or np.max(abs(t[ids]-ts))<.0001
            tr[c['target']['node'],c['target']['path']]=f.get(samp['output'])[ids]
        sk=m.skin(tr)
        for i,k in enumerate(keys):
            largest=0
            for p in m.parts:
                M=sk[p['bone']][i]
                a=p['v']@M[:3,:3].T*1000+M[:3,3]
                err=np.max(abs(np.r_[a.min(0),a.max(0)]-data[k][p['name']]))
                largest=max(largest,float(err))
            diffs[k]=largest
    print(n,sorted(diffs.items(),key=lambda t:-t[1])[:3],flush=True)
    save(root/(tag+'-bounds.json'),diffs)
if __name__=='__main__':
    for n in sys.argv[1:]:inspect(n)
