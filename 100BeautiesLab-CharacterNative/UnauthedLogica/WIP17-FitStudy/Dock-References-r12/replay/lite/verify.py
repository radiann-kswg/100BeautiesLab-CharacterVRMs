"""Read-only full r12b vs lite check, same r13 normal on both sides."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import compare as c
from compare import W,Model,sha,json,read,np,matrix
from skin import decode,get,norm,defaultdict
import dock_check as d

U=W/'72TS-Unity-r13'
P=W/'72TS-Path-r12'
L=W/'72TS-BodyDock-Lite-r12'
F=W/'72TS-BodyDock-r12b'

def shared_frames(k):
    # The warmed-up lite capture also contains five dedicated serial closeups.
    names={run:{f.name for f in (U/run).glob(k+'-*.png')} for run in ('smooth','lite')}
    extra={f'{k}-{f}-number.png' for f in (299,300,402,504,505)}
    assert len(names['smooth'])==49 and names['lite']==names['smooth']|extra
    return sorted(names['smooth'])

def manifest(run):
    src=U/run
    m=read(src/'delivery.json')
    # Lite was collected before the shared batch finished. Smooth has the complete log.
    batch=read(U/'smooth'/'delivery.json')['unity']
    assert batch[-1]=='TSJoin13 DONE' and m['unity']==batch[:len(m['unity'])]
    assert m['run']==run and 'TSJoin13 COMPLETE '+run in m['unity']
    for f,h in m['files'].items():
        assert h==sha(src/f),f
    assert {n for n in m['files'] if n.endswith('.png')}=={p.name for p in src.glob('*.png')}
    for k in ('4030','4052'):
        shared_frames(k)
    return {i['id']:i for i in read(src/'inputs.json')['items']}

def static(src):
    # Static GLB has no animation. Keep geometry in the closed sphere frame.
    m=object.__new__(Model)
    m.raw=src.read_bytes()
    m.start=28+int.from_bytes(m.raw[12:16],'little')
    m.g=json.loads(m.raw[20:m.start-8])
    m.nodes={n['name']:n for n in m.g['nodes']}
    assert len(m.nodes)==len(m.g['nodes'])
    return m

def mesh(k,record):
    src=W/record['ballSource']
    stats=read(src.parent/'study.json')
    assert sha(src)==stats['ball']==record['inputs']['ball']
    assert sha(src.parent/'study.json')==record['inputs']['liteStudy']
    assert stats['input']==record['inputs']['fullBall']==sha(W/'72TS-ArmorCore-r12'/k/'ball.glb')
    assert stats['contact_error_mm']==0 and stats['pads']==8 and not stats['audit']['crossings']
    compact,full=static(src),static(W/'72TS-ArmorCore-r12'/k/'ball.glb')
    pieces=defaultdict(list)
    arms={}
    for name,n in compact.nodes.items():
        if 'mesh' not in n:continue
        ref=full.nodes[name]
        for attr in ['translation','rotation','scale']:
            assert n.get(attr)==ref.get(attr)
        rot=matrix(np.array(n.get('rotation',[0,0,0,1])))
        pos=np.array(n.get('translation',[0,0,0]))*1000-[0,0,174.7]
        count=0
        for prim in compact.g['meshes'][n['mesh']]['primitives']:
            key=compact.g['materials'][prim['material']]['name']
            pts=get(compact,prim['attributes']['POSITION']).astype(float)*1000@rot.T+pos
            faces=get(compact,prim['indices']).reshape(-1,3)
            pieces[key].append(pts[faces])
            count+=len(faces)
        if name.startswith('Arm__'):
            assert count>0
            arms[name]=count
    assert set(arms)=={name for name in full.nodes if name.startswith('Arm__')}
    assert len(arms)==stats['counts']['arm_nodes'] and sum(arms.values())==stats['counts']['arm_triangles']
    original={name:np.vstack(data) for name,data in pieces.items()}
    nfaces=sum(map(len,original.values()))
    assert nfaces==record['transferTriangles']==stats['counts']['total']
    report={}
    for key,file in [('glb','dock.glb'),('vrm',f'72TS{k}-Armored-WIP.vrm')]:
        a,b=Model(F/k/file),Model(L/k/file)
        assert sha(L/k/file)==record[key]
        assert sha(F/k/file)==record['inputs']['parent' if key=='glb' else 'parentVrm']
        assert a.keys.keys()==b.keys.keys()
        for name,tr in b.keys.items():
            for field in ('input','output'):
                assert np.array_equal(get(a,a.keys[name][field]),get(b,tr[field]))
            assert a.keys[name].get('interpolation','LINEAR')==tr.get('interpolation','LINEAR')
        xyz=decode(b,key=='vrm')
        assert xyz.keys()==original.keys()
        error=max(float(norm(xyz[t]-original[t]).max()) for t in original)
        assert error<.0003
        report[key]=dict(identical_tracks=len(b.keys),max_vertex_difference_mm=error)
    assert len(original['Serial'])==4752
    return dict(arms=len(arms),arm_triangles=sum(arms.values()),triangles=nfaces,serial=len(original['Serial']),
                touch_points=stats['pads'],hull_vertices=stats['hull_vertices'],compared=report)

def inspect(k,full,lite):
    b=read(L/k/'build.json')
    a=read(F/k/'build.json')
    assert b['files']==a['files']
    for name,h in b['files'].items():assert sha(L/k/name)==sha(F/k/name)==h
    for index in (k,k+'N'):
        for run in (full,lite):
            assert sha(W/run[index]['file'])==run[index]['sha']
    assert full[k+'N']['sha']==lite[k+'N']['sha']==b['inputs']['smooth']
    assert full[k]['sha']==a['vrm'] and lite[k]['sha']==b['vrm']
    assert full[k]['hidden']==a['transferTriangles'] and lite[k]['hidden']==b['transferTriangles']
    assert full[k]['tri']==a['triangles'] and lite[k]['tri']==b['triangles']==249500
    assert full[k]['tri']-full[k]['hidden']==lite[k]['tri']-lite[k]['hidden']
    assert full[k]['player']==lite[k]['player']
    shapes=mesh(k,b)
    checks=read(U/'lite/results.json')[k]
    first=read(U/'smooth/results.json')[k]
    assert (first['captures'],checks['captures'])==(49,54)
    varying={'hidden','captures'}
    assert {i:x for i,x in checks.items() if i not in varying}=={i:x for i,x in first.items() if i not in varying}
    logs={}
    for ext in ('.csv','-normal-edges.csv','-joints.csv','-angles.json'):
        p=U/'lite'/(k+ext)
        assert sha(p)==sha(U/'smooth'/p.name)
        logs[ext]=sha(p)
    folder=P/'Lite'
    tag=k+'-'+b['glb'][:8]
    path=read(folder/(tag+'.json'))
    assert path['glb']==b['glb'] and path['full']==a['glb'] and path['ball']==b['inputs']['ball']
    assert path['vrm']['sha']==b['vrm'] and path['smooth']['vrm']==lite[k+'N']['sha']
    assert path['smooth']['motion']==b['inputs']['smoothMotion']
    assert path['mesh']['arm_faces']==shapes['arm_triangles']
    assert path['support']['min_arm_margin']>0 and path['return_error']==0
    reference=read(P/'Arms'/(k+'-'+a['glb'][:8]+'.json'))
    assert path['support']['lock']==reference['support']['lock']==[[92,222],[378,508]]
    assert path['ground']['touch']==reference['ground']['touch']
    assert abs(path['roll']['min_R175']-reference['roll']['min_R175'])<.0001
    def table(p,cols=None):return np.loadtxt(p,delimiter=',',skiprows=1,usecols=cols)
    data=table(U/'lite'/(k+'.csv'))
    edge=table(U/'lite'/(k+'-normal-edges.csv'))
    assert np.isfinite(data).all() and np.isfinite(edge).all()
    assert np.array_equal(data[:,0],np.arange(len(data)))
    for item,actual in [(k,data[805:,1]),(k+'N',edge[:,1])]:
        assert np.array_equal(c.extra(Model(W/lite[item]['file']),item!=k),actual.astype('f'))
    frames=data[:805]
    ctl=table(folder/(tag+'-control.csv'))
    f=np.arange(805)
    showing=(f>=300)&(f<=504)
    dock=np.where(showing,300,np.where(f>504,f-204,f))
    normal=np.where(showing,f-300,0)
    assert np.array_equal(ctl[:,:5],np.c_[f,dock,normal,~showing,showing])
    assert np.array_equal(frames[:,3],showing) and np.max(abs(frames[:,1:3]*24-ctl[:,1:3]))<.0001
    route=table(folder/(tag+'-transfer.csv'),[1,2,3])
    pos=(frames[:,8:11]*[-1,1,-1])[:,[0,2,1]]
    delta=norm(pos-route[dock])
    assert delta.max()<.002 and np.max(abs(data[:,6:8]))<.002
    assert abs(pos[296:509]-pos[296]).max()<.002
    assert np.array_equal(frames[:,8:-9],frames[::-1,8:-9])
    assert np.array_equal(frames[300:505,-9:],frames[504:299:-1,-9:])
    axis=int(k=='4052')
    assert np.min(np.diff(pos[266:297,axis]))>0
    assert np.max(abs(pos[266:297,1-axis]-pos[266,1-axis]))<.002
    m=d.load(L/k/'dock.glb')
    time=d.timing(m,k)
    assert abs(abs(time['turn_deg'])-360)<.0001 and time['locked']==path['support']['lock']
    assert abs(time['displacement']-(pos[296,axis]-pos[266,axis]))<.002
    geometry=d.mechanisms(m,k)
    assert json.loads(json.dumps(geometry))==read(c.here/'motion.json')[k]['geometry']
    extra=c.subkeys(L/k/'dock.glb',data)
    assert max(extra.values())<.002
    joints=c.joint_check(U/'lite'/(k+'-joints.csv'),W/lite[k+'N']['file'],checks)
    r13=table(folder/(tag+'-r13.csv'))
    assert len(r13)==237 and r13[:,2:5].min()>0 and abs(r13[:,1]).max()<.001
    contact=read(L/k/'contact.json')
    assert contact['glb']==b['glb']
    errors=[max(abs(g['minMm']),abs(g['maxMm'])) for g in contact['clearance'].values()]
    assert max(errors)<.000344
    bounds=[0,92,222,266,296,300,402,504,508,538,582,712,804]
    return dict(full_vrm=a['vrm'],lite_vrm=b['vrm'],normal=lite[k+'N']['sha'],sha=logs,
          full_triangles=a['triangles'],lite_triangles=b['triangles'],full_ball=a['transferTriangles'],lite_ball=shapes,
          triangle_reduction_pct=100*(1-b['triangles']/a['triangles']),full_bytes=(W/full[k]['file']).stat().st_size,
          lite_bytes=(W/lite[k]['file']).stat().st_size,unity_samples=len(data)+len(edge),joints=joints,
          phase_max_distance_mm={f'{x}-{y}':float(delta[x:y+1].max()) for x,y in zip(bounds,bounds[1:])},
          join_mm=float(data[:,6].max()),return_mm=float(norm(pos[-1]-pos[0])),additional_max_axis_error_mm=extra,
          hold_on_floor=time['grounded_and_locked'],turn_deg=time['turn_deg'],move_mm=time['displacement'],
          shoe_over_core_mm=time['shoe_clearance_min_during_offset'],roller_error_max_mm=max(errors),
          arm_dock_mm=path['support']['min_arm_margin'],full_arm_dock_mm=reference['support']['min_arm_margin'],
          rolling_clearance_mm=path['roll']['min_R175'],floor_error_bound_mm=max(abs(v['continuous_'+side]) for
          v in path['continuous'].values() for side in ('upper','lower')),deployed_H_mm=r13[:,3].min(),arm_floor_mm=r13[:,2].min())

if __name__=='__main__':
    full,lite=manifest('smooth'),manifest('lite')
    print(json.dumps({k:inspect(k,full,lite) for k in ['4030','4052']},indent=2))
