"""Independent float64 spot checks and analytical interface dimensions on H r07."""
import json
import numpy as np
from check import HERE, Clip, CORE, TRAY, BRIDGE, LIFT, EPS, read, carrier, rotation


def measure(k, report):
    file = (HERE.parent/'72TS4060-Pivot-r07'/'72TS4060-H-Pivot-r07.glb' if k == '4060'
            else HERE.parent/'72TS-Check-Detail-r07'/k/f'72TS{k}-H-Detail-r07.glb')
    g = Clip(file)
    assert g.sha == report['comparison']['target']
    t,p,R = carrier(g)
    limits = {}
    for name in g.hw:
        if '_Door_' in name: continue
        lo,hi = g.tri[name].min((0,1)),g.tri[name].max((0,1))
        limits[name] = np.stack([lo+p[name],hi+p[name]],axis=1)

    # All these quantities are affine or minima of affine functions per knot interval.
    def gap(a,b,axis):
        return (limits[b][:,0,axis]-limits[a][:,1,axis]).min()
    base,mid,top,plate = ['Study__'+s for s in ('Base','Middle','Top','Plate')]
    rails = [base,mid,top,plate,TRAY]
    a = dict(pocket_side_mm=min(min(gap('Pocket__Left',n,0),gap(n,'Pocket__Right',0)) for n in rails),
             pocket_front_mm=min(gap('Pocket__Front',n,1) for n in rails),
             top_to_stand_mm=gap(top,'Study__Stand',1),
             plate_to_bridge_Z_mm=gap(plate,BRIDGE,2),
             bridge_to_lift_Y_mm=gap(BRIDGE,LIFT,1))
    for n in rails:
        assert abs(p[n][:,[0,2]]).max()<EPS
    touch = [('Pocket__Lower',base), *zip(rails,rails[1:]), ('Study__Stand',BRIDGE)]
    a['adjacent_Z_error_mm'] = max(abs(gap(i,j,2)) for i,j in touch)
    a['guide_Y_error_mm'] = max(abs(gap('Study__Guide'+s,LIFT,1)) for s in ('L','R'))
    a['rail_lap_Y_mm'] = min((np.minimum(limits[i][:,1,1],limits[j][:,1,1])
                              -np.maximum(limits[i][:,0,1],limits[j][:,0,1])).min()
                             for i,j in [(base,mid),(mid,top)])
    assert a['adjacent_Z_error_mm']<EPS and a['guide_Y_error_mm']<EPS and a['rail_lap_Y_mm']>45.99
    assert min(a[x] for x in a if 'error' not in x)>0

    # For a rotating door, bound the excursion of every point from its endpoint chord.
    # Use the eight box corners; their convex hull contains all triangles.
    intervals = []
    for name in g.hw:
        if '_Door_' not in name: continue
        lo,hi = g.tri[name].min((0,1)),g.tri[name].max((0,1))
        corners = np.stack(np.meshgrid(*zip(lo,hi)),axis=-1).reshape(-1,3)
        world = corners@R[name].transpose(0,2,1)+p[name][:,None]
        rot = R[name][1:]@R[name][:-1].transpose(0,2,1)
        angle = np.arccos(np.clip((rot.trace(axis1=1,axis2=2)-1)*.5,-1,1))
        err = angle**2*np.linalg.norm(corners,axis=1).max()/8
        moving = np.abs(np.diff(p[TRAY][:,1]))>1.e-8
        ranges = np.flatnonzero(moving & (angle>1.e-7))
        intervals.append(ranges.tolist())
        for n in rails:
            # Keep sign fixed across an interval, even if the boxes switch sides.
            sep = np.hstack([world.min(1)-limits[n][:,1],limits[n][:,0]-world.max(1)])
            d = np.minimum(sep[:-1],sep[1:]).max(1)-err
            assert d.min()>0,(name,n,d.min())
            a['door_to_stack_lower_mm'] = min(a.get('door_to_stack_lower_mm',np.inf),d.min())
    assert len(intervals)==2 and intervals[0]==intervals[1]
    a['door_and_tray_moving_frames'] = np.rint(24*t[intervals[0]]).astype(int).tolist()

    def at(name,secs):
        m = rotation(g.sample(name,secs,'rotation'))
        local = g.tri[name].reshape(-1,3)@m.transpose(0,2,1)+1000*g.sample(name,secs)[:,None]
        return local@rotation(g.sample(CORE,secs,'rotation')).transpose(0,2,1)
    if k=='4052':
        times = [12.5]
        lift = limits[LIFT][104,1,2]-p[CORE][104,2]
        a['midpoint_wheel_Z_above_lift_mm'] = {
            f'Wheel{i}__sole8__3': at(f'Wheel{i}__sole8__3',times)[0,:,2].min()-lift for i in range(4)}
        a['midpoint_hub_Z_above_lift_mm'] = [
            float(g.sample(f'Wheel{i}__tyre',times)[0,2]*1000-lift) for i in range(4)]
        assert max(abs(z-.03) for z in a['midpoint_wheel_Z_above_lift_mm'].values())<EPS
        assert max(abs(z-69) for z in a['midpoint_hub_Z_above_lift_mm'])<EPS
    if k=='4060':
        # Optional pure yaw about the seat after the 412 mm stroke. A sphere around
        # the moving wall centre gives conservative XY limits over the whole arc.
        root = rotation(g.sample(CORE,[0.],'rotation'))[0]
        shell = 'Shell__-1'
        axis = root@rotation(g.sample(shell,[0.],'rotation'))[0,:,1]
        seat = -455*axis
        wall = g.tri[shell].reshape(-1,3)
        radius = np.linalg.norm(wall-[0,0,174.7],axis=1).max()
        # Normal turns from 49 to 4 degrees, so cos rises and sin falls.
        start = np.degrees(np.arctan2(axis[1],axis[0]))
        assert abs(start-49)<EPS
        direction = np.deg2rad([start,start-45])
        centres = seat[:2]+43*np.column_stack([np.cos(direction),np.sin(direction)])
        deck = limits[LIFT][104,:,:2]-p[CORE][104,:2]
        a['ideal_pivot_arc_edge_lower_mm'] = float(min((centres.min(0)-radius-deck[0]).min(),
                                                         (deck[1]-centres.max(0)-radius).min()))
        assert a['ideal_pivot_arc_edge_lower_mm']>3.9
    return a


if __name__=='__main__':
    rows = read(HERE/'results.json')['units']
    out = {k:measure(k,r) for k,r in rows.items()}
    raw = json.dumps(out,indent=2,allow_nan=False)+'\n'
    print(raw)
    dest = HERE/'interfaces.json'
    if dest.exists():
        assert dest.read_bytes()==raw.encode()
    else:
        with dest.open('xb') as stream:
            stream.write(raw.encode())
