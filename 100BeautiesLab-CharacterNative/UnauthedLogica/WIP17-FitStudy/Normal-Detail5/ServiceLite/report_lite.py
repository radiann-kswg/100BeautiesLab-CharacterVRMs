"""Verify the delivery against the Drive reference and the archived tests, then index it."""
from lite import *
from contacts_lite import delta, group, full
from collections import defaultdict

def contacts(n,ref,digest):
    r=read(OUT/f'{n}-contacts.json')
    assert r['source']==ref and r['sha']==digest and r['pass']
    assert r['local_samples']==len(T)==1097 and r['whole_samples']==817
    old=read(FIT/'Receivers'/f'{n}-raw.json')
    new=read(OUT/'Receivers'/f'{n}-raw.json')
    assert old['prior']==ref and new['sha']==digest
    assert r['raw']==delta(old['before'],new['times'])
    assert r['local']==delta(group(old['before']),group(new['times']))
    a,b=Rig(drive(n)),Rig(target(n))
    prev=read(FIT/'Before'/f'{n}.json')
    curr=read(OUT/'After'/f'{n}.json')
    assert prev['names']==curr['names']
    assert r['whole']==delta(full(prev,a),full(curr,b),prev['names'])
    for key in ['raw','local','whole']:
        z=r[key]
        assert z['new_pairs']==z['extra_samples']==z['increased']==0 and z['after']<z['before']
    return {key:{k:v for k,v in r[key].items() if k!='changes'} for key in ('local','raw','whole')}

def geometry(n,config):
    v=read(OUT/f'{n}-verify.json')
    views=read(OUT/f'{n}-views.json')
    digest=config['sha']
    for d in [v,views]:assert d['prior']==config['source'] and d['sha']==digest
    assert len(v['clips'])==len(v['sidecars'])==5
    assert v['maxFloorDeltaMm']==0 and v['belowMinus001mm']==[0,0]
    assert set(v['changed'])==set(config['changes'])
    assert v['sidecars']=={p.name:sha(p) for p in target(n).parent.glob('*.json')}
    radius=max(v[f]['radius'][1] for f in ('1','205'))
    support=max(v[f]['maxSupportDeltaMm'] for f in ('1','88','118','205'))
    assert radius<=175 and support<=.001
    shots=[r for f in views['views'].values() for r in f.values()]
    assert len(shots)==12 and all(r['filledOutline']==r['silhouette']==0 for r in shots)
    walls=read(OUT/f'{n}-walls.json')
    assert set(walls)==set(v['changed'])
    wall={k:[w[t]['minWall'] for t in ('before','after')] for k,w in walls.items()}
    assert all(b>=a-.0001 for a,b in wall.values())
    base=OUT/'Blender'/f'7274IS{n}'
    blend=read(base.with_suffix('.json'))
    bounds=read(base.with_name(base.name+'-bounds.json'))
    assert blend['sha']==digest and blend['blend']==sha(base.with_name(base.name+'-ServiceLite.blend'))
    assert set(blend['actions'])==set(v['clips']) and blend['objects']==v['rigid']
    assert len(bounds)==21 and max(bounds.values())<.01
    return dict(radius_mm=radius,max_support_delta_mm=support,outline_changed_pixels=0,
        max_floor_delta_mm=v['maxFloorDeltaMm'],min_wall_mm=wall,keys=sum(c['keys'] for c in v['clips'].values()),
        blender_sha256=blend['blend'],blender_max_bounds_error_mm=max(bounds.values()))

def door_check():
    pairs=defaultdict(list)
    for r in csvrows(OUT/'30-door.csv'):
        pairs[r['part'],r['zone'],r['mesh']].append(r)
    assert len(pairs)==36
    peak={}
    for (part,zone,grid),(a,b) in pairs.items():
        assert a['edition']=='ServiceDrive' and a['F_N']==b['F_N']
        if zone=='member':
            ratio=float(b['MPa'])/float(a['MPa'])
            assert ratio<=1.05
            peak[grid]=max(ratio,peak.get(grid,0))
    return peak

def solid_check(n,changes):
    """Check the saved solids, including the altered door vs. the cutter used for FEM."""
    from door import cutter
    import fcl
    a,b=Source(n,DRIVE),Source(n,OUT)
    checks={}
    for k in changes:
        x,y=a.mesh(k),b.mesh(k)
        assert x.is_volume and y.is_volume and x.body_count==y.body_count
        removed=tm.boolean.difference([x,y])
        added=tm.boolean.difference([y,x])
        item=checks[k]=dict(removed_mm3=removed.volume,added_mm3=added.volume)
        if k.startswith('Shoe rod sleeve'):
            assert removed.volume<.001 and added.volume>0
        elif k.startswith('Rail door rod'):
            assert added.volume<.001 and removed.volume>0
            assert np.allclose(x.bounds[:,:2],y.bounds[:,:2],rtol=0,atol=.0001)
            assert removed.bounds[0,2]>=y.bounds[1,2]-.0001
            item['stop_Z_mm']=[x.bounds[1,2],y.bounds[1,2]]
        else:
            assert n=='30' and k.startswith('Armour back shell A Door A')
            assert removed.volume>0 and added.volume<.01
            side=k[-1]
            z=-139.95 if side=='L' else read(OUT/'30-fit.json')['upperRightZ']
            q=tm.boolean.difference([x,cutter(side,z)])
            item['reconstructed_volume_delta_mm3']=abs(q.volume-y.volume)
            assert abs(q.volume-y.volume)<.01
            def gap(p,r):
                bodies=[fcl.CollisionObject(tm.collision.mesh_to_BVH(m)) for m in [p,r]]
                return fcl.distance(*bodies,fcl.DistanceRequest(),fcl.DistanceResult())
            item['separate_panel_gap_mm']={h:[gap(x,a.mesh(h)),gap(y,b.mesh(h))]
                                           for h in a.same(k) if 'panel' in h}
            assert min(min(d) for d in item['separate_panel_gap_mm'].values())>0
    return checks

