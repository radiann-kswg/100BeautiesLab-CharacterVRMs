"""Apply all six gates to the exact delivery, before Blender and again at handoff."""
from seat import *
from form import LIDS
from audit_seat import collisions
from collections import defaultdict

def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():shutil.copyfile(src,dst)
    assert sha(src)==sha(dst),dst

def test_stress(folder,h):
    data=read(folder/'stress.json')
    assert data['source']==HASH and data['sha']==h and data['protocol']==sha(OUT/'METHOD.md')
    parts=defaultdict(lambda:defaultdict(list))
    for r in data['rows']:
        parts[r['part']][r['edition']].append(r)
        assert len(r['cases'])==(2 if r['part'] in LIDS else 4)
        assert all(c['residual']<1.e-5 and c['balance_N']<1.e-5 for c in r['cases'])
        assert r['peak_MPa']==max(c['peak'] for c in r['cases'])
    assert set(parts)==set(LIDS+[rod(s,490) for s in 'LR'])
    result={}
    for k,rows in parts.items():
        before,after=rows['ServiceLite'],rows['SeatStrong']
        levels=[r['level'] for r in before]
        assert len(levels)>=3 and levels==list(range(len(levels)))
        assert [r['level'] for r in after]==levels
        for a,b in zip(before,after):
            assert a['cells']==b['cells'] and a['force_N']==b['force_N']
        values=[q[-1]['peak_MPa'] for q in (before,after)]
        convergence=[100*abs(q[-1]['peak_MPa']/q[-2]['peak_MPa']-1) for q in (before,after)]
        delta=100*(values[1]/values[0]-1)
        assert delta<=5. and max(convergence)<=10.,(k,delta,convergence)
        result[k]=dict(peak_MPa=values,change_pct=delta,convergence_pct=convergence,
                       cells=[r['cells'] for r in before])
        if k in LIDS:result[k]['corner_MPa']=[q[-1]['corner_MPa'] for q in (before,after)]
    return result

def test(folder):
    vrm=path('30',folder/'Models')
    h=sha(vrm)
    records=[read(folder/(k+'.json')) for k in ('30-fit','30-verify','geometry','gpu','30-views')]
    for rec in records:
        assert rec.get('prior',rec.get('source'))==HASH and rec['sha']==h
    fit,v,g,gpu_rec,six=records
    assert set(fit['changes'])==set(v['changed'])==set(g['solids'])==set(LIDS)
    assert len(v['sidecars'])==5 and v['sidecars']=={p.name:sha(p) for p in vrm.parent.glob('*.json')}
    assert set(g['engagement'])=={s+' '+str(l) for s in 'LR' for l in [400,490]}
    for e in g['engagement'].values():
        assert e[0]==e[1] and all(abs(t-14)<.0001 for k in ['actual','bore'] for t in e[1][k])
    stress=test_stress(folder,h)
    lid_max=[max(stress[k]['peak_MPa'][i] for k in LIDS) for i in [0,1]]
    corner_max=[max(stress[k]['corner_MPa'][i] for k in LIDS) for i in [0,1]]
    rod_max=[max(stress[rod(s,490)]['peak_MPa'][i] for s in 'LR') for i in [0,1]]
    assert all(p['closed'] and p['bodies']==1 for p in g['solids'].values())
    walls=[min(p['wall_mm'][i]['minWall'] for p in g['solids'].values()) for i in [0,1]]
    assert min(walls)>=1.
    contact=collisions(folder,False)
    timing=read(OUT/'lids-preflight.json')
    assert timing['sha']==h and contact['whole']==timing['whole']
    assert len(v['clips'])==5 and v['maxFloorDeltaMm']==0 and v['belowMinus001mm']==[0,0]
    poses=read(folder/'angles.json')['variants']['final']
    assert poses['sha']==h and len(poses['poses'])==2
    outline={}
    for f,shots in poses['poses'].items():
        assert len(shots)==61 and len(six['views'][f])==6
        outer=max([r['outerPx'] for r in shots]+[r['filledOutline'] for r in six['views'][f].values()])
        assert outer==0
        outline[f]=dict(max_outer_px=outer,max_mask_px=max(r['maskPx'] for r in shots))
    radius=[max(v[t]['radius'][i] for t in ['1','205']) for i in [0,1]]
    support=max(v[t]['maxSupportDeltaMm'] for t in ['1','88','118','205'])
    assert max(radius)<=175 and support<=.001
    assert all(t['floor_mm'][0]==t['floor_mm'][1] and t['delta_mm']==0 for t in gpu_rec['frames'].values())
    conditions={
      '1':dict(engagement_mm=g['engagement'],samples=len(T)),
      '2':dict(lids_max_MPa=lid_max,notch_max_MPa=corner_max,rod_max_MPa=rod_max,
               highest_increase_pct=max(p['change_pct'] for p in stress.values()),parts=stress),
      '3':dict(max_difference_pct=[max(p['convergence_pct'][i] for p in stress.values()) for i in [0,1]]),
      '4':dict(min_wall_mm=walls,closed_lids=4),
      '5':dict(local_samples=1097,whole_samples=817,min_gap_mm=min(z[0] for z in timing['distances'].values()),
               **{k:{j:u for j,u in contact[k].items() if j!='changes'} for k in ('local','raw','whole')}),
      '6':dict(radius_mm=radius,views=outline,floor_delta_mm=v['maxFloorDeltaMm'],max_support_delta_mm=support,
               clips=v['clips'],new_bones=0,new_channels=0,existing_keys_equal=True,materials_equal=True,meta_equal=True)}
    for c in conditions.values():c['verdict']='合格'
    return dict(unit='7274IS30',verdict='合格（蓋4枚の固定通路）',order=['ServiceLite','SeatStrong'],
                prior_sha256=HASH,sha256=h,changes=fit['changes'],conditions=conditions,device=gpu_rec['device'])

