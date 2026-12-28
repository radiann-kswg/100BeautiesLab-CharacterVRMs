"""Reconcile both editions from source hashes, solver outputs and separate geometric witnesses."""
from model import *
from run import cases
from solid import solve
from travel import distance
from importlib.metadata import version
def rows(path):
    with (HERE/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def patch_test():
    # Constant-strain uniaxial loading exact patch: prescribe the z=0 plane
    # on a tetrahedron with the three base vertices; compare axial response
    # for an element with zero lateral strains.
    from solid import LAM,MU
    x=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])
    t=np.array([[0,1,2,3]],dtype='i4')
    f=np.zeros((4,3,1));f[3,2,0]=1.
    vm,u,v,err,eq=solve(x,t,x[:,2]==0,f)
    assert np.allclose(v,1/6) and np.isclose(u[3,2,0],6/(LAM+2*MU)) and np.isclose(vm[0,0],12*MU/(LAM+2*MU))
    # Rotate the whole problem. Check covariance and invariance of von Mises.
    from scipy.spatial.transform import Rotation
    Q=Rotation.from_rotvec([.4,-.8,.26]).as_matrix()
    b,w,*_=solve(x@Q.T,t,x[:,2]==0,Q@f)
    assert np.allclose(b,vm) and np.allclose(w,Q@u)
