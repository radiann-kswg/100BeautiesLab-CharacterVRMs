"""Independently read both animation streams; compare in GLTF world space."""
from model import *
from functools import lru_cache

def poses(g,b):
    tracks=h.paths(dict(g,animations=g['animations'][:1]),b)
    assert g['animations'][0]['name']=='CoreDeploy'
    assert ('Transfer__Core','translation') in tracks
    assert any(p=='rotation' and m=='STEP' for (n,p),(t,v,m) in tracks.items())
    for (n,p),(t,v,m) in tracks.items():
        assert np.array_equal(t,(np.arange(601)/24).astype('f')) and np.isfinite(v).all()
        assert np.array_equal(v,v[::-1]),n
        if p=='rotation':assert np.max(abs(np.linalg.norm(v,axis=1)-1))<1e-6
    parents=h.parent_of(g)
    @lru_cache(None)
    def walk(i):
        n=g['nodes'][i]
        def get(prop,fallback):
            t=tracks.get((h.clean(n['name']),prop))
            return t[1] if t is not None else n.get(prop,fallback)
        V=np.broadcast_to(np.eye(4),(601,4,4)).copy()
        V[:,:3,:3]=Rot.from_quat(get('rotation',[0,0,0,1])).as_matrix()
        V[:,:3,3]=get('translation',[0,0,0])
        if i in parents:return walk(parents[i])@V
        return V
    return walk

def verify(k,src,dest):
    src=src/k
    info=h.read(src/'build.json')
    vg=src/f'72TS{k}-Armored-WIP.vrm'
    assert h.sha(vg)==info['vrm'] and h.sha(src/'dock.glb')==info['glb']
    g,b=h.unpack(src/'dock.glb')
    v,u=h.unpack(vg)
    assert len(v['extensions']['VRMC_vrm']['humanoid']['humanBones'])==19
    for name,sha in info['files'].items():assert h.sha(src/name)==sha
    old,raw=h.unpack(h.base(k))
    def cycle(doc,buf):
        action,=[a for a in doc['animations'] if a['name']=='cycle']
        assert action['channels']==v['animations'][1]['channels']
        return [(h.array(doc,buf,s['input']).tobytes(),h.array(doc,buf,s['output']).tobytes(),s.get('interpolation')) for s in action['samplers']]
    assert cycle(old,raw)==cycle(v,u)
    W=h.world(v)
    worst=0
    for skin in v['skins']:
        mats=h.array(v,u,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        worst=max(worst,float(np.max(abs(W[skin['joints']]@mats-np.eye(4)))))
    assert worst<1e-5
    for n in v['nodes']:
        if 'mesh' not in n:continue
        for points,faces,p in h.mesh(v,u,n):
            attrs={a:h.array(v,u,i)for a,i in p['attributes'].items()}
            assert all(np.isfinite(x).all()for x in attrs.values())
            assert (attrs['WEIGHTS_0'][:,0]==1).all()
            assert attrs['JOINTS_0'].max()<len(v['skins'][n['skin']]['joints'])
            assert not h.collapsed(points,faces).any()
    a=poses(g,b);z=poses(v,u)
    rest=h.world(g)
    ids=h.names(v)
    errors={};foot=[]
    for i,node in enumerate(g['nodes']):
        if 'mesh' not in node:continue
        name=node['name']
        j=ids[name]
        actual=z(j)@np.linalg.inv(W[j])@rest[i]
        errors[name]=float(abs(a(i)-actual).max())
        if name=='Transfer__Core' or name.startswith('XLink__') or name=='Ramp__Leaf':
            vertices=np.vstack([p for p,f,m in h.mesh(g,b,node)]).astype('d')
            idx=np.array([0,300,600])
            y=(a(i)[idx,1,:3]@vertices.T).min(axis=1)+a(i)[idx,1,3]
            if name=='Transfer__Core':ground=y*1000
            elif name=='Ramp__Leaf' or min(y)<.02:foot.append(y*1000)
    print(k,'errors',sorted(errors.items(),key=lambda x:-x[1])[:3],ground,flush=True)
    assert max(errors.values())<2e-6 and abs(ground[1])<1
    assert np.allclose(ground[0],ground[-1])
    result=dict(vrm=h.sha(vg),glb=h.sha(src/'dock.glb'),frames=601,meshNodes=len(errors),
        worldMatrixMax=max(errors.values()),bindMax=worst,groundMm=ground.tolist(),cycleSamplers=len(cycle(v,u)),
        footOrRampMm=np.min(foot,axis=0).tolist() if foot else None)
    if k=='4060':
        # Full-open door, before and throughout the entire feed. A vertex bound also
        # bounds every interior point of each feed triangle for these linear tracks.
        leaf=h.names(g)['Ramp__Leaf']
        pts=[]
        for i,n in enumerate(g['nodes']):
            if not n['name'].startswith('Feed__'):continue
            rel=np.linalg.inv(a(leaf)[83:301])@a(i)[83:301]
            assert np.max(abs(rel[:,:3,:3]-rel[:1,:3,:3]))<1.e-7
            for p,f,m in h.mesh(g,b,n):
                pts.append((p@rel[0,:3,:3].T+rel[:,None,:3,3]).reshape(-1,3)*1000)
        pts=np.vstack(pts)
        x=abs(pts[:,0]);xlo=x.min();xhi=x.max()
        # Separate in the up direction (outward Y of the leaf, local height Z).
        normal=-a(leaf)[83,1,1:3]
        high=np.max(pts[:,1:]@normal)
        low=np.inf
        for p,f,m in h.mesh(g,b,g['nodes'][leaf]):
            tri=p[f]*1000
            for s in (-1,1):
                span=s*tri[:,:,0]
                test=tri[(span.min(1)<=xhi+1)&(span.max(1)>=xlo-1)]
                if not len(test):continue
                # Clip each triangle to the cylinder corridor. Minima occur at
                # an original vertex inside it, or a new vertex on a cut edge.
                x0=s*test[:,:,0];d=test[:,:,1:]@normal
                inside=(x0>=xlo-1)&(x0<=xhi+1)
                if inside.any():low=min(low,d[inside].min())
                x1=np.roll(x0,1,axis=1);d1=np.roll(d,1,axis=1)
                for plane in (xlo-1,xhi+1):
                    crossing=(x0-plane)*(x1-plane)<0
                    if crossing.any():
                        ratio=(plane-x0[crossing])/(x1-x0)[crossing]
                        low=min(low,(d[crossing]+ratio*(d1-d)[crossing]).min())
        result['feedLeafSeparationMm']=float(low-high)
        print('4060 feed margin',low-high,flush=True)
        assert low>high
    if k=='4052' and info['stage']=='r11':
        from wheels import measure
        result['projection']=measure(v,u,z,here.parent/info['ballSource'])
    dump(dest/k/'verify.json',result)
if __name__=='__main__':
    for k in sys.argv[3:]:verify(k,Path(sys.argv[1]),Path(sys.argv[2]))
