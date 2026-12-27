"""Audit the finished VRMs, not the source transforms. Distance units mm."""
from rigid import *
from body5 import RigidCore,ConvexHull
from importlib.util import spec_from_file_location, module_from_spec
import csv
from collections import defaultdict
from scipy.spatial import cKDTree
spec=spec_from_file_location('measured',WORK/'trace.py')
trace=module_from_spec(spec);spec.loader.exec_module(trace)
def gap(n,ctx,m):
    # The tests use the same two Mechanics hulls as the earlier result. Check them against this export.
    live=m.hull(m.skin({k:v[:1] for k,v in m.raw.items()}),0)-C
    xyz=live[ConvexHull(live).vertices]
    data={}
    for case in ['Pilot','Main','Retest','Release','Early']:
        base=scratch/case
        if not (base/'trials.csv').exists() or not 'StageDrive complete' in (base/'test.log').read_text(encoding='utf8',errors='replace'):continue
        h={x['id']:x for x in read(base/'hulls.json')['hulls'] if x['id'].split('_')[0]==n}
        rows=defaultdict(list)
        with (base/'traces.csv').open() as stream:
            for row in csv.DictReader(stream):
                if row['id'] in h and float(row['s'])>=-.0001:
                    rows[row['id'],int(row['profile']),int(row['direction'])].append([float(row[a]) for a in ('x','z','by','qx','qy','qz','qw')])
        for tag,info in h.items():
            assert info['sha']==digest(path(n,prev))
            phi=np.deg2rad(info['phi'])
            B=np.array([[np.sin(phi),0,np.cos(phi)],[0,1,0],[-np.cos(phi),0,np.sin(phi)]])
            V=xyz@B.T
            err=cKDTree(live@B.T).query(np.reshape(info['xyz'],(-1,3)))[0].max()
            entry=data.setdefault(tag,dict(vertexMissMm=float(err),phi=info['phi'],samples=[]))
            batch=[];idx=[]
            for (ident,mode,sign),values in rows.items():
                if ident!=tag:continue
                assert len(values)==121
                track=np.array(values)
                batch.append(np.c_[R.from_quat(track[:,3:]).as_matrix()[:,1,:],track[:,2]*1000])
                idx.append(dict(case=case,profile=mode,sign=sign,points=((track[:,:2]-track[:1,:2])*1000).round(2).tolist()))
            if not batch:continue
            gaps=trace.floor_gpu(ctx,V,np.vstack(batch)).reshape(-1,121)
            for row,g in zip(idx,gaps):
                row.update(floorMm=round(float(g.min()),4),highestMm=round(float(g.max()),4))
                entry['samples'].append(row)
    dump(OUT/'Physics'/'Projection'/(n+'.json'),data)
    return {k:v['vertexMissMm'] for k,v in data.items()}

def model(n,ctx):
    before=path(n,prev); p=path(n,OUT/'Models')
    orig=Rig(before);m=Rig(p)
    a=File(before);b=File(p)
    for field in ('meshes','materials','skins','extensions'):
        assert a.doc[field]==b.doc[field]
    assert b.bin[:len(a.bin)]==a.bin
    motion=read(p.with_name(f'7274IS{n}-motion.json'))
    assert len(motion['tracks'])==len(m.raw)
    err=0
    seen=set()
    for t in motion['tracks']:
        rot=t['rotation']; k=m.ids[t['bone']],'rotation' if rot else 'translation'
        assert k not in seen;seen.add(k)
        raw=m.raw[k];expect=raw*([1,-1,-1,1] if rot else [-1,1,1])
        x=np.reshape(t['data'],expect.shape)
        assert len(x)==205
        diff=np.abs(x-expect).max(axis=1)
        if rot:diff=np.minimum(diff,np.abs(x+expect).max(axis=1))
        err=max(err,float(diff.max()))
    assert err<1e-6
    def ends(m):
        t=np.array([0,87,117,204])
        sk=m.skin({k:v[t] for k,v in m.raw.items()})
        return [np.vstack([part['v']@sk[part['bone']][i,:3,:3].T*1000+sk[part['bone']][i,:3,3] for part in m.parts]) for i in range(4)]
    a=ends(orig);b=ends(m)
    delta=[float(np.linalg.norm(A-B,axis=1).max()) for A,B in zip(a,b)]
    assert max(delta)<.02
    pairs=links(orig)
    def rigid_error(rig):
        f=np.arange(1.,205.001,.125)
        sk=rig.world(rig.interpolate(f))
        result=[]
        for i,j in pairs:
            t=np.linalg.inv(sk[i])@sk[j]
            d=np.linalg.norm(t[:,:3,3]-t[0,:3,3],axis=1)
            result.append((float(max(d)),rig.nodes[i]['name'],rig.nodes[j]['name'],float(f[np.argmax(d)])))
        return max(result)
    prevMax=rigid_error(orig);now=rigid_error(m)
    assert now[0]<.02,now
    return dict(unit=n,sha=m.sha,reference=orig.sha,trackError=err,originalPairs=len(pairs),originalMax=prevMax,maxDrift=now,
                endpointMm=delta,rollHullError=gap(n,ctx,m),renderer=ctx.info['GL_RENDERER'])
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for n in sys.argv[1:] or IDS:
        r=model(n,ctx)
        print(n,r['maxDrift'],r['endpointMm'],r['rollHullError'],flush=True)
        dump(OUT/'Verified'/(n+'.json'),r)
    ctx.release()
