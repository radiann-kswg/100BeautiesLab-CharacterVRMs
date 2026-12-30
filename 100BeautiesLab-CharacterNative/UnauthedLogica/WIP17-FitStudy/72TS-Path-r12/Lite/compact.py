"""Verify the reduced transport mesh independently against the full r12 deployment."""
from pathlib import Path
import sys,json,io,csv
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Arms'))
from arms import W,h,c,gpu,read,deploy,transfer,skin,PIN,CORE
from closed import image_sha


def body(d,ball):
    g,b=h.unpack(ball)
    ref,raw=h.unpack(W/'72TS-ArmorCore-r12'/d.k/'ball.glb')
    assert g['nodes']==ref['nodes'] and g['materials']==ref['materials']
    assert image_sha(g,b,16)==image_sha(ref,raw,16)==image_sha(d.g,d.b,16)
    matrices=h.world(g)
    groups={}
    arm_count=arm_faces=drops=0
    radius=0.
    for i,n in enumerate(g['nodes']):
        if 'mesh' not in n:continue
        arm=n['name'].startswith('Arm__')
        arm_count+=int(arm)
        m=h.C@matrices[i,:3]
        for v,f,p in h.mesh(g,b,n):
            local=(v.astype(float)@m[:,:3].T+m[:,3])-[0,0,.1747]
            mask=h.collapsed(local.astype('f'),f)
            drops+=int(mask.sum())
            if arm:
                arm_faces+=len(f)
                radius=max(radius,float(np.linalg.norm(local,axis=1).max()*1000))
                assert not mask.any()
            groups.setdefault(p['material'],[]).append(local[f[~mask]]*1000)
    maximum=0.
    for v,f,p in h.mesh(d.g,d.b,d.g['nodes'][h.names(d.g)[CORE]]):
        expected=np.vstack(groups.pop(p['material']))
        actual=v[f].astype(float)*1000
        assert expected.shape==actual.shape
        maximum=max(maximum,float(abs(expected-actual).max()))
    assert not groups and maximum<.001
    assert arm_count==(511 if d.k=='4030' else 534)
    return dict(arm_nodes=arm_count,arm_faces=arm_faces,radius=radius,collapsed=drops,
                max_component_mm=maximum,serial=image_sha(g,b,16))


def check(k,root):
    folder=root/k
    path=folder/'dock.glb'
    vrm=folder/f'72TS{k}-Armored-WIP.vrm'
    src=W/'72TS-ArmorCore-r12'/k/'CoreDeploy.glb'
    normal=W/'72TS-NormalVRM-r12'/k/f'72TS{k}-Normal-r12-WIP.vrm'
    ball=W/'72TS-ClosedLite-r12'/k/'ball.glb'
    study=h.read(ball.with_name('study.json'))
    assert h.sha(src)==PIN[k][0] and study['input']==PIN[k][1]
    assert h.sha(ball)==study['ball']
    d=read(k,path)
    reduced=body(d,ball)
    mask=c.verify_vrm(d,vrm)
    mask.update(skin(d,vrm))
    assert len(d.tri[CORE])==mask['core_faces']+mask['rounded_faces']
    hit,z=c.ground(d)
    gap,mins,owners=c.separation(d)
    actual,table=deploy(d,src,gap['extent'])
    target=W/'72TS-Smooth-r13'/k
    smooth=target/'CoreDeploy.glb'
    normal13=target/f'72TS{k}-Normal-r13-WIP.vrm'
    meta=h.read(target/'support.json')
    assert meta['source']==h.sha(src) and meta['ball']==PIN[k][1]
    assert meta['motion']==h.sha(smooth) and meta['vrm']==h.sha(normal13)
    assert not meta['audit']['crossings']
    origin=h.paths(*h.unpack(src))
    updated=h.paths(*h.unpack(smooth))
    final=h.paths(*h.unpack(normal13))
    assert set(origin)==set(updated)==set(final)
    changed=0
    for key,(t,val,mode) in updated.items():
        tm,x,m=origin[key]
        assert mode==m=='STEP' and np.array_equal(t,tm)
        assert all(np.array_equal(a,b) for a,b in zip(updated[key],final[key])),key
        if not np.array_equal(val,x):
            assert key[0].startswith('Arm__') and np.array_equal(val[[0,-1]],x[[0,-1]]),key
            changed+=1
    assert changed==meta['tracks_changed']
    adjusted,table13=deploy(d,smooth,gap['extent'])
    for name in ['standing','all_four_steps','floor','arm_count']:
        assert actual[name]==adjusted[name],name
    carried=transfer(d,z,max(actual['arm_radius'],reduced['radius'])+.001)
    assert all(x['continuous_lower']>-.001 and x['continuous_upper']<.001 for x in d.roll.values())
    base_report,=(HERE.parent/'Arms').glob(k+'-????????.json')
    previous=json.loads(base_report.read_bytes())
    assert previous['normal']['sha']==h.sha(src) and previous['normal_vrm']==h.sha(normal)
    assert actual==previous['deploy'] and hit==previous['ground']
    assert abs(gap['min_R175']-previous['roll']['min_R175'])<.001
    assert previous['support']['lock']==carried['lock']
    full=previous['vrm']['core_faces']
    total=sum(map(len,d.tri.values()))
    report=dict(glb=d.sha,vrm=mask,normal=h.sha(src),normal_vrm=h.sha(normal),ball=h.sha(ball),
        smooth=dict(motion=meta['motion'],vrm=meta['vrm'],changed=changed,deploy=adjusted,audit=meta['audit']),
        device=gpu.dev,full=previous['glb'],mesh=reduced,glb_total=total,glb_core=len(d.tri[CORE]),
        vrm_total=h.count(h.unpack(vrm)[0]),vrm_saved=full-mask['core_faces'],
        support=carried,ground=hit,continuous=d.roll,roll=gap,deploy=actual,
        endpoints=d.center[[0,266,300,334,600]].tolist(),return_error=float(abs(d.center-d.center[::-1]).max()))
    prefix=k+'-'+d.sha[:8]
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['frame','X','Y','Z','floor','segment_gap','closest'])
    for i in range(601):
        j=min(i,599-i)-266
        w.writerow([i,*d.center[i],z[i],*([mins[j]-175,owners[j]] if 0<=j<30 else ['',''])])
    for suffix,data in [('-deploy.csv',table),('-r13.csv',table13),('-transfer.csv',out.getvalue()),
                        ('-control.csv',c.timeline(k,d.center[300])),
                        ('.json',json.dumps(report,indent=2,allow_nan=False)+'\n')]:
        c.save(HERE/(prefix+suffix),data)
    print(k,d.sha,actual,mask,total,report['vrm_total'],flush=True)


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root,*units=sys.argv[sys.argv.index('--')+1:]
    for k in units:check(k,Path(root))
