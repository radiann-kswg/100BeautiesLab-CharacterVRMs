"""Reconstruct the actual armored VRM support vertices at all STEP times in double precision."""

import numpy as np
from scipy.spatial.transform import Rotation
from integrate import select,ref
from h_rig import unpack, paths, mesh, array, parent_of, sha

def measure(version):
    file=select(version)
    g,raw=unpack(file)
    tracks=paths(dict(g,animations=g['animations'][:1]),raw)
    t=np.unique(np.concatenate([v[0] for v in tracks.values() if v[2]=='STEP']))
    assert len(t)==359

    parents=parent_of(g)
    cache={}
    def world(i):
        if i in cache:return cache[i]
        node=g['nodes'][i]
        def sample(prop,default):
            key=node['name'],prop
            if key in tracks:return ref.sample(tracks[key],t).astype(float)
            return np.tile(node.get(prop,default),(len(t),1))
        m=np.broadcast_to(np.eye(4),(len(t),4,4)).copy()
        m[:,:3,3]=sample('translation',[0,0,0])
        m[:,:3,:3]=Rotation.from_quat(sample('rotation',[0,0,0,1])).as_matrix()
        if i in parents:m=world(parents[i])@m
        cache[i]=m
        return m
    groups=[f'Wheel{i}__' for i in range(4)]+[f'Landing__{i}__foot' for i in range(4)]+['Landing__pad','Study__Lift']
    heights=np.full((len(t),10),np.inf)
    for node in g['nodes']:
        if 'skin' not in node:continue
        skin=g['skins'][node['skin']]
        bind=array(g,raw,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        for pos,tri,prim in mesh(g,raw,node):
            attrs=prim['attributes']
            assert np.all(array(g,raw,attrs['WEIGHTS_0'])[:,0]==1)
            joints=array(g,raw,attrs['JOINTS_0'])[:,0]
            used=np.unique(tri)
            ids=joints[used]
            for j in np.unique(ids):
                i=skin['joints'][j]
                name=g['nodes'][i]['name']
                group=next((k for k,prefix in enumerate(groups) if name.startswith(prefix)),None)
                if group is None:continue
                row=world(i)[:,1,:]@bind[j].astype(float)
                assert np.max(abs(row[:,:3]-row[0,:3]))<1e-7
                y=pos[used[ids==j]].astype(float)@row[0,:3]
                values=y.min()+row[:,3] if group!=9 else -y.max()-row[:,3]
                heights[:,group]=np.minimum(heights[:,group],values)
    assert np.isfinite(heights).all()
    gaps=(heights[:,:9]+heights[:,9,None])*1000
    assert gaps.min()>-.0001 and abs(gaps[:,8]).max()<.0001
    mid=np.searchsorted(t,12.5,side='right')-1
    expected=.03 if version=='r07' else 0.
    assert max(abs(gaps[mid,:4]-expected))<.0001
    print(version,sha(file),gaps[mid],flush=True)
    return t,gaps

if __name__=='__main__':
    for version in ['r07','r08']:measure(version)
