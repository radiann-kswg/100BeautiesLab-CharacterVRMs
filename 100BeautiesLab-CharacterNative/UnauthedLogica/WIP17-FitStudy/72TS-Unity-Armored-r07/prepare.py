"""Independent r07 reference: sample H GLB for deployment, VRM cycle for weapon JSON."""
from pathlib import Path
import sys, json, struct, hashlib
import numpy as np
from scipy.spatial.transform import Rotation, Slerp

here = Path(__file__).resolve().parent
src = here.parent/'72TS-ArmoredVRM-r07'
player = here.parent/'Armed37-Check-r07/Core350-VRM-r01'
sys.path.insert(0, str(src))
from h_rig import unpack, names, paths, mesh, parent_of, world, sha, count
from armored import carrier, target
pins = {'4030':'146fa84f','4052':'4c47140e','4060':'306400bb'}

def read(path):
    return json.loads(path.read_bytes())

def sample(track, times):
    t, v, mode = track
    assert len(t)==len(v) and np.isfinite(v).all()
    if mode=='STEP':
        return v[np.maximum(0, np.searchsorted(t,times,side='right')-1)]
    assert mode=='LINEAR'
    if v.shape[1]==4:
        return Slerp(t,Rotation.from_quat(v))(times.clip(t[0],t[-1])).as_quat()
    return np.column_stack([np.interp(times,t,x) for x in v.T])

