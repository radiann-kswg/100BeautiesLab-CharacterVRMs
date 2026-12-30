"""Check smoothed GLB and VRM against the full dock and closed, standing and return poses."""
from skin import W,Model,normal_arms,decode,read,sha,get,np,json,norm
from compare import here
from arm_check import axes
import elbow_check,wheel_sweep
import argparse

def run(k):
    src=W/'72TS-Smooth-r13'/k
    old=W/'72TS-ArmorCore-r12'/k
    meta=read(src/'support.json')
    a,b=old/'CoreDeploy.glb',src/'CoreDeploy.glb'
    vrm=src/f'72TS{k}-Normal-r13-WIP.vrm'
    assert sha(a)==meta['source'] and sha(b)==meta['motion'] and sha(vrm)==meta['vrm']
    assert sha(old/'ball.glb')==meta['ball']
    orig,after,v=Model(a),Model(b),Model(vrm)
    for m in (orig,after,v):m.audit(True)
    assert orig.g['nodes']==after.g['nodes'] and orig.g['meshes']==after.g['meshes']
    data=(old/'ball.glb').read_bytes()
    assert after.raw[after.start:].startswith(data[28+int.from_bytes(data[12:16],'little'):])
    assert orig.keys.keys()==after.keys.keys()==v.keys.keys()
    edges=[0,102,204]
    changes=0
    for key,track in after.keys.items():
        assert np.array_equal(get(orig,orig.keys[key]['input']),get(after,track['input']))
        for field in ['input','output']:
            assert np.array_equal(get(v,v.keys[key][field]),get(after,track[field]))
        if not np.array_equal(after.tracks[key],orig.tracks[key]):
            assert key[0].startswith('Arm__') and key[1] in ('translation','rotation')
            assert np.array_equal(after.tracks[key][edges],orig.tracks[key][edges])
            changes+=1
    assert changes==meta['tracks_changed']
    base={x['plate']:x for x in read(old/'mounts.json')}
    updated={x['plate']:x for x in read(src/'mounts.json')}
    assert base.keys()==updated.keys()
    peak=0.
    worst=None
    floor=1.e3
    reach=0.
    for name,obj in after.nodes.items():
        if not name.startswith('Arm__'):continue
        pos=after.pos(name)[:103]
        verts=after.vertices(name)
        z=axes(after.rot(name)[:103])[2]
        r=np.hypot(verts[:,0],verts[:,1]).max()
        # A local cylinder encloses each rigid part, even at a slanted pose.
        low=np.minimum(verts[:,2].min()*z[:,2],verts[:,2].max()*z[:,2])-r*np.hypot(z[:,0],z[:,1])
        floor=min(floor,float((pos[:,2]+low).min()))
        reach=max(reach,float(np.hypot(pos[:,0],pos[:,1]).max()+norm(verts).max()))
        if name.endswith('__SocketA'):
            ang=np.degrees(np.arccos(np.clip((z[1:]*z[:-1]).sum(-1),-1,1)))
            if ang.max()>peak:
                peak=float(ang.max())
                worst=[name,int(ang.argmax()+1)]
    error=0.
    for name,row in updated.items():
        p,q=np.array(row['points']),np.array(base[name]['points'])
        assert np.array_equal(p[:,[0,-1]],q[:,[0,-1]]) and np.array_equal(p[[0,-1]],q[[0,-1]])
        assert row['root']==base[name]['root'] and row['faces']==base[name]['faces']
        for j in range(p.shape[1]-1):
            root='Arm__'+name[7:]+'__'+str(j)+'__'
            left,right=(p[:,1],p[:,2*j]) if p.shape[1]==3 else (p[:,0],p[:,1])
            for key,expected in [('SocketA',left),('SocketB',right)]:
                error=max(error,float(norm(after.pos(root+key)[:103]-expected).max()))
    assert error<.0003 and abs(peak-meta['peak_axis_deg'])<.001
    assert not meta['audit']['crossings'] and meta['audit']['frame_count']==103
    arms=normal_arms(v)
    skin=read(here/'skin.json')[k]
    armed=W/'72TS-BodyDock-r12b'/k/f'72TS{k}-Armored-WIP.vrm'
    assert sha(armed)==skin['checks']['vrm']['sha']
    bound=decode(Model(armed),True)
    join=max(float(norm(bound[ma][-len(t):]-t).max()) for ma,t in arms.items())
    assert join<.0003
    t=read(here/'motion.json')[k]['transfer']
    margin=t['displacement']-t['bounds']['max_relative']-reach
    assert margin>0 and floor+t['stopped_center'][2]-174.7>0
    if k=='4030':
        detail=elbow_check.test(src/'mounts.json')
        assert min(e['minimum'] for e in detail['elbows'].values())>0
    else:
        detail=wheel_sweep.check(src/'mounts.json')
        assert not any(part['candidates'] for wheel in detail['wheels'].values() for part in wheel.values())
    return dict(glb=meta['motion'],vrm=meta['vrm'],ball=meta['ball'],source=meta['source'],arms=meta['rigidSupports'],
                previous_contacts=detail,
                changed_tracks=changes,changed_plates=len(meta['changed']),prior_deg=meta['peak_before_deg'],
                peak_deg=peak,worst=worst,endpoint_error_mm=error,join_vertices_mm=join,
                arm_h_margin_mm=margin,arm_floor_bound_mm=floor+t['stopped_center'][2]-174.7,
                min_overlap_mm=meta['min_overlap_mm'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--model',nargs='+',default=['4030','4052'])
    print(json.dumps({k:run(k) for k in p.parse_args().model},indent=2))
