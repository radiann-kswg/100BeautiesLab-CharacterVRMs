"""Read back the 25 s H clip; test swept paths and all recorded load transfers."""
from pathlib import Path
import csv
import io
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE.parent))
import check as c

FEET = [f'Landing__{i}__foot' for i in range(4)]
TOL = .0001  # mm for supporting surfaces, separate from the 0.001 mm sweep threshold
OLD = {'4030': W/'72TS-Check-Detail-r07/4030/72TS4030-H-Detail-r07.glb',
       '4060': W/'72TS4060-Pivot-r07/72TS4060-H-Pivot-r07.glb'}


def compare(k,old,g):
    meta = c.read(HERE/k/'carrier.json')
    base = c.read(HERE.parent/'results.json')['units'][k]
    assert old.sha==base['comparison']['target'] and g.sha==meta['sha']
    assert g.root['extras']['normal']==meta['core']
    assert g.root['extras']['carrier']==meta['h']==base['comparison']['source']
    assert g.hw==old.hw and set(g.parts)>=set(old.parts)
    assert all(g.root[p]==old.root[p] for p in ('rotation','translation'))
    for name in g.hw+[c.CORE]:
        assert all(g.node[name].get(p)==old.node[name].get(p) for p in ('translation','rotation'))
        if name!=c.CORE:
            assert np.array_equal(g.tri[name],old.tri[name])
    assert g.track.keys()>=old.track.keys()
    changed = []
    for key,(t,x) in old.track.items():
        nt,y = g.track[key]
        assert np.array_equal(nt,t)
        if not np.array_equal(y,x):
            assert key[0] in g.parts
            changed.append(key)
    assert sum(k[0] not in g.parts for k in g.track)==10
    delta = [n for n in old.parts if not np.array_equal(old.tri[n],g.tri[n])]
    yaw = c.rotation(g.sample(c.CORE,[0.],'rotation')[0])
    assert (c.CORE,'rotation') not in g.track and np.allclose(yaw[2],[0,0,1])
    assert abs(np.degrees(np.arctan2(yaw[1,0],yaw[0,0]))-meta['yaw_deg'])<1.e-7
    assert meta['yaw_deg']==(0 if k=='4030' else -15.5)
    if k=='4030':
        assert not changed and len(g.track)==len(old.track) and len(delta)==228
    assert sum(map(len,g.tri.values()))==meta['triangles']
    return yaw,dict(r07=old.sha,r08=g.sha,normal=meta['core'],yaw_deg=meta['yaw_deg'],
                    hardware_triangles_equal=sum(len(g.tri[n]) for n in g.hw),linear_tracks_equal=10,
                    changed_local_meshes=len(delta),extra_parts=len(g.parts)-len(old.parts),
                    changed_tracks=len(changed),extra_tracks=len(g.track)-len(old.track))


def intervals(t,mask):
    cuts = np.flatnonzero(np.diff(np.r_[False,mask[:-1],False].astype(int)))
    return t[cuts].reshape(-1,2).tolist()


def measure(g,names,t):
    # Rigid carrier yaw does not affect Z. The lift has a horizontal, rectangular top.
    top = c.face_rect(g.tri[c.LIFT])[1][2]
    offset = 1000*(g.sample(c.CORE,t)[:,2]-g.sample(c.LIFT,t)[:,2])-top
    mid = np.searchsorted(t,12.5,side='right')-1
    area, gap = {}, []
    for n in names:
        z = c.rotation(g.sample(n,t,'rotation'))[:,2]
        height = g.sample(n,t)[:,2]*1000+offset
        v = g.tri[n].reshape(-1,3)
        gap.append((z@v.T).min(1)+height)
        flat = np.abs((v@z[mid]+height[mid]).reshape(-1,3)).max(1)<TOL
        a,b,d = g.tri[n][flat].transpose(1,0,2)
        area[n] = float(abs(np.cross(b-a,d-a)@z[mid]).sum()/2)
    return np.column_stack(gap),area


