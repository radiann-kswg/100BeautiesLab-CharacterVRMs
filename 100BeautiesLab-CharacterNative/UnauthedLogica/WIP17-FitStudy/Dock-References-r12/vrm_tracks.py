"""Check the r12 normal VRM track data against the GLB and the parked dock clock."""
from anchors import W,Model,np,read,json
from recheck import sha
import sys,argparse
from pathlib import Path
sys.path.insert(0,str(W/'72TS-Path-r12'))
from controller import sample
HERE=Path(__file__).resolve().parent

def test(k):
    armor=W/'72TS-ArmorCore-r12'/k
    normal=W/'72TS-NormalVRM-r12'/k
    pair=read(normal/'support.json')
    info=read(normal/'readback.json')
    path=normal/f'72TS{k}-Normal-r12-WIP.vrm'
    assert pair['vrm']==sha(path)==info['vrm']
    assert pair['motion']==sha(armor/'CoreDeploy.glb')==info['shell']
    assert pair['report']==sha(armor/'study.json') and pair['mounts']==sha(armor/'mounts.json')
    assert pair['ball']==sha(armor/'ball.glb')
    m,v=Model(armor/'CoreDeploy.glb'),Model(path)
    assert m.keys.keys()==v.keys.keys()
    count=0
    for key,p in m.keys.items():
        q=v.keys[key]
        assert p['interpolation']==q['interpolation']=='STEP'
        for name in ('input','output'):
            assert np.array_equal(m.array(p[name]),v.array(q[name])),(key,name)
        if key[0].startswith('Arm__'):
            count+=1
    assert count==pair['appendedTracks']==2*pair['rigidSupports']
    dock=read(HERE/'dock_results.json')[k]
    assert dock['controller']==sha(W/'72TS-Path-r12/controller.py')
    body=W/'72TS-BodyDock-r12'/k
    assert sha(body/f'72TS{k}-Armored-WIP.vrm')==dock['vrm']
    closed=read(body/'build.json')['inputs']['ball']
    assert closed==sha(W/'72TS-ArmorCore-r11'/k/'ball.glb')
    # Existing 205-frame normal phase covers every saved arm state.
    times=np.unique(np.concatenate([v.array(s['input'])[:,0] for s in v.keys.values()]))
    table=[sample(i/24) for i in range(805)]
    placed=[(i,s) for i,s in enumerate(table) if s['draw_normal']]
    assert all(s['draw_normal']!=s['draw_closed'] for s in table)
    assert [i for i,s in placed]==list(range(300,505))
    assert all(s['dock_time']==12.5 for i,s in placed)
    assert np.allclose([s['normal_time'] for i,s in placed],np.arange(205)/24,atol=1e-12,rtol=0)
    assert len(times)==237 and set(np.ceil(times*24-1e-6).astype(int))==set(range(205))
    return dict(source=pair['motion'],normal=pair['vrm'],dock=dock['vrm'],closed_dock=closed,
        closed_normal=pair['ball'],controller=dock['controller'],tracks=len(v.keys),arm_tracks=count,
        timestamps=len(times),frames=len(table),draw_normal=[placed[0][0],placed[-1][0]])
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',choices=['4030','4052'],nargs='+',default=['4030','4052'])
    args=parser.parse_args()
    print(json.dumps({k:test(k) for k in args.model},indent=2))
