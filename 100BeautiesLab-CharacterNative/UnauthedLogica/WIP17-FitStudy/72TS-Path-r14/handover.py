"""Additional checks at the exact displayed transition keys. Run with Python -B."""
from dial import h,W,CROWN,DIAL,CORE,np

def check(k):
    folder=W/'72TS-Serial-r14'/k
    new,b=h.unpack(folder/'CoreDeploy.glb')
    glb=h.paths(new,b)
    old,a=h.unpack(W/'72TS-Smooth-r13'/k/'CoreDeploy.glb')
    assert b.startswith(a)
    for table in ('accessors','bufferViews','materials'):
        assert new[table][:len(old[table])]==old[table]
    assert set(h.names(new))==set(h.names(old))|{DIAL}
    # Recombine the two draws at the old crown slot. Every old primitive,
    # including the floor contacts, must reference the original binary data.
    for doc in (new,old):
        assert doc['nodes'][0]['children']==list(range(1,len(doc['nodes'])))
    def parts(doc):
        return {n['name']:doc['meshes'][n['mesh']]['primitives'] for n in doc['nodes'][1:]}
    actual=parts(new)
    actual[CROWN]=actual[CROWN]+actual.pop(DIAL)
    assert actual==parts(old)
    vrm=h.paths(*h.unpack(folder/f'72TS{k}-Normal-r14-WIP.vrm'))
    assert vrm.keys()==glb.keys()
    for key in vrm:
        assert all(np.array_equal(x,y) for x,y in zip(vrm[key],glb[key])),key
    times=np.unique(np.concatenate([t for t,x,m in vrm.values()]))
    assert len(times)==237
    for prop in ['translation','rotation']:
        t,x,m=vrm[DIAL,prop]
        assert m=='STEP'
        assert np.array_equal(x[np.searchsorted(t,times,'right')-1],x[np.ceil(times*24-1.e-6).astype(int)])
        assert np.array_equal(x[:205],x[:205][::-1])
    # H299 -> normal 0 .. 204 -> H301; H300 anchors the replacement.
    errors=[]
    for arm in ['72TS-BodyDock-r12b','72TS-BodyDock-Lite-r12']:
        for file in ('dock.glb',f'72TS{k}-Armored-WIP.vrm'):
            g,b=h.unpack(W/arm/k/file)
            assert g['animations'][0]['name']=='CoreDeploy'
            paths=h.paths(dict(g,animations=g['animations'][:1]),b)
            parents=h.parent_of(g)
            i=parents[h.names(g)[CORE]]
            root=h.C@h.world(g)[i,:3,:3]
            while True:
                assert (h.clean(g['nodes'][i]['name']),'rotation') not in paths
                if i not in parents:break
                i=parents[i]
            t,x,m=paths[CORE,'rotation']
            assert m=='LINEAR' and np.max(abs(t[299:302].astype(float)*24-[299,300,301]))<.0001
            err=float(abs(root@h.mat(x[299:302])-np.eye(3)).max())
            assert err<1e-6
            errors.append(err)
    print(k,len(vrm),'tracks identical, 237 STEP states, H299..301 rotation residual',max(errors))

if __name__=='__main__':
    for k in ['4030','4052']:check(k)
