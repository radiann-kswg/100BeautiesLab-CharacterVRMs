"""H4052 r08. Use the actual carrier mesh, keys and relative lift plane."""
from pathlib import Path
import csv
import io
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
import check as c

OLD = W/'72TS-Check-Detail-r07/4052/72TS4052-H-Detail-r07.glb'
NEW = HERE/'72TS4052-H-Detail-r08.glb'
SOLES = [f'Wheel{i}__sole8__3' for i in range(4)]
FEET = [f'Landing__{i}__foot' for i in range(4)]
CONTACT = .0001


def compare(old,g):
    meta = c.read(HERE/'carrier.json')
    base = c.read(HERE.parent/'results.json')['units']['4052']
    assert old.sha == base['comparison']['target'] and g.sha == meta['sha']
    assert g.root['extras']['normal'] == meta['core']
    assert g.root['extras']['carrier'] == meta['h'] == base['comparison']['source']
    assert old.parts == g.parts and old.hw == g.hw and old.track.keys() == g.track.keys()
    assert len(g.parts)==991 and len(g.hw)==35
    for name in [c.CORE]+g.hw+g.parts:
        assert old.node[name] == g.node[name],name
        if name!=c.CORE:
            assert np.array_equal(old.tri[name],g.tri[name]),name
    assert all(g.root[p]==old.root[p] for p in ('rotation','translation','children'))
    assert np.allclose(c.rotation(g.sample(c.CORE,[0],'rotation')[0]),np.eye(3))
    expected = {f'Wheel{i}__{part}{d}__{j}' for i in range(4) for d in range(16)
                for part,j in [('tread',4)]+[('sole',q) for q in range(4)]}
    changed = set()
    for key,(t,x) in g.track.items():
        before,y = old.track[key]
        assert np.array_equal(before,t)
        if np.array_equal(x,y):
            continue
        name,prop = key
        assert name in expected and prop=='translation' and name in g.parts
        assert np.array_equal(x[[0,-1]],y[[0,-1]]) and np.linalg.norm(x-y,axis=1).max()*1000 < .0301
        changed.add(name)
    assert changed == expected
    return dict(r07=old.sha,r08=g.sha,core=meta['core'],unchanged_triangles=sum(map(len,g.tri.values())),
                changed_translations=len(changed),unchanged_tracks=len(g.track)-len(changed))


def measure(g,t):
    # All nine contact candidates have constant orientations. Work in lift coordinates.
    top = c.face_rect(g.tri[c.LIFT])[1][2]
    dz = 1000*(g.sample(c.CORE,t)[:,2]-g.sample(c.LIFT,t)[:,2])-top
    gaps,flat = [],{}
    for n in SOLES+FEET+[c.PAD]:
        rot = c.rotation(g.sample(n,t,'rotation'))
        assert np.allclose(rot,rot[0],atol=1e-9,rtol=0.)
        faces = g.tri[n]@rot[0].T
        offset = g.sample(n,t)[:,2]*1000+dz
        height = faces[:,:,2].min()+offset
        gaps.append(height)
        if n in SOLES:
            z = faces[:,:,2]+offset[np.searchsorted(t,12.5,side='right')-1]
            foot = faces[np.max(abs(z),axis=1)<CONTACT]
            flat[n] = float(abs(np.cross(foot[:,1]-foot[:,0],foot[:,2]-foot[:,0])[:,2]).sum()/2)
    return np.column_stack(gaps),flat


def periods(t,mask):
    # STEP right-continuous timestamps; t[-1] is the end of the stationary segment.
    edges = np.flatnonzero(np.diff(np.r_[False,mask[:-1],False].astype(int)))
    return t[edges].reshape(-1,2).tolist()


