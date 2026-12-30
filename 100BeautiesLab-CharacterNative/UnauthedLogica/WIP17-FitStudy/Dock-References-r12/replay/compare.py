"""Read-only Unity/GLB comparison. A legacy replay requires explicit --baseline."""
import argparse, sys, json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from anchors import W, Model, matrix, np, read
from recheck import sha

def extra(v,normal):
    n=205 if normal else 601
    grid=np.arange(n,dtype='f')/np.float32(24)
    times=np.unique(np.concatenate([v.array(x['input']).ravel() for x in v.keys.values()])).astype('f')
    if normal:
        samples=np.r_[times,np.nextafter(times[1:],np.float32(0)),np.nextafter(times[:-1],np.float32(9))]
    else:
        samples=np.r_[times,(times[:-1]+times[1:])*np.float32(.5)]
    return np.setdiff1d(samples,grid)

def signature(dock,full):
    # A missing projection rules out a matching point. Positive hits alone do not establish identity.
    tri=dock.g['meshes'][dock.nodes['Transfer__Core']['mesh']]['primitives']
    size=sum(dock.g['accessors'][t['indices']]['count']//3 for t in tri)
    axis=np.array([.543217,.684326,.478916])
    axis/=np.linalg.norm(axis)
    points=np.sort(dock.vertices('Transfer__Core')@axis)
    groups={'Armor__':[],'Arm__':[]}
    for n,obj in full.nodes.items():
        for prefix,records in groups.items():
            if n.startswith(prefix):
                R=matrix(obj.get('rotation',[0,0,0,1]))
                p=np.asarray(obj['translation'])*1000-[0,0,174.7]
                target=full.vertices(n)@(R.T@axis)+(p@axis)
                ix=np.clip(np.searchsorted(points,target),1,len(points)-1)
                dist=np.minimum(abs(target-points[ix]),abs(target-points[ix-1]))
                records.append(float(dist.max()))
    panels,arms=list(groups.values())
    assert panels and arms and max(panels)<.0002
    return dict(triangles=size,panels=len(panels),panel_max_mm=max(panels),arm_nodes=len(arms),
                arms_with_missing_vertices=sum(v>.0002 for v in arms),projection_tolerance_mm=.0002)

def subkeys(dpath,rows):
    import dock_check as d
    m=d.load(dpath)
    t=rows[:,1].astype('f').astype(float)
    parent,R=d.world(m,'Dock__Body')
    assert np.abs(R-np.eye(3)).max()<1.e-6
    offset=np.column_stack([np.interp(t,d.base,c) for c in parent.T])
    errors={}
    for j,name in enumerate(['Transfer__Core','LowerKeeper__-1','LowerKeeper__1']):
        assert m.parent[name]=='Dock__Body'
        stamps,xyz=m.extra[name]
        coords=offset+1000*np.column_stack([np.interp(t,stamps,c) for c in xyz.T])
        world=coords[:,[0,2,1]]*[-1,1,-1]
        err=np.abs(rows[:,8+3*j:11+3*j]-world)
        errors[name]=float(err.max())
    return errors

def joint_check(path,vrm,checks):
    import csv
    from arm_check import axes,norm
    from collections import defaultdict
    log=defaultdict(list)
    m=Model(vrm)
    m.audit(True)
    with path.open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            lst=log[row['name']]
            assert len(lst)==int(row['sample'])
            lst.append([float(row[field]) for field in ('x','y','z','qx','qy','qz','qw')])
    assert log.keys()=={n for n in m.nodes if n.startswith('Arm__') and n.endswith('__SocketA')}
    peak=0.
    worst=None
    shift=0.
    angle=0.
    for name,data in log.items():
        x=np.array(data)
        assert x.shape==(205,7) and np.isfinite(x).all() and np.array_equal(x,x[::-1])
        p=x[:,:3]*[-1000,1000,1000]
        q=x[:,3:]*[1,-1,-1,1]
        target=m.rot(name)
        shift=max(shift,float(norm(p-m.pos(name)).max()))
        diff=np.minimum(norm(q-target),norm(q+target))
        angle=max(angle,float(np.degrees(4*np.arcsin(diff*.5)).max()))
        z=axes(q)[2]
        change=np.degrees(np.arccos(np.clip((z[1:]*z[:-1]).sum(-1),-1,1)))
        if change.max()>peak:
            peak=float(change.max())
            worst=[name,int(change.argmax()+1)]
    assert shift<.001 and angle<.001
    assert abs(checks['joints']['axisDeg']-peak)<.00001
    return dict(sha=sha(path),links=len(log),samples=205*len(log),max_position_mm=shift,
                max_quaternion_deg=angle,max_step_deg=peak,worst=worst)

def inspect(k,unity,path,meta):
    dock,normal=meta[k],meta[k+'N']
    root=(W/dock['file']).parent
    record=read(root/'build.json')
    dpath=root/'dock.glb'
    assert sha(dpath)==record['glb']
    assert sha(W/dock['file'])==dock['sha']==record['vrm']
    assert sha(W/normal['file'])==normal['sha']
    assert dock['player']==normal['player']
    nr=(W/normal['file']).parent
    support=read(nr/'support.json')
    assert support['vrm']==normal['sha']
    source=W/record['ballSource']
    assert record['inputs']['ball']==sha(source)
    base=W/'72TS-ArmorCore-r12'/k
    assert support['ball']==sha(base/'ball.glb') and support.get('source',support['motion'])==sha(base/'CoreDeploy.glb')
    model=Model(base/'CoreDeploy.glb')
    stats=signature(Model(dpath),model)
    assert stats['arm_nodes']==support['rigidSupports'] and stats['panels']==support['panels']
    lost=record['collapsed'].get('Transfer__Core',{}).get('total',0)
    assert stats['triangles']-lost==dock['hidden']
    same=record['inputs']['ball']==support['ball']
    if same:
        verified=read(here/'skin.json')[k]
        if verified['normal']!=normal['sha']:
            smooth=read(here/'smooth.json')[k]
            assert smooth['vrm']==normal['sha'] and smooth['ball']==verified['ball']
            assert smooth['glb']==support['motion'] and smooth['source']==sha(base/'CoreDeploy.glb')
        assert verified['checks']['vrm']['sha']==dock['sha']
        assert verified['checks']['glb']['sha']==record['glb']
        assert not stats['arms_with_missing_vertices'] and stats['triangles']==verified['checks']['glb']['core_faces']
    check=(path/'Arms'/(k+'-'+record['glb'][:8]+'.json') if same else
           path/(k+'-check-'+record['glb'][:8]+'.json'))
    independent=read(check)
    if same:
        measured=read(here/'motion.json')[k]
        assert measured['independent']==sha(check) and measured['vrm']==dock['sha']
        assert independent['vrm']['sha']==dock['sha'] and independent['normal_vrm']==verified['normal']
        track=check.with_name(check.stem+'-transfer.csv')
    else:
        assert independent['source']==record['glb'] and independent['route']==record['inputs']['retreat']
        track=check.with_suffix('.csv')
    route_source=record
    if same:
        route_source=read(W/'72TS-BodyDock-r12'/k/'build.json')
        assert route_source['glb']==independent['parent']==record['inputs']['parent']
        assert route_source['vrm']==record['inputs']['parentVrm']
    assert sha(path/(k+'-roll.csv'))==route_source['inputs']['retreat']
    assert sha(path/(k+'-sub.csv'))==route_source['inputs']['rollSub']
    def csv(f,cols=None):
        return np.loadtxt(f,delimiter=',',skiprows=1,usecols=cols)
    file=unity/(k+'.csv')
    edges=unity/(k+'-normal-edges.csv')
    rows,steps=csv(file),csv(edges)
    assert np.isfinite(rows).all() and np.isfinite(steps).all()
    assert len(rows)==805+dock['extra'] and len(steps)==normal['extra']
    assert np.array_equal(rows[:,0],np.arange(len(rows)))
    assert np.array_equal(steps[:,0],np.arange(len(steps))+205)
    for item,actual in [(dock,rows[805:,1]),(normal,steps[:,1])]:
        v=Model(W/item['file'])
        expected=extra(v,item is normal)
        assert np.array_equal(actual.astype('f'),expected)
    main=rows[:805]
    f=np.arange(805)
    show=(f>=300)&(f<=504)
    di=np.where(show,300,np.where(f>504,f-204,f))
    ni=np.where(show,f-300,0)
    assert np.array_equal(main[:,3],show)
    assert np.max(abs(main[:,1:3]*24-np.c_[di,ni]))<.0001
    assert np.array_equal(csv(check.with_name(check.stem+'-control.csv'),[1,2,3,4]),np.c_[di,ni,~show,show])
    reference=csv(track,[1,2,3])
    pos=main[:,8:11]*[-1,1,-1]
    pos=pos[:,[0,2,1]]
    delta=np.abs(pos-reference[di]).max(1)
    assert delta.max()<.002 and np.abs(main[:,6:8]).max()<.002
    assert np.abs(rows[:,4:6]).max()<.01 and np.abs(steps[:,2:4]).max()<.01
    assert np.abs(main[296:509,8:11]-main[296,8:11]).max()<.002
    reverse=np.abs(main[:,8:-9]-main[::-1,8:-9]).max()
    nr_reverse=np.abs(main[300:505,-9:]-main[504:299:-1,-9:]).max()
    assert max(reverse,nr_reverse)<.002
    axis=0 if k=='4030' else 1
    roll=pos[266:297]-pos[266]
    assert np.all(np.diff(roll[:,axis])>0) and np.max(abs(roll[:,1-axis]))<.002
    assert np.max(abs(pos[508:539]-pos[296:265:-1]))<.002
    bounds=(0,92,222,266,296,300,402,504,508,538,582,712,804)
    phases={f'{a}-{b}':float(delta[a:b+1].max()) for a,b in zip(bounds,bounds[1:])}
    checks=read(unity/'results.json')[k]
    for name,value in [('samples',len(rows)),('normalSamples',205+len(steps)),('position_mm',rows[:,4].max()),
                      ('rotation_deg',rows[:,5].max()),('join_mm',main[:,6].max()),('center_mm',delta.max()),
                      ('normalEdgeMM',steps[:,2].max()),('normalEdgeDeg',steps[:,3].max()),
                      ('normal_reverse_mm',nr_reverse),('dock_reverse_mm',reverse)]:
        assert abs(checks[name]-value)<1e-9,name
    if k=='4052':assert checks['feed_mm']==rows[:,7].max()==0
    assert len(list(unity.glob(k+'-*.png')))==checks['captures']==(49 if same else 43)
    joints=joint_check(unity/(k+'-joints.csv'),W/normal['file'],checks) if same else None
    extra_error=subkeys(dpath,rows)
    assert max(extra_error.values())<.002
    return dict(same_supported_ball=same,armored_vrm=dock['sha'],normal_vrm=normal['sha'],
          all_world_axes_mm=extra_error,inputs=sha(unity/'inputs.json'),results=sha(unity/'results.json'),
          armored_ball=record['inputs']['ball'],normal_ball=support['ball'],core=stats,removed_faces=lost,
          csv=sha(file),normal_edges=sha(edges),joints=joints,main=805,additional_dock=len(rows)-805,
          additional_normal=len(steps),max_phase_axis_error_mm=phases,
          retreat_mm=float(roll[-1,axis]),return_error_mm=float(np.max(abs(pos[-1]-pos[0]))),
          roll_margin_R175_mm=independent['roll']['min_R175'],join_mm=checks['join_mm'],
          maximum_mm=float(max(rows[:,4].max(),steps[:,2].max())),
          maximum_deg=float(max(rows[:,5].max(),steps[:,3].max())))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--unity',type=Path)
    parser.add_argument('--path',type=Path,default=W/'72TS-Path-r12')
    parser.add_argument('--baseline',action='store_true')
    args=parser.parse_args()
    if args.unity is None:
        args.unity=W/('72TS-Unity-r12' if args.baseline else '72TS-Unity-r13/smooth')
    meta={item['id']:item for item in read(args.unity/'inputs.json')['items']}
    result={k:inspect(k,args.unity,args.path,meta) for k in ('4030','4052')}
    print(json.dumps(result,indent=2))
    if not args.baseline and not all(x['same_supported_ball'] for x in result.values()):
        sys.exit('Pending: armored payload is different from the supported normal ball.')
