"""Compare bones that move as a group in Normal-35 against both resampled builds."""
from snapshot import OUT, PROJ, LAB, digest
from audit import Rig, np, json, sys
from pathlib import Path

def matrices(rig, names, subframes):
    track = rig.interpolate(1+np.arange(349)/4) if subframes else {k:v[:88] for k,v in rig.raw.items()}
    world = rig.world(track)
    return np.stack([world[rig.ids[n]] for n in names], axis=1)

def rigid_pairs(m):
    # Relative matrix invariant in the authored integer frames, same tolerance as timing.py.
    for i in range(m.shape[1]-1):
        rel = np.linalg.inv(m[:,i])[:,None] @ m[:,i+1:]
        d = np.abs(rel-rel[:1])
        for j in np.flatnonzero((d[:,:,:3,:3].max((0,2,3))<1e-5) & (d[:,:,:3,3].max((0,2))<.02)):
            yield i,i+1+int(j)

def measure(path, names, pairs):
    rig = Rig(path)
    m = matrices(rig, names, True)
    inv = np.linalg.inv(m)
    by_time = np.empty((349,len(pairs)))
    for k,(i,j) in enumerate(pairs):
        rel = inv[:,i] @ m[:,j]
        by_time[:,k] = np.linalg.norm(rel[:,:3,3]-rel[:1,:3,3],axis=1)
    result = dict(sha=rig.sha)
    for step in (4,1):
        v = by_time[::step]
        t,k = np.unravel_index(v.argmax(),v.shape)
        result['key' if step==4 else 'quarter'] = dict(mm=float(v[t,k]),frame=1+float(t)*step/4,
            pair=[names[j] for j in pairs[k]],over02=int((v.max(0)>.02).sum()))
    return result

if __name__=='__main__':
    summary = {}
    units = json.loads((OUT/'input.json').read_bytes())['units']
    for r in json.loads((LAB/'RebuiltResults/input.json').read_bytes())['units']:
        n=r['id']
        vrm='7274IS'+n
        original=Rig(Path(sys.argv[1])/vrm/(vrm+'-WIP.vrm'))
        chosen = next(x for x in units if x['id']==n)
        test=Rig(PROJ/chosen['file'])
        names = [k for k in original.ids if k in test.ids]
        pairs = list(rigid_pairs(matrices(original,names,False)))
        data=dict(reference=original.sha, joints=len(names), referenceJoints=len(original.ids),pairs=len(pairs),
                  fleet=measure(PROJ/chosen['file'],names,pairs), rebuilt=measure(PROJ/r['file'],names,pairs))
        assert data['fleet']['sha']==chosen['sha'] and data['rebuilt']['sha']==r['sha']
        print(n,len(names),len(pairs),*[round(data[x][k]['mm'],6) for x in ('fleet','rebuilt') for k in ('key','quarter')],flush=True)
        summary[n]=data
    (OUT/'rebuilt/relative.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