def collect(n,ed):
    a=Unit(n,ed)
    records=[]
    layers={r['part']:r for r in rows('resolution.csv') if r['unit']==n and r['edition']==ed}
    assert set(layers)==set(a.sections)
    for s in 'LR':
        for g in cases(n):
            data=read(CACHE/f'{a.tag()}-{s}-{g}.json')
            for r in data:
                assert (r['unit'],r['edition'],r['side'],r['group'])==(n,ed,s,g)
                if 'force_N' in r:r['resultant_N']=r.pop('force_N')
                assert r['relative_residual']<1.e-4 and r['equilibrium_error_N']<.001
                assert r['peak_MPa'] and np.isclose(r['peak_MPa']*r['Al_SF'],245)
            records+=data
    parts=sorted({r['part'] for r in records})
    assert set(parts)>=set(a.sections)>=set(a.changed)
    assert set(parts)>=set(read(D/'ServiceDrive'/f'{n}-route.json')['channels'])
    # Test all neighbours on each target bone, including open pieces.
    adj=[]
    pending=parts.copy()
    seen=set()
    while pending:
        k=pending.pop()
        for h in a.same(k):
            if h==k or tuple(sorted((k,h))) in seen:continue
            seen.add(tuple(sorted((k,h))))
            x,y=a.mesh(k),a.mesh(h)
            if (np.maximum(x.bounds[0],y.bounds[0])-np.minimum(x.bounds[1],y.bounds[1])>1.).any():continue
            v=None
            if x.is_volume and y.is_volume:
                v=tm.boolean.intersection([x,y]).volume
            gap=0. if v and v>1.e-5 else distance(x,y)
            if v and v>1.e-4:assert h in parts,(n,ed,k,h,v)
            adj.append(dict(**a.label,part=k,other=h,bone=a.r.nodes[a.bone(k)]['name'],volume_mm3=v,
                            gap_mm=gap,other_in_FEM=h in parts))
    compact=[]
    for k in parts:
        group=[r for r in records if r['part']==k]
        peaks=[]
        for tag in sorted({r['case'] for r in group}):
            pair=[r for r in group if r['case']==tag]
            assert [r['mesh'] for r in pair]==['coarse','fine']
            c,f=pair
            change=abs(c['peak_MPa']-f['peak_MPa'])/c['peak_MPa']
            f['change_pct']=change*100
            f['within10']=change<=.1
            peaks.append(f)
        p=max(peaks,key=lambda r:r['peak_MPa'])
        old=max([r for r in group if r['mesh']=='coarse'],key=lambda r:r['peak_MPa'])
        delta=abs(p['peak_MPa']/old['peak_MPa']-1)*100
        q=max(peaks,key=lambda r:r['deflection_mm'])
        compact.append(dict(**a.label,part=k,changed=k in a.changed,role='solid',coarse_case=old['case'],
                            coarse_MPa=old['peak_MPa'],fine_case=p['case'],fine_MPa=p['peak_MPa'],
                            Al_SF=p['Al_SF'],ABS_SF=p['ABS_SF'],max_deflection_mm=q['deflection_mm'],
                            deflection_case=q['case'],ABS_deflection_mm=q['ABS_deflection_mm'],
                            peak_change_pct=delta,within10=delta<=10,all_cases_within10=all(f['within10'] for f in peaks),
                            wall_witness_four=layers.get(k,{}).get('witness_four'),
                            point=p['peak_xyz_mm']))
    for k in a.p:
        if not k.startswith(('EdgeRod','EdgeJoint','Shoe hinge arm')) or k in parts:continue
        peers=[p for p in parts if a.bone(k)==a.bone(p)]
        if not peers:continue
        gaps=[(distance(a.mesh(k),a.mesh(p)),p) for p in peers]
        gap,peer=min(gaps)
        if gap>.001:
            compact.append(dict(**a.label,part=k,changed=False,role='disconnected',gap_mm=gap,nearest=peer))
    bore=[r for r in rows('bearings.csv') if (r['unit'],r['edition'])==(n,ed)]
    clear=[r for r in rows('clearance.csv') if (r['unit'],r['edition'])==(n,ed)]
    assert len(bore)==4 and len(clear)==12
    def envelope(prefix):
        rr=[r for r in records if r['case'].startswith(prefix) and r['mesh']=='fine']
        if not rr:return None
        r=max(rr,key=lambda r:r['peak_MPa'])
        return {k:r[k] for k in ('case','part','peak_MPa','change_pct','Al_SF','ABS_SF')}|dict(
            max_displacement_mm=max(t['deflection_mm'] for t in rr))
    result=dict(vrm=str(a.r.src.relative_to(D).as_posix()),sha256=a.r.sha,parts_in_FEM=len(parts),
                source_sections=len(a.sections),changed_coverage=len(a.changed),
                force_A_N=1.5*UNITS[n]*G,force_B24_N=max(float(r['B_N']) for r in bore),
                peak_B96_N=max(float(r['B96_N']) for r in bore),min_engagement_mm=min(float(r['min_all_mm']) for r in bore),
                min_engagement_over_D=min(float(r['min_ratio']) for r in bore),
                upper_F1_bore_min_mm=min(float(r['F1_bore_mm']) for r in bore if r['level']==a.levels[1]),
                max_pressure_probe_MPa=max(r.get('patch_mean_max_MPa',0) for r in records if r['mesh']=='fine'),
                max_elastic_alignment_deg=max((r.get('elastic_alignment_deg',0) for r in records if r['mesh']=='fine'),default=0) if n=='30' else None,
                main_A=envelope('A'),conditional_B=envelope('B'),F1_seat=envelope('F1'),transfer_shell=envelope('transfer_shell'),
                transfer_shoe=envelope('transfer_shoe'),failed_peak_change=sum(r.get('within10') is False for r in compact),
                changed_failed_peak_change=sum(r['changed'] and r.get('within10') is False for r in compact),
                wall_witness_underresolved=sum(r['witness_four']=='False' for r in layers.values()),
                clearance_hit_probes=sum(bool(r['first_test_hit_fraction']) for r in clear),
                max_relative_residual=max(r['relative_residual'] for r in records),
                max_reaction_error_N=max(r['equilibrium_error_N'] for r in records),
                max_volume_error=max(abs(r['mesh_volume_ratio']-1) for r in records))
    if n=='30':
        result['plate_gap_range_mm']=[f(float(r['plate_gap_mm']) for r in bore) for f in (min,max)]
    return records,compact,adj,result
def compare_inputs(n,trial):
    p,q=[Unit(n,ed) for ed in ('ServiceDrive','ServiceFit')]
    assert list(p.p)==list(q.p)
    assert p.r.raw.keys()==q.r.raw.keys()
    assert all(np.array_equal(p.r.raw[k],q.r.raw[k]) for k in p.r.raw)
    for r in (p.r,q.r):
        clip=next(c for c in r.d['animations'] if c['name']=='CoreDeploy')
        assert all(ch.get('interpolation','LINEAR')=='LINEAR' for ch in clip['samplers'])
    actual=set()
    for k in p.p:
        assert p.bone(k)==q.bone(k)
        if any(not np.array_equal(p.p[k][a],q.p[k][a]) for a in ('v','f','n')):actual.add(k)
    assert actual==set(trial['changes'])
    with (D/'ServiceFit/sections.csv').open(encoding='utf-8-sig') as f:
        parts={row['部品'] for row in csv.DictReader(f) if row['機番']==n}
    assert parts==set(q.sections)

