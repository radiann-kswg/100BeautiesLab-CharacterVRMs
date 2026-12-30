"""Check proposed and original motion near the rails, plus actual normal soles."""
from floor import *

def cut(v,side,half):
    # The ball's X axis maps to -X throughout the roll. Enclose the
    # actual single-precision strip on either side of its nominal axis.
    x=-v[:,:,0]-side*126.
    a=v[(x.min(1)<=half)&(x.max(1)>=-half)]
    p=a.reshape(-1,3)
    q=np.roll(a,-1,axis=1).reshape(-1,3)
    points=[p[abs(-p[:,0]-side*126)<=half]]
    for bound in [-side*126-half,-side*126+half]:
        take=(p[:,0]-bound)*(q[:,0]-bound)<0
        m=p[take]
        d=q[take]-m
        points.append(m+d*((bound-m[:,0])/d[:,0])[:,None])
    yz=np.unique(np.vstack(points)[:,1:],axis=0)
    return yz[ConvexHull(yz).vertices]

def clear(dock):
    g,b=h.unpack(dock)
    paths=h.paths(g,b)
    t,pos,m=paths[CORE,'translation']
    t=t.astype(float)
    rot=h.mat(paths[CORE,'rotation'][1])
    assert abs(rot[:,0]-[-1,0,0]).max()<1e-10
    angle=np.unwrap(np.arctan2(rot[:,2,1],rot[:,2,2]))
    v=np.vstack([v[f] for v,f,p in h.mesh(g,b,g['nodes'][h.names(g)[CORE]])]).astype(float)*1000
    assert np.linalg.norm(v,axis=2).max()<175
    full,raw,pose=motion(dock,t[265:336])
    R,P=pose['Ramp__Leaf']
    assert np.max(abs(R-R[0]))<1e-8 and np.max(abs(P-P[0]))<1e-8
    assert abs(R[0,0]-[1,0,0]).max()<1e-8
    y=R[0,1:,1]
    pivot=P[0,1:]
    root=h.C@np.array(g['nodes'][0]['translation'])*1000
    extra=np.loadtxt(HERE/'optional-extra-keys.csv',delimiter=',',skiprows=1)
    tests={}
    for side in [-1,1]:
        name='Support__'+str(side)
        tr,slide,m=paths[name,'translation']
        assert m=='LINEAR' and abs(slide[:,[0,2]]).max()<1e-10
        rail=g['nodes'][h.names(g)[name]]
        corners=np.vstack([a[f] for a,f,p in h.mesh(g,b,rail)]).astype(float)*1000
        half=np.max(abs(corners[:,:,0]-side*126))+1e-7
        assert half<9.00001
        edge=corners[:,:,1].min()
        points=cut(v,side,half)
        for mode in ['original','proposed']:
            coords=np.c_[t,pos]
            if mode=='proposed':
                coords=np.vstack([coords,extra])
                coords=coords[coords[:,0].argsort()]
            # Resolve the first millimetres at unloading and returning.
            finer=np.r_[np.linspace(t[265],t[266],33),np.linspace(t[334],t[335],33)]
            grid=np.unique(np.r_[coords[:,0],tr,finer])
            grid=grid[(grid>=t[265])&(grid<=t[335])]
            a=np.interp(grid,t,angle)
            phi=np.stack([-y[0]*np.cos(a)+y[1]*np.sin(a),y[0]*np.sin(a)+y[1]*np.cos(a)],1)
            base=np.stack([np.interp(grid,coords[:,0],c) for c in coords[:,2:].T],1)*1000
            center=(root[1:]+base-pivot)@y
            high=(phi@points.T).max(1)
            distance=edge+1000*np.interp(grid,tr,slide[:,1])-center-high
            # Each rotated vertex deviates from its chord by <= R*da^2/8.
            sag=175*np.diff(a)**2/8
            lower=float(np.min(np.minimum(distance[:-1],distance[1:])-sag))
            print(name,mode,lower,distance.min(),distance.max(),flush=True)
            tests[name+'_'+mode]=dict(keys=len(grid),min_key_mm=float(distance.min()),
                                       min_chord_bound_mm=lower,at_departure_mm=float(distance[0]))
            assert lower>-.001
    return tests

def soles(src):
    times,b=envelopes(src)
    ids=np.searchsorted(times,[0,4.25,8.5],'right')-1
    result={}
    for tag,selector in [('landing',lambda n:n=='Landing__pad'),('arms',lambda n:n.startswith('Arm__')),
                         ('track',lambda n:n.startswith('Track')),('left',lambda n:n.startswith('Original__Shoe')),
                         ('right',lambda n:n.startswith('Original__Shoe'))]:
        parts=[]
        for n,(lo,hi,r,p,v) in b.items():
            if not selector(n):continue
            if tag in ('left','right') and (p[min(ids[1],len(p)-1),0]>0)!=(tag=='right'):continue
            z=p[:,2]+(r[:,2,:]@v.T).min(1)
            parts.append(np.broadcast_to(z,(len(times),)))
        z=np.stack(parts)
        result[tag]=dict(parts=len(z),lowest=float(z.min()),stand=float(z[:,ids[1]].min()),
                         shoe_contacts=int((abs(z[:,ids[1]])<.001).sum()))
    assert all(result[k]['shoe_contacts']>0 for k in ('left','right'))
    print(result)
    return result

if __name__=='__main__':
    src=source()
    dock=W/'72TS4060-BodyDock-Lite-r13/4060/dock.glb'
    assert h.sha(dock)==h.read(HERE/'contacts.json')['dock']
    store('release.json',dict(dock=h.sha(dock),glb=GLB,tracks=soles(src),sides=clear(dock)))
