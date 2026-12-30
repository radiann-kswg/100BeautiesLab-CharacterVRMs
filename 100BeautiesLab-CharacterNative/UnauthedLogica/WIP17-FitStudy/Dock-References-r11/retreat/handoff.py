"""Read-only 72TS check for a separate dock, closed-ball travel and normal clip.
Print JSON to stdout. Distances in mm, Z up. No model or cache writes.
"""
import sys, csv, json, hashlib, argparse
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from recheck import Model, matrix, sha, read, spans, W, np

def load_dock(path):
    m=Model(path)
    m.tracks={}
    assert len(m.nodes)==len(m.g['nodes'])
    times=None
    for key,s in m.keys.items():
        assert s['interpolation'] in ('LINEAR','STEP')
        t=m.array(s['input'])[:,0]
        if times is None:times=t
        assert np.array_equal(t,times), 'Non-uniform tracks need individual sampling'
        m.tracks[key]=m.array(s['output'])
    m.count=len(times)
    assert abs(times-np.arange(m.count)/24).max()<.00001
    m.parent={m.g['nodes'][idx]['name']:n for n,node in m.nodes.items() for idx in node.get('children',[])}
    m.cache={}
    return m

def world(m,n):
    if n in m.cache:return m.cache[n]
    node=m.nodes[n]
    assert 'matrix' not in node and 'scale' not in node and (n,'scale') not in m.keys
    p=m.pos(n)
    if (n,'rotation') in m.keys:
        q=m.rot(n)
        r=np.array([matrix(x) for x in q])
    else:
        r=matrix(np.array(node.get('rotation',[0,0,0,1])))[None,:,:]
    if n in m.parent:
        origin,rot=world(m,m.parent[n])
    else:
        origin=np.zeros(3)
        rot=np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])[None,:,:]
    m.cache[n]=(origin+np.einsum('tij,tj->ti',rot,p),rot@r)
    return m.cache[n]

def normal(k):
    src=W/'72TS-NormalVRM-r11'/k
    unity=W/'72TS-Unity-Normal-r11'
    trial=next(item for item in read(unity/'inputs.json')['items'] if item['id']==k)
    vrm=sha(src/f'72TS{k}-Normal-r11-WIP.vrm')
    rb=read(src/'readback.json')
    assert trial['sha']==vrm==rb['vrm']
    glb=sha(W/'72TS-ArmorCore-r11'/k/'CoreDeploy.glb')
    assert rb['shell']==glb==read(HERE.parent/'results.json')[k]['normal_sha']
    with (unity/f'{k}.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert [int(r['sample']) for r in rows]==list(range(905))
    assert all(int(r['bad_count'])==0 for r in rows)
    assert abs(float(rows[-1]['seconds'])-8.5)<.00001
    return dict(vrm=vrm,glb=glb,duration_s=8.5,unity_samples=len(rows),
                max_mm=max(float(r['max_mm']) for r in rows),max_deg=max(float(r['max_deg']) for r in rows))

def inspect(k,folder):
    src=folder/k
    files=[src/'dock.glb',src/f'72TS{k}-Armored-WIP.vrm']
    m,v=map(load_dock,files)
    assert m.count==v.count
    ref=read(HERE.parent/'results.json')[k]
    digest=[hashlib.sha256(x.raw).hexdigest() for x in (m,v)]
    build=read(src/'build.json')
    assert digest==[build['glb'],build['vrm']]
    assert build['inputs']['ball']==ref['ball_sha'], 'Recheck the new ball and normal pose first'
    mid=m.count//2
    assert m.count==2*mid+1
    core,q=world(m,'Transfer__Core')
    ring,_=world(m,'Ring')
    still=np.ones(m.count,bool)
    for key,track in m.tracks.items():
        still&=(track==track[mid]).all(1)
    # Compare the two exports through the complete joint hierarchy.
    max_error=max_rot=0.
    tips=[]
    for n in ['Transfer__Core','Ring']+[f'Shoe_{i}' for i in range(4)]:
        p,r=world(m,n)
        pv,rv=world(v,n)
        max_error=max(max_error,float(abs(p-pv).max()))
        max_rot=max(max_rot,float(abs(r-rv).max()))
        if n.startswith('Shoe_'):
            tips.append(p[:,2]+(r[:,2,:]@m.vertices(n).T).min(1))
    assert max_error<.001 and max_rot<.00001
    floor=(abs(core[:,2]-174.7)<.001)&(abs(q-np.eye(3)).max((1,2))<.00001)
    shoe_gap=np.min(tips,axis=0)-core[:,2]-175
    travel=core[:,:2]-ring[:,:2]
    excursion=np.linalg.norm(travel,axis=1)
    pause=next((s for s in spans(still) if s[0]<=mid<=s[1]),None)
    assert pause
    seconds=(pause[1]-pause[0])/24
    info=normal(k)
    return dict(dock_glb=digest[0],dock_vrm=digest[1],same_dock_as_r11=digest[0]==ref['dock_sha'],
                normal_r11=info,frames=m.count,vrm_pos_delta_mm=max_error,vrm_rot_matrix_delta=max_rot,
                core_center_at_mid_mm=core[mid].tolist(),core_unchanged_at_ends=bool(np.allclose(core[0],core[-1])),
                upright_floor_center=spans(floor),folded_shoes_above_R175=spans(floor&(shoe_gap>0)),
                folded_shoe_gap_at_mid_mm=shoe_gap[mid],all_tracks_static_at_mid=pause,hold_seconds=seconds,
                missing_seconds_before_travel=max(0,info['duration_s']-seconds),
                relative_xy_max_mm=excursion.max(),relative_xy_motion=spans(excursion>.001),
                nonaligned_when_shoes_low=spans(floor&(shoe_gap<=0)&(excursion>.001)),
                relative_xy_at_mid_mm=travel[mid].tolist())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--dock-root',type=Path,default=W/'72TS-BodyDock-r11')
    parser.add_argument('--unit',choices=['4030','4052'])
    args=parser.parse_args()
    print(json.dumps({k:inspect(k,args.dock_root) for k in ([args.unit] if args.unit else ['4030','4052'])},indent=2))