def main():
    patch_test()
    allrows=[];compact=[];joints=[]
    units={}
    source_files=[D/'ServiceFit'/'sections.csv']
    for n in UNITS:
        trial=read(D/'ServiceFit'/f'{n}-fit.json')
        compare_inputs(n,trial)
        both={}
        source_files.extend([D/'ServiceFit'/f'{n}-{tag}.json' for tag in ('fit','sections')])
        source_files.append(D/'ServiceDrive'/f'{n}-route.json')
        for ed in ['ServiceDrive','ServiceFit']:
            data,parts,adj,result=collect(n,ed)
            allrows+=data;compact+=parts;joints+=adj;both[ed]=result
            assert result['sha256']==trial['sha' if ed=='ServiceFit' else 'source']
            print(n,ed,result['parts_in_FEM'],result['failed_peak_change'],result['changed_failed_peak_change'],
                  result['wall_witness_underresolved'],result['clearance_hit_probes'],flush=True)
        bounds=[r for r in rows('section_bound.csv') if r['unit']==n]
        attempts=[r for r in rows('repair_trials.csv') if r['unit']==n]
        fit=both['ServiceFit']
        failures=[]
        if bounds:
            sf=max(float(r['upper_SF']) for r in bounds)
            if sf<2:failures.append('下段の橋の荷重Aで安全率2未満（断面の仮想仕事による上限）')
            fit['bridge_SF_upper_bound']=sf
        if fit['min_engagement_over_D']<1:failures.append('最短掛かりが直径未満（旧版も同様）')
        if fit['failed_peak_change']:failures.append('部品最大応力の粗密差が10%を超過')
        if fit['wall_witness_underresolved']:failures.append('最小肉厚の測線で4要素以上を確認できない部品あり')
        if fit['clearance_hit_probes']:failures.append('F1の弾性変位で別骨との新規接触を検出（隣接部固定）')
        if n=='30':
            assert fit['upper_F1_bore_min_mm']<both['ServiceDrive']['upper_F1_bore_min_mm']
            assert fit['max_pressure_probe_MPa']>both['ServiceDrive']['max_pressure_probe_MPa']
            failures.append('上段短縮に伴い面圧と傾きが悪化。端板は両版で離れている')
        units[n]=dict(verdict='不合格' if failures else '判定不能',reasons=failures,repair_probes=len(attempts),
                      repair_probes_with_new_hit=sum(bool(r['reject_pair']) for r in attempts),replacement=None,**both)
    assert len([r for r in compact if r['edition']=='ServiceFit' and r['changed']])==42
    table(HERE/'parts.csv',compact)
    table(HERE/'cases.csv',allrows)
    table(HERE/'same_bone.csv',joints)
    output=dict(assessment='GPT (Codex), 2026-12-28',units=units,approved_for_merge=False,
                scope='Conditional linear FE tests, not physical certification. See README for invalid contact paths.',
                grade={'SF_min':2,'delta_pct_max':10,'elements_min':4,'bearing_MPa_max':20,'min_L_over_D':1,'new_contact_max':0},
                motion='CoreDeploy 205 keys, 24 Hz; no finite instantaneous acceleration bound at velocity jumps',
                mesh_rows=len(allrows),part_rows=len(compact),python=sys.version.split()[0],
                packages={k:version(k) for k in ('numpy','scipy','trimesh','tetgen','manifold3d','python-fcl')},
                input_sha256={p.relative_to(D).as_posix():sha(p) for p in source_files},
                artifacts_sha256={p.name:sha(p) for p in sorted(HERE.iterdir()) if p.suffix in ('.py','.csv','.md')})
    save(HERE/'summary.json',output)
if __name__=='__main__':main()
