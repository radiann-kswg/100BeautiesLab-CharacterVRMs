"""Inspect r12 rigid telescopes in the saved animation, using mesh faces, not scene names alone."""
from anchors import W,Model,np,faces,phases,norm,read,hashlib,json
from pathlib import Path
import argparse
from recheck import matrix,sha
HERE=Path(__file__).resolve().parent

def axes(q):
    x,y,z,w=(q/norm(q)[:,None]).T
    return (np.c_[1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y)],
            np.c_[2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x)],
            np.c_[2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)])

def inspect(k,folder,track):
    baseline=W/'72TS-ArmorCore-r11'/k
    previous=read(baseline/'study.json')
    old=Model(baseline/'CoreDeploy.glb')
    new=Model(folder/k/'CoreDeploy.glb')
    assert previous['sha256']==hashlib.sha256(old.raw).hexdigest()
    old.audit(True)
    stats=new.audit(True)
    names=list(new.nodes)[1:]
    assert names[:len(old.nodes)-1]==list(old.nodes)[1:]
    assert set(new.g['nodes'][0]['children'])==set(range(1,len(new.nodes)))
    assert not any(set(n)&{'matrix','scale','skin','weights'} for n in new.g['nodes'][1:])
    assert all(k[1] in ('translation','rotation') for k in new.tracks)
    assert not any('targets' in p for m in new.g['meshes'] for p in m['primitives'])
    # Old animations must be identical at every saved pose.
    for key,tr in old.tracks.items():
        assert np.array_equal(tr,new.tracks[key]),key
    raw=(baseline/'ball.glb').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==previous['ball']
    start=28+int.from_bytes(raw[12:16],'little')
    data=raw[start:]
    assert new.raw[new.start:new.start+len(data)]==data
    assert old.g['meshes']==new.g['meshes'][:len(old.g['meshes'])]
    assert old.g['nodes'][1:]==new.g['nodes'][1:len(old.nodes)]
    assert old.g['materials']==new.g['materials']
    assert old.g['nodes'][0]['rotation']==new.g['nodes'][0]['rotation']
    ball=(folder/k/'ball.glb').read_bytes()
    length=int.from_bytes(ball[12:16],'little')
    assert json.loads(ball[20:20+length])['nodes']==new.g['nodes']
    assert new.raw[new.start:].startswith(ball[28+length:])
    offset=np.cumsum([0]+[sum(new.g['accessors'][x['indices']]['count']//3 for x in new.g['meshes'][n['mesh']]['primitives'])
                         for n in new.g['nodes'][1:]])
    rows=read(track)
    lookup={r['plate']:r for r in rows}
    plates={n for n in names if n.startswith('Armor__')}
    assert set(lookup)==plates and len(rows)==len(plates)
    def anchor(i,name):
        ix=np.searchsorted(offset,i,'right')-1
        assert names[ix]==name
        face=faces(new,name)[i-offset[ix]]
        r,x=phases(new,name)
        return r@face.mean(0)+x
    expected=set()
    results={}
    closed=0.
    limit=0.
    for plate,row in lookup.items():
        parent=row['root']
        chain=[plate]
        while parent in plates:
            assert parent not in chain
            chain.append(parent)
            parent=lookup[parent]['root']
        assert parent in old.nodes
        path=np.asarray(row['points'])
        assert len(path)==103
        ends=[anchor(row['faces'][0],plate),anchor(row['faces'][-1],row['root'])]
        bent=path.shape[1]==3
        error=0.
        overlap=np.inf
        jump=0.
        angle_frame=None
        stages=[]
        sleeve_gap=np.inf
        max_roll_error=0.
        if bent:
            pin='Arm__'+plate[7:]+'__Pin'
            expected.add(pin)
            elbow=new.pos(pin)[:103]
            axis=axes(new.rot(pin)[:103])[2]
            v=new.vertices(pin)
            assert norm(v).max()+norm(elbow-path[:,1]).max()<row['radius']
            closed=max(closed,norm(v@matrix(new.rot(pin)[0]).T+elbow[0]-[0,0,174.7]).max())
            limit=max(limit,float(np.hypot(elbow[:,0],elbow[:,1]).max()+norm(v).max()))
        for j in range(path.shape[1]-1):
            tag='Arm__'+plate[7:]+'__'+str(j)+'__'
            n1,n2=tag+'SocketA',tag+'SocketB'
            slides=sorted(n for n in names if n.startswith(tag+'Slide'))
            assert len(slides)>1
            stages.append(len(slides))
            a,b=new.pos(n1)[:103],new.pos(n2)[:103]
            if bent:
                local_y=axes(new.rot(n1)[:103])[1]
                error=max(error,norm(a-elbow).max(),norm(b-ends[j]).max(),norm(axis-local_y).max()*row['radius'])
            else:
                error=max(error,norm(a-ends[0]).max(),norm(b-ends[1]).max())
            d=b-a
            unit=d/norm(d)[:,None]
            angles=np.rad2deg(np.arccos(np.clip((unit[1:]*unit[:-1]).sum(1),-1,1)))
            if angles.max()>jump:
                jump=angles.max()
                angle_frame=int(angles.argmax()+1)
            intervals=[]
            prev=None
            origin=path[:,1 if bent else 0]
            ray=path[:,2*j if bent else 1]-origin
            span=norm(ray)
            guide=ray/span[:,None]
            for n in [n1,*slides,n2]:
                expected.add(n)
                p=new.pos(n)[:103]
                q=new.rot(n)[:103]
                x,_,z=axes(q)
                sign=-1 if n==n2 else 1
                v=new.vertices(n)
                # Conservative vertex bound against the very same capsules as wheel_sweep.
                along=((p-origin)*guide).sum(1)
                err=norm(p-origin-guide*along[:,None]).max()+norm(z-sign*guide).max()*abs(v[:,2]).max()
                out=np.maximum(-along.min()-sign*v[:,2],(along-span).max()+sign*v[:,2])
                assert (np.hypot(np.hypot(v[:,0],v[:,1]),np.maximum(0,out))+err).max()<row['radius'],n
                if n in slides:
                    radii=np.hypot(v[:,0],v[:,1])
                    if prev is not None:
                        inner,prior=prev
                        max_roll_error=max(max_roll_error,float(norm(x-prior).max()))
                        # Adjacent regular polygons are identically oriented.
                        ring=(v[:,2]==v[:,2].min())&(radii>0)
                        sides=len(np.unique(v[ring,:2],axis=0))//(1 if n==slides[-1] else 2)
                        assert sides in (6,8)
                        sleeve_gap=min(sleeve_gap,(inner-radii.max())*np.cos(np.pi/sides))
                    prev=radii.min(),x
                closed=max(closed,norm(v@matrix(q[0]).T+p[0]-[0,0,174.7]).max())
                limit=max(limit,float(np.hypot(p[:,0],p[:,1]).max()+norm(v).max()))
                error=max(error,norm(np.cross(p-a,unit)).max(),(norm(z-sign*unit)*np.abs(v[:,2]).max()).max())
                length=(p-a)*unit
                intervals.append(length.sum(1)[:,None]+np.sort(sign*np.array([v[:,2].min(),v[:,2].max()])))
            error=max(error,abs(intervals[0][:,1]-intervals[1][:,0]).max(),
                      abs(intervals[-2][:,1]-intervals[-1][:,0]).max())
            overlap=min(overlap,min((x[:,1]-y[:,0]).min() for x,y in zip(intervals[1:-2],intervals[2:-1])))
        results[plate]=dict(chain=chain+[parent],stages=stages,min_overlap=overlap,
                              max_alignment_error=error,nominal_radial_gap=sleeve_gap,roll_axis_delta=max_roll_error,max_step_deg=jump,step_to=angle_frame)
    assert expected==set(names[len(old.nodes)-1:])
    route=read(HERE/'dock_results.json')[k]['timing']
    summary=dict(sha=hashlib.sha256(new.raw).hexdigest(),route_sha=sha(track),tracks=stats,
        plates=len(plates),arm_nodes=len(expected),triangles=int(offset[-1]),closed_arm_radius=closed,
        conservative_arm_h_margin=route['displacement']-route['bounds']['max_relative']-limit,
        max_alignment_error=max(e['max_alignment_error'] for e in results.values()),
        min_nominal_radial_gap=min(e['nominal_radial_gap'] for e in results.values()),
        max_roll_delta=max(e['roll_axis_delta'] for e in results.values()),
        min_overlap=min(e['min_overlap'] for e in results.values()),
        max_step_deg=max(e['max_step_deg'] for e in results.values()),results=results)
    info=read(folder/k/'study.json')
    assert info['sha256']==summary['sha'] and info['ball']==sha(folder/k/'ball.glb')
    assert info['counts']['triangles']==summary['triangles']<=300000
    assert info['audit']['frame_count']==103 and not info['audit']['crossings']
    assert summary['max_alignment_error']<.0003 and summary['min_overlap']>0
    assert closed<175 and summary['conservative_arm_h_margin']>0
    assert summary['min_nominal_radial_gap']>0 and summary['max_roll_delta']<1e-6
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=W/'72TS-ArmorCore-r12')
    parser.add_argument('--model',choices=['4030','4052'],nargs='+',default=['4030','4052'])
    args=parser.parse_args()
    print(json.dumps({k:inspect(k,args.root,args.root/k/'mounts.json')
                      for k in args.model},indent=2))