def handover(k,old,g,t,stop):
    if k=='4030':
        main = [f'X{i}__toe{s}-0' for i in range(4) for s in (-1,1)]
        groups = [main[2*i:2*i+2] for i in range(4)]
    else:
        main = ['Original__Shoe']+[f'Original__Shoe.{i:03d}' for i in range(1,30)]
        groups = [main[:15],main[15:]]
    names = main+FEET+[c.PAD]
    gaps,areas = measure(g,names,t)
    prev,prev_area = measure(old,names,t)
    on = abs(gaps)<TOL
    m = len(main)
    assert gaps.min()>-TOL and on[:,-1].all()
    assert np.all(on[:,m:m+4]==on[:,m:m+1])
    feet = on[:,m]
    active = np.column_stack([on[:,[main.index(n) for n in group]].sum(1) for group in groups])
    supported = np.all(active>0,axis=1)
    mid = np.searchsorted(t,12.5,side='right')-1
    assert not feet[mid] and supported[mid]
    assert not np.any((active>0) != supported[:,None])
    a,b = np.flatnonzero(feet)[[0,-1]]
    assert (feet|supported)[a:b+1].all() and len(intervals(t,supported))==1
    shared = intervals(t,supported&feet)
    assert len(shared)==2 and all(x<y for x,y in shared)
    contacts = stop['contact_times_s']
    assert set(contacts)=={n for i,n in enumerate(names) if on[:,i].any()},set(contacts)-set(names)
    for i,n in enumerate(names):
        assert contacts.get(n,[])==intervals(t,on[:,i]),n
    if k=='4030':
        assert np.all(on[:,:m]==supported[:,None])
        assert np.max(abs(gaps-prev))<TOL
    else:
        # The eight end shoes rise around the ends of the two tracks.
        # Compare each individual bottom to the normal team's independently decoded VRM.
        model = c.read(W/'72TS-Normal-Detail-r08/4060/checks.json')
        assert model['readback']['shell']==g.root['extras']['normal']
        ground = model['track']['lowest_mm']
        nominal = np.array([ground[str(55+i)] for i in range(m)])
        assert max(abs(nominal-gaps[mid,:m]))<TOL
        assert np.array_equal(active[mid],[11,11]) and model['track']['ground_shoes']==22
        assert np.all(active[supported]>=11)
    resting = {n:areas[n] for i,n in enumerate(main) if on[mid,i]}
    assert min(resting.values())>0
    report = dict(tolerance_mm=TOL,all_groups_s=intervals(t,supported),feet_s=intervals(t,feet),
                  overlap_s=shared,only_pad_s=intervals(t,~(feet|supported)),
                  r07_count_at_12_5s=int((abs(prev[mid,:m])<TOL).sum()),
                  count_at_12_5s=len(resting),by_group_at_12_5s=active[mid].tolist(),
                  r07_total_flat_mm2=sum(prev_area[n] for n in main),total_flat_mm2=sum(resting.values()),
                  projected_flat_mm2=resting,noncontact_midpoint_mm={
                      n:float(gaps[mid,i]) for i,n in enumerate(main) if not on[mid,i]},
                  max_abs_main_contact_mm=float(abs(gaps[:,:m][on[:,:m]]).max()),
                  max_abs_pad_mm=float(abs(gaps[:,-1]).max()))
    out = io.StringIO()
    w = csv.writer(out,lineterminator='\n')
    w.writerow(['seconds','frame_24fps','feet_count','main_count']+[n+'_mm' for n in names])
    for i,sec in enumerate(t):
        w.writerow([f'{sec:.10f}',f'{24*sec:.8f}',int(feet[i])*4,int(active[i].sum()),
                    *[f'{h:.10f}' for h in gaps[i]]])
    print('support',k,shared,len(resting),report['max_abs_main_contact_mm'],flush=True)
    return report,out.getvalue()


def run(k):
    import bpy
    import transfer_gpu
    assert '5060 Ti' in transfer_gpu.dev
    folder = HERE/k
    g = c.Clip(folder/f'72TS{k}-H-Detail-r08.glb')
    old = c.Clip(OLD[k])
    yaw,comparison = compare(k,old,g)
    print(comparison,flush=True)
    clock,pos,mat = c.carrier(g)
    t,pose,stats,closed,body = c.bounds(g,yaw)
    flight = c.closed_path(g,clock,pos,mat,closed,body['radius_mm'])
    seat = c.support(g,pos,closed)
    stop = c.station(g,pos,mat,t,pose,stats)
    detail,table = handover(k,old,g,t,stop)
    result = dict(unit=k,gpu=transfer_gpu.dev,blender=bpy.app.version_string,tolerance_mm=c.EPS,
                  comparison=comparison,payload=body,transfer=flight,support=seat,station=stop,handover=detail)
    for filename,text in [('contact.csv',table),('results.json',json.dumps(result,indent=2,allow_nan=False)+'\n')]:
        path = folder/filename
        if not path.exists():
            with path.open('xb') as f:
                f.write(text.encode())
        assert path.read_bytes()==text.encode()
    print('H r08 complete',k,flush=True)


if __name__=='__main__':
    run(sys.argv[sys.argv.index('--')+1])
