"""Propose extra Core translation keys only. Never writes to GLB or VRM."""
from floor import *
import io,csv

def suggestion(path,yz):
    g,b=h.unpack(path)
    p=h.paths(g,b)
    t,x,m=p[CORE,'translation']
    t=t.astype(float)
    R=h.mat(p[CORE,'rotation'][1])
    a=np.unwrap(np.arctan2(R[:,2,1],R[:,2,2]))
    h0=g['nodes'][0]['translation'][1]*1000
    edge=np.roll(yz,-1,axis=0)-yz
    phase=np.arctan2(-edge[:,1],edge[:,0])
    new=[]
    cuts=[]
    for i in range(265,335):
        delta=a[i+1]-a[i]
        if abs(delta)<1e-10:continue
        f=((phase-a[i]+np.pi/2)%np.pi-np.pi/2)/delta
        event=t[i]+(t[i+1]-t[i])*f[(f>0)&(f<1)]
        grid=np.linspace(t[i],t[i+1],9)[1:-1]
        new.extend(grid)
        new.extend(event)
        cuts.extend(event)
    ts=np.unique(np.r_[t,new].astype('f')).astype(float)
    q=np.interp(ts,t,a)
    values=np.stack([np.interp(ts,t,c) for c in x.T],1)
    fixed=np.isin(ts,t)
    def support(q):
        return -(np.stack([np.sin(q),np.cos(q)],axis=1)@yz.T).min(1)
    altered=values.copy()
    altered[~fixed,2]=(support(q[~fixed])-h0)*.001
    altered=altered.astype('f').astype(float)
    assert np.array_equal(altered[fixed],x)
    # The minimum of a linear combination of endpoints cannot be lower
    # than the lower endpoint. Subtract the circular interpolation bound.
    use=(ts>=t[265])&(ts<=t[335])
    z=altered[:,2]*1000+h0
    dev=z[use]-support(q[use])
    sag=175*np.diff(q[use])**2/8
    lower=np.min(np.minimum(dev[1:],dev[:-1])-sag)
    # The active support height is a cosine arc between projected hull
    # edge changes, so positive floor error peaks on interval boundaries.
    u=np.unique(np.r_[ts[use],cuts])
    high=np.interp(u,ts,z)-support(np.interp(u,t,a))
    correction=(altered-values)*1000
    near=use&((ts<=t[266])|(ts>=t[334]))
    report=dict(original=len(t),candidate=len(ts),added=int((~fixed).sum()),
                ground_lower_mm=float(lower),ground_upper_mm=float(high.max()),
                max_delta_mm=np.max(abs(correction),axis=0).tolist(),
                rail_boundary_delta=[float(correction[near,2].min()),float(correction[near,2].max())])
    print(report)
    assert lower>-.001 and high.max()<.001
    table=io.StringIO()
    w=csv.writer(table,lineterminator='\n')
    w.writerow(['time_s','x_m','y_m','z_m'])
    w.writerows(np.c_[ts[~fixed],altered[~fixed]])
    data=table.getvalue().encode()
    file=HERE/'optional-extra-keys.csv'
    if not file.exists():
        with file.open('xb') as out:out.write(data)
    assert file.read_bytes()==data
    return report

def check():
    path=W/'72TS4060-BodyDock-Lite-r13/4060/dock.glb'
    audit=h.read(HERE/'contacts.json')
    assert h.sha(path)==audit['dock'] and h.sha(path.with_name('72TS4060-Armored-WIP.vrm'))==audit['vrm']
    lite=W/'72TS4060-ClosedLite-r13/ball.glb'
    assert h.sha(lite)=='a7866ad648951718a5b10d4eef870fc95824d1a6cf7ebb827a70a3c6269736c8'
    baseline=h.read(HERE/'baseline.json')
    actual,yz=floor(path)
    assert actual==baseline['base_floor']
    assert np.array_equal(yz,floor(W/'72TS4060-BodyDock-r12/4060/dock.glb')[1])
    print(actual)
    store('ground.json',dict(dock=audit['dock'],vrm=audit['vrm'],lite=h.sha(lite),
             same_yz_hull=True,actual=actual,proposed=suggestion(path,yz)))

if __name__=='__main__':check()
