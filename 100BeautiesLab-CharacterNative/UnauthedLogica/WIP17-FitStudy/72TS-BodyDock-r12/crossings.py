"""Inspect hardware on the retained integer frames of the exported trajectory."""
from pathlib import Path
import sys,json
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'72TS-Path-r11'))
from dock_read import Dock,h,CORE,W
from measure import gpu

def joints4052(d,joints):
    # Certify the intended planar interface at the end of each push rod.
    # The shoulder below the rod never reaches the height of this plane.
    result={}
    for s in (-1,1):
        sends=[f'Send__{s}_{j}' for j in range(5)]
        hangs=[f'Hang__{s}_{j}' for j in range(5)]
        top,end=hangs[0],sends[4]
        chain=[f'FeedSocket__{s}']+sends+hangs
        for n in chain:
            assert np.max(abs(d.R[n]-np.eye(3)))<1.e-7
        assert np.ptp(d.p[top]-d.p[end],axis=0).max()<.0001
        head=d.world(top,0);rod=d.world(end,0)
        eligible=head[head[:,:,2].max(1)>=rod[:,:,2].min()-.0001]
        plane=rod[:,:,1].max()
        gap=eligible[:,:,1].min()-plane
        assert abs(gap)<.0001
        face=eligible[(abs(eligible[:,:,1]-plane)<.0001).all(1)]
        assert len(face)==2
        corners=np.unique(face.reshape(-1,3)[:,[0,2]],axis=0)
        assert len(corners)==4 and all(len(np.unique(x))==2 for x in corners.T)
        tip=rod[abs(rod[:,:,1]-plane)<.0001][:,[0,2]]
        assert np.all(tip.min(0)>corners.min(0)) and np.all(tip.max(0)<corners.max(0))
        joints.add((top,end))
        # All centre lines and axial overlaps are measured on 601 read-back
        # keys, and linear between them. Clamp length to the actual tube.
        def overlap(axis,parts):
            bounds=[]
            for n in parts:
                v=d.tri[n][:,:,axis]
                l,r=v.min(),v.max()
                if n==top:r=138.
                bounds.append((d.p[n][:,axis]+l,d.p[n][:,axis]+r))
            return [float((np.minimum(b,d1)-np.maximum(a,c)).min()) for (a,b),(c,d1) in zip(bounds,bounds[1:])]
        send=overlap(1,chain[:6]);hang=overlap(2,hangs)
        assert min(send+hang)>20
        axes=[d.p[n][:,[0,2]] for n in chain[:6]]
        assert np.ptp(np.array(axes),axis=0).max()<.0001
        axes=[d.p[n][:,[0,1]] for n in hangs]
        assert np.ptp(np.array(axes),axis=0).max()<.0001
        assert np.max(abs(d.p[hangs[-1]][:,1:]-d.p['Ring'][:,1:]))<.0001
        result[str(s)]=dict(topJointGapMm=float(gap),sendOverlapMm=send,hangOverlapMm=hang)
    return result