def unit(n,ref):
    origin=sha(drive(n))
    assert ref['sha256']==origin
    result=dict(source_sha256=origin,reference_A=ref['main_A'])
    if n=='27':
        attempt=read(OUT/'Trials/27-first.json')
        assert not attempt['pass'] and attempt['source']==origin
        assert not target(n).parent.exists() and not list((OUT/'Blender').glob('7274IS27-*'))
        only,=attempt['tried']
        sel=read(OUT/'Trials/27-screen.json')
        assert sel['candidates']==[only]
        p=next(p for p in sel['details'][only]['stress'] if p['part']==only)
        assert all(attempt[k]['changes']=={} for k in ('local','raw','whole'))
        result.update(verdict='変更なし',sha256=origin,output=None,changes=[],
            intersections={k:attempt[k] for k in ('local','raw','whole')},
            stress_MPa=dict(changed_max=None,reference_part=only,retained=[p['before'],p['before']],
                            rejected_trial=[p['before'],p['after']]),
            reason='右上受けの増厚だけでは交差組数が減らない。下段棒の変更は相手の応力増が5%超。')
        return result
    config=read(OUT/f'{n}-fit.json')
    assert config['source']==origin and config['donor']==sha(donor(n))
    assert config['sha']==sha(target(n))
    ss=read(OUT/f'{n}-stress.json')
    changed=set(ss['changes'])
    assert changed==set(config['changes']) and changed<=set(origins(n))
    assert len(ss['engagement'])==4 and max(e['max_loss_mm'] for e in ss['engagement'])<=.0001
    assert all(f['lite_N']<=f['drive_N']+.00001 for f in ss['loads'])
    members=[p for p in ss['part_stress'] if p.get('zone')!='notch']
    assert changed<={r['part'] for r in members}
    for p in members:
        assert abs(p['after']/p['before']-p['ratio'])<1.e-8 and p['ratio']<=1.05
        assert p['actual_B_MPa']<=1.05*p['before']
    def maxima(rows):return [max(p[k] for p in rows) for k in ('before','after')]
    worst=max(members,key=lambda r:r['ratio'])
    stress=dict(changed_max=maxima([p for p in members if p['part'] in changed]),
        checked_members_max=maxima(members),highest_increase_pct=(worst['ratio']-1)*100,part=worst['part'],
        by_part={p['part']:[p['before'],p['after']] for p in members})
    if n=='30':
        stress['door_ratios_by_grid']=door_check()
        stress['notch_only']={p['part']:[p['before'],p['after']] for p in ss['part_stress'] if p.get('zone')=='notch'}
        result['notch_sections_mm']={s:r['through_Z'] for s,r in read(OUT/'30-hinge.json').items()}
        assert min(e['minimum'][1] for e in ss['engagement'])>13.9999
    result['solid_check']=solid_check(n,config['changes'])
    result.update(verdict='合格',sha256=config['sha'],output=target(n).relative_to(OUT).as_posix(),
        changes=config['changes'],intersections=contacts(n,origin,config['sha']),stress_MPa=stress,
        max_engagement_loss_mm=max(e['max_loss_mm'] for e in ss['engagement']),geometry=geometry(n,config))
    return result

def report():
    strong=read(STRONG/'summary.json')['units']
    units={n:unit(n,strong[n]['ServiceDrive']) for n in UNITS}
    for n,r in units.items():
        print(n,r['verdict'],r['stress_MPa']['changed_max'],r['stress_MPa'].get('highest_increase_pct'),r.get('geometry',{}).get('radius_mm'))
    dest=OUT/'summary.json'
    hashes={p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=dest}
    log(dest,dict(date='2026-12-28',basis='ServiceDrive',scope='依頼書の相対比較。採用・実機の安全率判定は含まない。',
        samples=dict(local=1097,raw=1097,whole=817),order=['ServiceDrive','ServiceLite または現状維持'],
        stress='同じ片側荷重Bで比較。changed_max は変更部品間の最大値。30の扉は補足解析の最細分割。27のSHAは現行品。',
        units=units,files_sha256=hashes))
    print('Indexed',len(hashes),'files plus summary.json')
if __name__=='__main__':report()
