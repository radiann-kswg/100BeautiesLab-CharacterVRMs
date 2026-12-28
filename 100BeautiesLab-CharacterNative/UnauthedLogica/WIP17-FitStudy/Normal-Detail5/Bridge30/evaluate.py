"""Read back the selected joints and all records. Keep comparisons tied to the measured files."""
from bridge import *
import hashlib
def inspect():
    path=V.path('30',ROOT/'Models')
    r=V.Rig(path)
    ref=V.Rig(V.path('30',SS/'Models'))
    src=V.Rig(V.path('30',C/'Models'))
    for i in (39,40,49,50,51,52):
        a,b=r.parts[i],ref.parts[i]
        assert a['name']==b['name'] and a['bone']==b['bone']
        assert all(np.array_equal(a[k],b[k]) for k in ('v','n','f'))
    changed=[p['name'] for p,q in zip(r.parts,src.parts) if any(not np.array_equal(p[k],q[k]) for k in ('v','n','f'))]
    print('changed',changed)
    for tag in ('support-gpu','angles','gaps','sweeps','probe','After/30','Blender/7274IS30'):
        assert read(ROOT/(tag+'.json'))['sha']==r.sha,tag
    assert read(ROOT/'Blender/7274IS30.json')['blend']==hashlib.sha256((ROOT/'Blender/7274IS30-Bridge30.blend').read_bytes()).hexdigest()
    result={'sha':r.sha,'seatStrong':ref.sha,'cradle':src.sha,'changed':changed}
    assert read(ROOT/'engagement.json')['Bridge30']['sha']==r.sha
    for suffix in ('','-far'):
        rows=read(ROOT/('stress'+suffix+'.json'))['results']
        assert len(rows)==72 and all(x['sha']==r.sha for x in rows)
        old=[x for x in read(C/('stress'+suffix+'.json'))['results'] if x['edition']=='Cradle30']
        assert len(old)==72 and all(x['sha']==src.sha for x in old)
        def peaks(items,key):
            return [max(row['peak_MPa'] for row in items if row['part']==key and row['mesh']==level) for level in ('coarse','fine','refined')]
        report={}
        for key in sorted({row['part'] for row in rows}):
            before=peaks(old,key);after=peaks(rows,key)
            report[key]=dict(before=before,after=after,change=after[2]/before[2]-1,refinement=abs(after[2]/after[1]-1))
        out=dict(parts=report,reactionN=max(abs(z) for row in rows for z in row['land_forces_N']),
                 patchesMPa=max(row['patch_mean_max_MPa'] for row in rows),
                 peakMPa=max(row['peak_MPa'] for row in rows),
                 rawMPa=max(row['peak_raw_MPa'] for row in rows),
                 refinement=max(q['refinement'] for q in report.values()),
                 increase=max(q['change'] for q in report.values()))
        result['far' if suffix else 'near']=out
        print(suffix,{k:round(v,4) for k,v in out.items() if k!='parts'})
    save(ROOT/'evaluation.json',result)
if __name__=='__main__':inspect()