def check(k,trial):
    d=Dock(trial/'base'/k/'dock.glb')
    dest=trial/k
    info=h.read(dest/'build.json')
    report=dict(device=gpu.dev,glb=info['glb'],base=d.sha,groups={})
    groups=report['groups']
    names=lambda *a:[n for n in d.tri if n.startswith(a)]
    # Rigid bounds reject distant parts before GPU face comparison. For
    # static obstacles cache face bounds in local coordinates, keeping
    # the entire moving range of each pair.
    bounds={}
    for n,arr in d.tri.items():
        if n==CORE:continue
        pts=arr.reshape(-1,3)
        lo=pts.min(0);hi=pts.max(0)
        centre=d.R[n]@((lo+hi)*.5)+d.p[n]-d.p['Dock__Body']
        size=abs(d.R[n])@((hi-lo)*.5)+.003
        bounds[n]=centre-size,centre+size
    def near(a,b):
        x,y=bounds[a];u,v=bounds[b]
        return ((y>=u)&(v>=x)).all(1)
    def compare(title,left,right):
        right=[r for r in right if any(near(l,r).any() for l in left)]
        left=[l for l in left if any(near(l,r).any() for r in right)]
        if not left or not right:
            groups[title]=dict(poses=0,disjointBounds=True,pairs={})
            return
        assert set(left).isdisjoint(right)
        frames=np.unique(np.hstack([np.column_stack((d.p[n]-d.p['Dock__Body'],d.R[n].reshape(601,9)))[:301]
                                 for n in left+right]).round(6),axis=0,return_index=True)[1]
        hits={};examples={}
        # Precompute face subsets only for fixed H and frame geometry.
        candidates={}
        for n in right:
            rl,rh=bounds[n]
            if len(d.tri[n])<600 or np.ptp(rl,0).max()>.00001 or np.ptp(rh,0).max()>.00001 or np.ptp(d.R[n],0).max()>1.e-8:continue
            anchor=d.p[n][0]-d.p['Dock__Body'][0]
            pts=d.tri[n]@d.R[n][0].T+anchor
            bot=pts.min(1);top=pts.max(1)
            keep=np.zeros(len(bot),bool)
            for m in left:
                if not near(n,m).any():continue
                l,r=bounds[m]
                keep|=((top>=l.min(0))&(bot<=r.max(0))).all(1)
            candidates[n]=pts[keep]
        touched={}
        for f in sorted(map(int,frames)):
            a={n:d.world(n,f) for n in left}
            b={}
            for n in right:
                if n in candidates:
                    if len(candidates[n]):b[n]=candidates[n]+d.p['Dock__Body'][f]
                else:b[n]=d.world(n,f)
            if not a or not b:continue
            pair=gpu.crossing(a,b,np.zeros(3),np.zeros(3))
            for event in pair['events']:
                name=event['part']+'/'+event['obstacle']
                if title=='vertical vs feed' and (event['part'],event['obstacle']) in joints:
                    touched.setdefault(name,[]).append(f)
                    continue
                hits.setdefault(name,[]).append(f)
                examples.setdefault(name,dict(frame=f,triangles=event['triangles']))
        groups[title]=dict(poses=len(frames),matingPlane=touched,left=left,right=right,pairs=hits,first=examples)
        print(k,title,len(frames),[(n,len(fs),fs[0]) for n,fs in hits.items()][:15],flush=True)
    exterior=names(k+'_','Dock__Frame','Index__','Hatch__','Rotor__','Witness__','XLink__')
    cage=names('Ring','Shoe','Belly__','Toe','Pad','Yoke')
    upper=names('UpperKeeper','Ceiling')
    lower=names('LowerKeeper','Trunnion','Rock__')
    lift=names('Hang__','Send__','FeedSocket')
    print('additional',set(d.tri)-set(exterior+cage+upper+lower+lift+[CORE])-set(names('XLink')),flush=True)
    from measure import query
    # For every interval with fixed mechanism orientation, a swept
    # segment-to-face query also tests the interpolated relative positions.
    # Include the inserted keys on the rolling path and the arm fold.
    doc,raw=h.unpack(dest/'dock.glb')
    tracks=h.paths(doc,raw)
    te,v,mode=tracks[CORE,'translation']
    report['radialMm']={}
    for n in upper+lower+lift:
        p=d.relative(n)[:301]
        triangles=d.tri[n]
        if n.startswith('LowerKeeper'):
            # In contact through F92, stand clear from F97.
            p=p[97:]
        if n.startswith('Rock__'):
            # Arm changes yaw. During the swing z and the ball centre
            # relative to the pivot are fixed. Check at each saved yaw.
            seg=np.stack([p,p],1)
        else:
            # The rolling section has piecewise-linear additional keys.
            # The hardware remains still from F266 to the parked state.
            i=(te>te[266])&(te<=12.5)
            assert np.max(abs(d.p[n][266:301]-d.p[n][266]))<1e-4
            extra=p[-35]+(v[i].astype(float)-v[266])*1000@d.R[n][266]
            p=np.vstack([p[:-34],extra])
            seg=np.stack([p[:-1],p[1:]],1)
        minimum=float(query(triangles,seg).min())-d.radius
        report['radialMm'][n]=minimum
    print(k,'sphere envelope',sorted(report['radialMm'].items(),key=lambda item:item[1])[:5],flush=True)
    assert min(report['radialMm'].values())>0
    compare('keepers vs H',upper+lower,exterior)
    compare('keepers vs ring',upper+lower,cage)
    compare('top guides',names('UpperKeeper'),names('Ceiling'))
    compare('arm pivots',names('Rock__'),names('Trunnion','LowerKeeper'))
    compare('arms', [n for n in names('Rock__') if n.endswith('_-1')],[n for n in names('Rock__') if n.endswith('_1')])
    joints=set()
    if lift:
        report['joints']=joints4052(d,joints)
        compare('lift vs H',lift,exterior)
        compare('lift vs keepers',lift,upper+lower)
        compare('lift vs ring', [n for n in lift if not(n.startswith('Hang') and n.endswith('_4'))],cage)
        compare('slide vs socket',names('Send__'),names('FeedSocket'))
        compare('vertical vs feed',names('Hang__'),names('FeedSocket','Send__'))
        for i in range(4):
            for kind in ('Send__','Hang__'):
                compare(kind+str(i),[n for n in names(kind) if n.endswith('_'+str(i))],[n for n in names(kind) if n.endswith('_'+str(i+1))])
    with (dest/'clearance.json').open('x') as f:json.dump(report,f,indent=2)
    return sum(len(x['pairs']) for x in groups.values())

if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    trial=Path(sys.argv[sys.argv.index('--')+1])
    assert not sum(check(k,trial) for k in ('4030','4052'))




