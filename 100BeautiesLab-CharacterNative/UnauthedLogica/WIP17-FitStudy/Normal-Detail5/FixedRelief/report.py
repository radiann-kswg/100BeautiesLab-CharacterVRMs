"""Assemble results from the measured files. Keep retained sources separate from rejected trials."""
from verify import contacts
from fixed import *
def stress(n,changed):
    if n=='11':
        return {},dict(verdict='不合格',reason='腕の掃引で柱・骨格の上下が分断され、荷重伝達が成立しない。最大応力は未定義。'),dict(verdict='評価不能',reason='分離した剛体のため対応する静的解なし')
    d=read(HERE/(n+'-stress.json'))
    assert d['source']==sha(src(n)) and d['protocol']==sha(HERE/'METHOD.md')
    rows={}
    for part,g in d['probes'].items():
        if n!='30' and not any(part.startswith('Shoe rail shoe ') and part==q or
            (' '+q[-2]+' ' in part or part.endswith(' '+q[-2]+'R')) for q in changed):continue
        test=g['test']
        out=dict(MPa=test['MPa'][-1],increase_pct=test['increase_pct'],difference_pct=test['difference_pct'])
        if n=='30' and part in changed:out['notch_MPa']=[x['data']['cut']['peak_MPa'] for x in g['results'][-1]]
        if part.startswith('Shoe rail shoe'):
            rec=d['assemblies'][g['source']][-1]
            out['notch_MPa']=[rec[t]['data']['cut']['peak_MPa'] for t in ('baseline','candidate')]
        rows[part]=out
    assert set(changed)<=set(rows)
    if n in ['27','280']:
        assert len(rows)==5*len(changed)
        shape=read(HERE/(n+'-rim.json'))
        assert d['trial']==shape['trial'] and d['label']=='rim'
    def flatten(seq):return np.array(seq).reshape(-1)
    delta=max(float(max(flatten(v['increase_pct']))) for v in rows.values())
    diff=[max(float(max(flatten(v['difference_pct'][i]))) for v in rows.values()) for i in range(2)]
    peaks=[max(float(rows[k]['MPa'][i]) for k in changed) for i in range(2)]
    return rows,dict(verdict=grade(delta<=5),changed_max_MPa=peaks,max_increase_pct=delta,loads_N=d['loads']),dict(verdict=grade(max(diff)<=10),max_difference_pct=diff)
def grade(p):return '合格' if p else '不合格'
def unit_record(n):
    a=source(n);digest=a.r.sha
    delivered=path(n,HERE/'Models').is_file()
    folder=HERE if delivered else HERE/'Trials'
    def get(key):return read(folder/f'{n}-{key}.json')
    fit=get('fit');keys=fit['changes']
    v=get('verify');h=fit['sha']
    assert fit['source']==v['prior']==digest and v['sha']==h and set(keys)==set(v['changed'])
    assert get('gpu')['sha']==h and len(v['clips'])==5
    eng=get('engagement')
    assert eng['before']==engagement(a)
    good=True
    for k,old in eng['before'].items():
        new=eng['after'][k]
        good &= abs(old['length']-new['length'])<.0001
        for standard in ['actual','bore']:
            for t in ['minimum','F1']:good &= new[standard][t]>=old[standard][t]-.0001
    cond={'1':dict(verdict=grade(good),bars=eng)}
    parts,cond['2'],cond['3']=stress(n,keys)
    walls=get('walls')
    pairs={k:[m['minWall'] for m in q['checks']] for k,q in walls.items()}
    cond['4']=dict(verdict=grade(all(w['closed'] and w['bodies']==1 and pairs[k][1]>=max(1,pairs[k][0]-.0001)
                              for k,w in walls.items())),measured_mm=pairs,bodies={k:p['bodies'] for k,p in walls.items()})
    if n=='11':cond['4']['remaining_bridge_mm']=0
    if n in ('27','280'):
        rim=read(HERE/(n+'-rim.json'))
        cond['4']['width_mm']={k:[rim[k][tag]['width'] for tag in ('baseline','candidate')] for k in keys}
        cond['4']['min_gap_mm']={k:rim[k]['gap'] for k in keys}
        assert all(t[1]>=max(t[0]-.0001,1.) for t in cond['4']['width_mm'].values())
    c=get('contacts')
    assert c['prior']==digest and c['sha']==h
    cond['5']=dict(verdict=grade(c['local']['after']<c['local']['before'] and all(
             c[k]['new_pairs']==c[k]['increased']==c[k]['extra_samples']==0 for k in ('local','raw','whole'))),
             **{k:{j:t for j,t in c[k].items() if j!='changes'} for k in ('local','raw','whole')})
    views=get('views')['variants']['fixed']
    assert views['sha']==h and all(len(x)==61 for x in views['poses'].values())
    outside=[max(r['outerPx'] for r in views['poses'][f]) for f in ['1','88']]
    radius=[max(v[f]['radius'][i] for f in ('1','205')) for i in range(2)]
    cond['6']=dict(verdict=grade(max(outside)==0 and v['maxFloorDeltaMm']==0 and radius[1]<=radius[0]+1.e-6),
            outer_pixels_F1_F88=outside,radius_mm=radius,floor_delta_mm=v['maxFloorDeltaMm'],
            support_max_delta_mm=max(v[f]['maxSupportDeltaMm'] for f in ('1','88','118','205')),
            clips=v['clips'],all_existing_keys_bones_materials_meta_equal=True)
    out=dict(verdict='合格' if delivered else '変更なし',source_sha256=digest,trial_sha256=h,
         retained_sha256=h if delivered else digest,trial_parts=keys,parts_MPa=parts,conditions=cond,model=None)
    out['retained_pairs']={k:cond['5'][k]['after' if delivered else 'before'] for k in ('local','whole')}
    assert delivered==all(d['verdict']=='合格' for d in cond.values())
    sec=read(HERE/(n+'-section.json'))
    assert sec['trial_only']==(not delivered) and sec['blue'] in keys
    assert sec['intersection_px'][0]>0 and sec['intersection_px'][1]==0
    out['section']=sec
    if delivered:
        m=path(n,HERE/'Models')
        assert sha(m)==h and v['sidecars']=={p.name:sha(p) for p in m.parent.glob('*.json')}
        assert contacts(n,HERE,False)==c
        tag='7274IS'+n
        blender=read(HERE/'Blender'/(tag+'.json'))
        dev=read(HERE/'Blender'/(tag+'-bounds.json'))
        assert blender['sha']==h and blender['blend']==sha(HERE/'Blender'/(tag+'-FixedRelief.blend'))
        assert len(dev)==21 and max(dev.values())<.01
        out.update(model=m.relative_to(HERE).as_posix(),blend_sha256=blender['blend'],max_bounds_delta_mm=max(dev.values()))
    print(n,out['verdict'],[c['verdict'] for c in cond.values()],cond['5']['local'],cond['5']['whole'],cond['6']['radius_mm'])
    return out
def main():
    units={n:unit_record(n) for n in BASE}
    dest=HERE/'summary.json'
    files={f.relative_to(HERE).as_posix():sha(f) for f in sorted(HERE.rglob('*')) if f.is_file() and f!=dest}
    log(dest,dict(order=['採用済み土台','検査した候補（変更なしの機体は不採用試作）'],local_samples=1097,whole_samples=817,
                  units=units,files_sha256=files))
    print(len(files),'files plus summary')
if __name__=='__main__':main()