def prepare(k, out):
    file, glb = target(k), carrier(k)
    info, meta = read(file.parent/'build.json'),read(glb.parent/'carrier.json')
    assert info['sha'].startswith(pins[k]) and info['sha']==sha(file)
    assert info['carrier']==meta['sha']==sha(glb)
    for name, digest in info['files'].items():
        assert sha(file.parent/name)==digest
    side = lambda s:read(file.with_name(file.name.replace('WIP.vrm',s+'.json')))
    cycle, light = side('cycle'),side('lights')
    g,r = unpack(file)
    d,b = unpack(glb)
    assert [a['name'] for a in g['animations']]==['CoreDeploy','cycle']
    assert len(g['extensions']['VRMC_vrm']['humanoid']['humanBones'])==19
    assert count(g)==info['tri'] and len(g['nodes'])==info['nodes']
    gi,di = names(g),names(d)
    assert len(gi)==len(g['nodes']) and len(di)==len(d['nodes'])
    assert all(x['name'] in gi for x in g['nodes'])
    parent, orig = parent_of(g),parent_of(d)
    tracks = paths(d,b)
    embedded, weapons = [paths(dict(g,animations=[a]),r) for a in g['animations']]
    assert tracks.keys()==embedded.keys() and len(tracks)==info['tracks']
    for key,(t,v,mode) in tracks.items():
        assert np.array_equal(t,embedded[key][0]) and mode==embedded[key][2]
    fps = meta['fps']
    grid = np.arange(meta['frames'],dtype='f')/np.float32(fps)
    keys = np.unique(np.concatenate([x[0] for x in tracks.values()]))
    times = np.r_[grid,np.setdiff1d(keys,grid)]
    assert (fps,len(grid),len(keys),len(times),keys[0],keys[-1])==(24,601,567,955,0,25)
    assert cycle['model']==light['model']=='72TS'+k+'-Armored'
    assert cycle['fps']==light['fps']==fps and cycle['frames']==light['frames']==96
    assert len(light['weights'])==cycle['frames'] and len(cycle['tracks'])==len(weapons)
    assert {(x['bone'],'rotation' if x['rotation'] else 'translation') for x in cycle['tracks']}==weapons.keys()
    custom = g['extensions']['VRMC_vrm']['expressions']['custom']
    assert set(light['expressions'])==custom.keys()
    mats = []
    for name in light['expressions']:
        binds=custom[name]['materialColorBinds']
        mat,={x['material'] for x in binds}
        mats.append(g['materials'][mat]['name'])
    yaw = Rotation.from_quat(d['nodes'][di['Transfer__Core']]['rotation']).as_rotvec(degrees=True)
    assert np.allclose(yaw,[0,0,meta['yaw_deg']]) and meta['yaw_deg']==(-15.5 if k=='4060' else 0)
    # Non-door GLB animated channels are local to the same hierarchy.
    # Express each door in its actual VRM parent, preserving its original rest orientation.
    W,D = world(g),world(d)
    seat = gi['TS350_Seat']
    assert np.allclose(W[seat],D[0],atol=2e-7)
    rest = lambda n:n.get('translation',[0,0,0])+n.get('rotation',[0,0,0,1])
    base = np.array([rest(n) for n in g['nodes']])
    deploy = np.broadcast_to(base,(len(times),*base.shape)).copy()
    for name,i in di.items():
        if not i or name.startswith(k+'_'):continue
        j=gi[name]
        assert parent[j]==(gi[d['nodes'][orig[i]]['name']] if orig[i] else seat)
        deploy[:,j]=rest(d['nodes'][i])
    slices = {'translation':slice(3),'rotation':slice(3,None)}
    for (name,prop),track in tracks.items():
        j=gi[name]
        val=sample(track,times)
        if name.startswith(k+'_'):
            assert '_Door_' in name and orig[di[name]]==0
            change=np.linalg.inv(W[parent[j]])@D[0]
            if prop=='translation':
                val=val@change[:3,:3].T+change[:3,3]
            else:
                rot=Rotation.from_matrix(change[:3,:3])
                val=(rot*Rotation.from_quat(val)*rot.inv()).as_quat()
        deploy[:,j,slices[prop]]=val
    move=np.broadcast_to(base,(cycle['frames'],*base.shape)).copy()
    for (name,prop),(t,val,mode) in weapons.items():
        assert np.array_equal(t,grid[:len(move)])
        move[:,gi[name],slices[prop]]=val
    # Rest after switching back from cycle with weights cleared.
    values=np.concatenate([deploy,move,deploy[:1]]).astype('<f')
    values[:,:,[0,4,5]]*=-1
    assert np.isfinite(values).all()
    def vertices(name,material=None):
        return np.vstack([v[f.ravel()] for v,f,p in mesh(d,b,d['nodes'][di[name]])
                          if not material or d['materials'][p['material']]['name']==material])
    armor=np.vstack([v@D[i,:3,:3].T+D[i,:3,3] for name,i in di.items()
                     if name.startswith(k+'_') and 'mesh' in d['nodes'][i]
                     for v,_,_ in mesh(d,b,d['nodes'][i])])
    box=(armor.max(0)+armor.min(0))*.5
    box[0]*=-1
    extent=np.ptp(armor,axis=0)*.5
    pad=float(vertices('Landing__pad')[:,2].min())
    lift=float(vertices('Study__Lift')[:,2].max())
    deck=k+'_TS_deck_1'
    ink=vertices(deck,'IS Oxide')@D[di[deck],:3,:3].T+D[di[deck],:3,3]
    front=ink[ink[:,2]>ink[:,2].max()-1e-5]
    center=(front.min(0)+front.max(0))*.5
    center[0]*=-1
    half=max(float(np.ptp(front[:,1])),float(np.ptp(front[:,0]))*.75)*.62
    with (out/(k+'.bin')).open('wb') as f:
        f.write(struct.pack('<ii',len(gi),len(times)))
        for i,node in enumerate(g['nodes']):
            name=node['name'].encode()
            f.write(struct.pack('<ii',int(parent.get(i,-1)),len(name)))
            f.write(name)
        times.astype('<f').tofile(f)
        values.tofile(f)
    print(k,len(times),len(gi),len(tracks),len(weapons),yaw,flush=True)
    return dict(id=k,sha=info['sha'],file=file.relative_to(src).as_posix(),carrier=info['carrier'],
                glb=glb.relative_to(here.parent).as_posix(),files=info['files'],nodes=len(gi),tri=count(g),
                channels=len(tracks),steps=sum(p=='rotation' and v[2]=='STEP' for (_,p),v in tracks.items()),
                skins=len(g['skins']),fps=fps,grid=len(grid),extra=len(times)-len(grid),keys=len(keys),
                timesSHA=hashlib.sha256(times.astype('<f').tobytes()).hexdigest(),yaw=float(yaw[2]),
                cycle=cycle['frames'],weaponTracks=len(weapons),materials=mats,
                box=box.tolist(),extent=extent.tolist(),pad=pad,lift=lift,stamp=center.tolist(),half=half)

if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    data=dict(items=[prepare(k,out) for k in pins],
              scripts={p.name:sha(p) for p in [*player.glob('TS350*.cs.txt'),*here.glob('*.cs.txt')]})
    (out/'inputs.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    (out/'location.txt').write_text(str(src),encoding='utf8')
