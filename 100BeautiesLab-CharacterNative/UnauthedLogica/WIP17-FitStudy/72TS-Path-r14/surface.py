"""Independent surface comparison. Reuse prior measurements only on verified geometry."""
from handover import check
from dial import W,HERE,h,normal,match
import json

for k in ('4030','4052'):
    check(k)
    info,reference=normal(k)
    meta=h.read(W/'72TS-Serial-r14'/k/'support.json')
    assert info['old']['sha']==meta['source'] and info['motion']['sha']==meta['motion']
    assert meta['vrm']==info['vrm']['sha'] and meta['ball']==info['ball']
    assert not meta['dial_audit']['crossings'] and not meta['unchanged_arm_audit']['crossings']
    report=dict(serial=info,support=h.sha(W/'72TS-Serial-r14'/k/'support.json'))
    for version,kind in [('72TS-BodyDock-r12b','Arms'),('72TS-BodyDock-Lite-r12','Lite')]:
        base=W/version/k
        audit,=(W/'72TS-Path-r12'/kind).glob(k+'-????????.json')
        previous=h.read(audit)
        glb=match(base/'dock.glb',reference)
        vrm=match(base/f'72TS{k}-Armored-WIP.vrm',reference)
        assert glb['sha']==previous['glb'] and vrm['sha']==previous['vrm']['sha']
        if kind=='Lite':
            assert previous['smooth']['motion']==meta['source']
            assert previous['full']==report['Arms']['glb']['sha']
            # Only the dial moves differently. Carry its maximum surface shift
            # into whole-model floor and axial separation bounds.
            baseline=previous['smooth']['deploy']
            shift=info['motion']['symmetry']['error_mm']
            report['bounds_mm']=dict(H=baseline['H_axis_gap']-shift,
                  floor_abs=max(map(abs,baseline['floor']))+shift,
                  standing=baseline['standing'],arm_floor=baseline['arm_floor'])
        report[kind]=dict(glb=glb,vrm=vrm,baseline=audit.name,baseline_sha=h.sha(audit),
                          roll_clearance=previous['roll']['min_R175'],
                          supported=previous['support']['on_floor_with_lock'])
    print(k,report['bounds_mm'])
    data=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    file=HERE/(k+'-surface.json')
    if not file.exists():
        with file.open('xb') as out:out.write(data)
    assert file.read_bytes()==data