def handover(old,g,t):
    prev,_ = measure(old,t)
    h,areas = measure(g,t)
    wheel,foot = abs(h[:,:4])<CONTACT,abs(h[:,4:8])<CONTACT
    assert np.all(wheel==wheel[:,:1]) and np.all(foot==foot[:,:1])
    wheels,feet = wheel[:,0],foot[:,0]
    assert h.min()>-CONTACT and abs(h[:,8]).max()<CONTACT
    assert min(areas.values())>100 and np.allclose(h[:,4:],prev[:,4:],atol=1.e-10)
    # Compute coverage across both handovers, including the first STEP after each change.
    a,b = np.flatnonzero(feet)[[0,-1]]
    coverage = feet|wheels
    assert coverage[a:b+1].all() and len(periods(t,wheels))==1
    overlaps = periods(t,wheels&feet)
    assert len(overlaps)==2 and min(y-x for x,y in overlaps)>0
    mid = int(np.searchsorted(t,12.5,side='right')-1)
    assert not feet[mid] and wheels[mid] and np.max(abs(prev[mid,:4]-.03))<CONTACT
    assert not np.any(abs(prev[:,:4])<CONTACT)
    reference = np.loadtxt(W/'72TS-Normal-Detail-r08/4052/ground.csv',delimiter=',',skiprows=1)
    assert reference.shape==(len(t),10) and abs(reference[:,0]+8.25-t).max()<2.e-6
    # The single named sole is the lowest part only in the extended state.
    assert np.array_equal(abs(reference[:,1:5])<CONTACT,wheel)
    assert np.array_equal(abs(reference[:,5:9])<CONTACT,foot)
    s = io.StringIO()
    w = csv.writer(s,lineterminator='\n')
    w.writerow(['t_s','frame_24fps']+[n+'_mm' for n in SOLES+FEET+[c.PAD]]+['four_wheels','four_feet'])
    for ts,row,wh,ft in zip(t,h,wheels,feet):
        w.writerow([f'{ts:.10f}',f'{24*ts:.8f}',*[f'{z:.10f}' for z in row],int(wh),int(ft)])
    return dict(tolerance_mm=CONTACT,r07_midpoint_mm=prev[mid,:4].tolist(),r08_midpoint_mm=h[mid,:4].tolist(),
                per_wheel_area_mm2=areas,all_wheels_s=periods(t,wheels),all_feet_s=periods(t,feet),
                overlap_s=overlaps,only_pad_r07_s=periods(t,~feet),
                only_pad_r08_s=periods(t,~coverage),max_abs_wheel_contact_mm=float(abs(h[wheels,:4]).max()),
                peak_abs_pad_mm=float(abs(h[:,8]).max()),checked_against_normal_keys=len(t)),s.getvalue()


def run():
    import bpy
    import transfer_gpu
    assert '5060 Ti' in transfer_gpu.dev
    old,g = c.Clip(OLD),c.Clip(NEW)
    delta = compare(old,g)
    clock,pos,mat = c.carrier(g)
    t,pose,stats,closed,body = c.bounds(g,np.eye(3))
    flight = c.closed_path(g,clock,pos,mat,closed,body['radius_mm'])
    seat = c.support(g,pos,closed)
    stop = c.station(g,pos,mat,t,pose,stats)
    detail,table = handover(old,g,t)
    contacts = stop['contact_times_s']
    assert set(contacts)==set(SOLES+FEET+[c.PAD])
    assert all(contacts[n]==detail['all_wheels_s'] for n in SOLES)
    assert all(contacts[n]==detail['all_feet_s'] for n in FEET)
    result = dict(gpu=transfer_gpu.dev,blender=bpy.app.version_string,tolerance_mm=c.EPS,comparison=delta,
                  payload=body,transfer=flight,support=seat,station=stop,handover=detail)
    for name,text in [('contact.csv',table),('results.json',json.dumps(result,indent=2,allow_nan=False)+'\n')]:
        path = HERE/name
        if not path.exists():
            with path.open('xb') as f:
                f.write(text.encode())
        assert path.read_bytes()==text.encode()
    print(delta,detail,'4052 H r08 complete',flush=True)


if __name__=='__main__':
    run()