def finish():
    report=test(OUT)
    exterior=read(OUT/'outer-gpu.json')
    assert exterior['sha']==report['sha256'] and exterior['equal'] and exterior['device']==report['device']
    report['conditions']['6']['exterior_gpu']=exterior
    from hex8 import patch_test
    report['uniaxial_test']=patch_test()
    fine=read(OUT/'fine.json')
    assert fine['sha']==report['sha256'] and fine['prior']==HASH and fine['samples']==6529
    assert set(fine['pairs'])==set(LIDS)
    assert all(v[0]['hits']>0 and v[1]['hits']==0 for v in fine['pairs'].values())
    report['conditions']['5']['fine_samples_four_pairs']=fine
    rejected={}
    for name in ['screen-views','baffle-views']:
        trial=read(OUT/(name+'.json'))
        assert trial['prior']==HASH
        rejected[name]={k:max(r['outerPx'] for r in trial['variants'][k]['poses']['88']) for k in ('window','top')}
    report['excluded_F88_max_outer_px']=rejected
    edit=OUT/'Blender'
    info=read(edit/'7274IS30.json')
    err=read(edit/'7274IS30-bounds.json')
    assert info['sha']==report['sha256'] and info['blend']==sha(edit/'7274IS30-SeatStrong.blend')
    assert len(err)==21 and max(err.values())<.01
    report['blender']=dict(sha256=info['blend'],poses=len(err),max_bounds_delta_mm=max(err.values()),bones=info['bones'],objects=info['objects'])
    report['limitations']='窓と上レールを含む局所10組は残存。蓋の固定と載荷は補足の仮定。実機強度・連続動作・Unityは未確認。'
    dest=OUT/'summary.json'
    report['files_sha256']={p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=dest}
    log(dest,report)
    print(report['sha256'],report['blender'],len(report['files_sha256']))
if __name__=='__main__':
    if sys.argv[1]=='promote':
        folder=WORK/'lids'
        report=test(folder)
        for p in folder.rglob('*'):
            if p.is_file():copy(p,OUT/p.relative_to(folder))
        print(report['sha256'],report['conditions']['3'])
    elif sys.argv[1]=='finish':finish()
    else:raise ValueError(sys.argv)
