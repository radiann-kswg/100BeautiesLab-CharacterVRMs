"""Check r12 feed surfaces, telescoping sections and original hand-over."""
import sys,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'72TS-Path-r11'))
from dock_read import h,W,CORE,Dock
from measure import gpu,query

def main(root,probe):
    d=Dock(root/'base/4060/dock.glb')
    dest=root/'4060'
    g,b=h.unpack(dest/'dock.glb')
    tracks=h.paths(g,b)
    base=tracks[CORE,'rotation'][0]
    rows=np.loadtxt(probe/'touch.csv',delimiter=',')
    f=rows[:,0]
    report=dict(glb=h.sha(dest/'dock.glb'),gpu=gpu.dev,division=256,arms={},groups={})
    old,body=h.unpack(W/'72TS4060-BodyDock-r11e/4060/dock.glb')
    def contact(doc,raw,n):
        parts=h.mesh(doc,raw,doc['nodes'][h.names(doc)[n]])
        return np.vstack([v[f] for v,f,p in parts if doc['materials'][p['material']]['name']=='IS TS Gold bright'])
    for j,s in enumerate((-1,1)):
        name=f'Follower__{s}';tip=f'Feed__{s}_3'
        a=contact(g,b,name)
        assert np.array_equal(a,contact(old,body,tip))
        t,p,mode=tracks[name,'translation']
        assert np.array_equal(p,p[::-1]) and abs(p[:,:2]).max()==0 and mode=='LINEAR'
        err=[];lift=[];release=[]
        for frame in (f,600-f):
            z=1000*np.interp(np.interp(frame,np.arange(601),base),t,p[:,2])
            gap=rows[:,j+1]-z
            err.extend(gap[f<=151])
            release.extend(gap[f>151])
            lift.extend(z[f<=151])
        assert abs(np.array(err)).max()<.001 and min(release)>-.001
        assert np.all(p[(t>=base[152])&(t<=base[448])]==0)
        for both in [slice(0,85),slice(516,601)]:
            assert abs(d.relative(name)[both]-d.relative(name)[0]).max()<1.e-5
        segs=[f'Cradle__{s}']+[f'Feed__{s}_{i}' for i in range(4)]
        tr=np.array([d.p[n] for n in segs])
        off=np.abs(np.diff(tr[:,:,2],axis=0)).max()
        radial=(9.65*np.cos(np.pi/32)-8.85)-off
        assert radial>.25
        overlap=[]
        for i in range(4):
            first=-28+5*i
            end=-158+5*i
            overlap.append(float(np.min(first-end+tr[i,:,1]-tr[i+1,:,1])))
        assert min(overlap)>50
        # Outside the roller tread the only allowed support is the ramp.
        margins={}
        for n in segs+[name]:
            tri=d.tri[n]
            if n==name:tri=tri[~np.all((abs(tri[:,:,0])<7.01)&(tri[:,:,2]>-182.15),axis=1)]
            q=d.relative(n)[:301]
            margin=float(query(tri,np.stack([q[:-1],q[1:]],1)).min())-d.radius
            # Envelope the full remaining .4 mm vertical motion on subkeys.
            margins[n]=margin-(.4 if n==name else 0)
        assert min(margins.values())>0,margins
        q=d.relative(name)[152:301]
        withdrawn=float(query(d.tri[name],np.stack([q[:-1],q[1:]],1)).min())-d.radius
        assert withdrawn>0,withdrawn
        report['arms'][str(s)]=dict(keys=len(t),samples=len(err)+168*256,
            activeMm=[float(min(err)),float(max(err))],strokeMm=[float(min(lift)),float(max(lift))],
            releaseMinMm=float(min(release)),withdrawnMm=withdrawn,overlapMm=overlap,
            wallClearanceMm=float(radial),otherMarginsMm=margins)
        print(s,report['arms'][str(s)],flush=True)
    prefix=('Feed__','Follower__','Cradle__')
    arm=[n for n in d.tri if n.startswith(prefix)]
    fixed=[n for n in d.tri if n not in arm and n!=CORE]
    # Remove faces wholly outside the entire moving envelope, then run
    # SAT on surviving pairs on all distinct integer configurations.
    room={}
    for n in fixed:
        if np.max(abs(d.p[n]-d.p[n][0]))>.00001 or np.max(abs(d.R[n]-d.R[n][0]))>1.e-8:continue
        tri=d.world(n,0)
        lo=tri.min(1);hi=tri.max(1)
        room[n]=tri[((lo<[76,330,d.H-158])&(hi>[-76,-189,d.H-201])).all(1)]
    def check(label,left,right):
        frames=np.unique(np.hstack([np.column_stack((d.p[n],d.R[n].reshape(601,9)))[:301]
                                for n in left+right]),axis=0,return_index=True)[1]
        hits={}
        for f in sorted(map(int,frames)):
            moving={n:d.world(n,f) for n in left}
            obstacles={n:room[n] if n in room else d.world(n,f) for n in right if n not in room or len(room[n])}
            if not obstacles:continue
            for e in gpu.crossing(moving,obstacles,np.zeros(3),np.zeros(3))['events']:
                key=e['part']+'/'+e['obstacle']
                hits.setdefault(key,dict(frame=f,triangles=e['triangles']))
        report['groups'][label]=dict(poses=len(frames),hits=hits)
        print(label,len(frames),list(hits),flush=True)
    check('feed vs H and ramp',arm,fixed)
    # All adjacent sleeves and the two moving yokes.
    for i in range(5):
        def stage(j):
            return [('Cradle__'+str(s) if j<0 else f'Feed__{s}_{j}' if j<4 else 'Follower__'+str(s)) for s in (-1,1)]
        check('stage '+str(i),stage(i),stage(i-1))
    with (dest/'audit.json').open('x') as file:json.dump(report,file,indent=2)
    assert not any(group['hits'] for group in report['groups'].values())
if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    main(*map(Path,sys.argv[sys.argv.index('--')+1:]))
