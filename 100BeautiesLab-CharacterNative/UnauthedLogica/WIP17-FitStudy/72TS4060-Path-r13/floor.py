"""Analytic minimum against the ground for one-axis rolls between translation keys."""
from diagnose import *
from scipy.spatial import ConvexHull

def floor(path):
    g,b=h.unpack(path)
    keys=h.paths(g,b)
    core=g['nodes'][h.names(g)[CORE]]
    v=np.vstack([v[np.unique(f)] for v,f,m in h.mesh(g,b,core)]).astype(float)*1000
    yz=np.unique(v[:,1:],axis=0)
    yz=yz[ConvexHull(yz).vertices]
    t,pos,m=keys[CORE,'translation']
    rt,q,rm=keys[CORE,'rotation']
    assert np.array_equal(rt,t) and m==rm=='LINEAR'
    parents=h.parent_of(g)
    parent=parents[h.names(g)[CORE]]
    while True:
        assert not any(n==g['nodes'][parent]['name'] for n,k in keys)
        if parent not in parents:break
        parent=parents[parent]
    R=h.mat(q)
    assert np.max(abs(R[:,0]-[-1,0,0]))<1e-6
    # z = Z + y sin(theta) + z cos(theta); all local points lie in the YZ hull.
    a=np.unwrap(np.arctan2(R[:,2,1],R[:,2,2]))
    delta=np.diff(a)
    assert abs(delta).max()<np.pi/2
    Z=pos[:,2].astype(float)*1000+g['nodes'][0]['translation'][1]*1000
    z=Z[:,None]+np.stack([np.sin(a),np.cos(a)],axis=1)@yz.T
    low=z.min(1)
    assert len(t)==601 and abs(low-low[::-1]).max()<.001
    report=dict(hull=len(yz),floor_keys=[int(i) for i in np.flatnonzero(abs(low)<.001)[[0,-1]]],
                min_key=float(low.min()),max_key_ground=float(low[265:336].max()),
                return_floor_error=float(abs(low-low[::-1]).max()))
    y,z=yz.T
    r=np.hypot(y,z)
    phi=np.arctan2(y,z)
    # A minimum of Z0+dZ*t + r cos(a0+da*t-phi) occurs on the
    # negative cosine branch, at pi - asin(dZ/(r*da)).
    mins=[]
    for i,da in enumerate(delta):
        dz=Z[i+1]-Z[i]
        val=min(low[i],low[i+1])
        when=i+int(low[i+1]<low[i])
        if abs(da)>1e-12:
            x=dz/(r*da)
            angle=phi+np.pi-np.arcsin(np.clip(x,-1,1))
            frac=((angle-a[i]+np.pi)%(2*np.pi)-np.pi)/da
            use=(frac>0)&(frac<1)&(abs(x)<=1)
            if use.any():
                ht=np.where(use,Z[i]+dz*frac+r*np.cos(angle-phi),np.inf)
                j=ht.argmin()
                if ht[j]<val:val,when=ht[j],i+frac[j]
        mins.append([float(val),float(when)])
    # Maximum of the lower envelope cannot exceed the worst possible
    # distance to the support vertex at the closer endpoint.
    high=[]
    for i in range(265,335):
        # Exact switches of the support vertex occur at normals to hull edges.
        edge=np.roll(yz,-1,axis=0)-yz
        phase=np.arctan2(-edge[:,1],edge[:,0])
        da=delta[i]
        if abs(da)<1e-12:
            high.append([float(max(low[i:i+2])),float(i+np.argmax(low[i:i+2]))])
            continue
        f=((phase-a[i]+np.pi/2)%np.pi-np.pi/2)/da
        f=np.r_[0,1,f[(f>0)&(f<1)]]
        u=a[i]+f*da
        values=Z[i]+(Z[i+1]-Z[i])*f+(np.stack([np.sin(u),np.cos(u)],axis=1)@yz.T).min(1)
        j=values.argmax()
        high.append([float(values[j]),float(i+f[j])])
    report.update(min_continuous=min(mins),max_ground=max(high),start_stop_z=Z[[0,265,300,335,600]].tolist())
    return report,yz

if __name__=='__main__':
    src=source()
    dock=W/'72TS4060-BodyDock-r12/4060/dock.glb'
    ref=h.read(W/'72TS-Path-r12/FeedR12/4060-b6fb8d84.json')
    old=W/'72TS4060-Armor-r11/72TS4060-Armor-r11.glb'
    if not old.exists():old=W.parents[2]/'.cache/72TS-VRM-r11/peer-0f587fd4'/old.parent.name/old.name
    assert h.sha(old)==ref['old'] and h.sha(dock)==ref['dock']
    a,b=closed(old),closed(src)
    assert all(np.array_equal(v,b[n]) for n,v in a.items())
    extra={n:float(np.linalg.norm(b[n],axis=2).max()) for n in b.keys()-a.keys()}
    owner=max(extra,key=extra.get)
    result,yz=floor(dock)
    assert extra[owner]<min(result['start_stop_z']) and extra[owner]<174.6
    report=dict(glb=GLB,vrm=VRM,original=ref['old'],dock=ref['dock'],same=len(a),same_faces=sum(map(len,a.values())),
                added=len(extra),added_faces=sum(len(b[n]) for n in extra),max_radius=extra[owner],
                outermost=owner,base_floor=result)
    print(report)
    store('baseline.json',report)
