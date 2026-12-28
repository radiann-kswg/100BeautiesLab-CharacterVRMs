"""Re-read the exact VRM. Include short events and every cross-bone pair."""
from seat import *
import contacts_lite as check
import raw_pairs,measure,sections,verify_fit,outside
from form import LIDS
from views import compare
from travel import inertia

def geometry(folder):
    a=unit();b=unit(folder)
    rec=read(folder/'30-fit.json')
    assert b.r.sha==rec['sha'] and a.r.sha==rec['source']
    changed=rec['changes']
    assert a.r.d.keys()==b.r.d.keys() and len(a.r.parts)==len(b.r.parts)
    for mod in (verify_fit,outside):
        mod.original=lambda n: VRM
        mod.edited=lambda n:path(n,folder/'Models')
        mod.FIT=folder
    ctx=gpu()
    verify_fit.verify('30',ctx)
    outside.compare_views('30',ctx)
    v=read(folder/'30-verify.json')
    assert v['maxFloorDeltaMm']==0 and v['belowMinus001mm']==[0,0]
    assert max(v[k]['radius'][1] for k in ('1','205'))<=175
    assert max(v[k]['maxSupportDeltaMm'] for k in ('1','88','118','205'))<.001
    assert max(r['filledOutline'] for p in read(folder/'30-views.json')['views'].values() for r in p.values())==0
    gl=ctx.compute_shader(sections.GLSL)
    report=dict(prior=a.r.sha,sha=b.r.sha,solids={},engagement={},loads={})
    for k in changed:
        m,q=a.mesh(k),b.mesh(k)
        assert m.is_volume and q.is_volume and q.body_count==1 and q.euler_number==2
        assert np.all(q.area_faces>1.e-10)
        wall=[sections.thickness(ctx,gl,r) for r in (m,q)]
        assert wall[1]['minWall']>=1
        report['solids'][k]=dict(volume_mm3=[m.volume,q.volume],closed=q.is_volume,bodies=q.body_count,
                                triangles=len(q.faces),wall_mm=wall)
    gl.release();ctx.release()
    for s in 'LR':
        for lv in (400,490):
            k=rod(s,lv); tag=s+' '+str(lv)
            sleeve='Shoe rod sleeve '+tag
            d='Shoe door sleeve '+tag
            for name in [k,sleeve,d]:
                for j in ('v','f','n'):assert np.array_equal(a.p[name][j],b.p[name][j])
            samples=[]
            for u in [a,b]:
                R=u.relative(k,sleeve)
                assert np.max(abs(R[:,:3,:3]-np.eye(3)))<1.e-6
                assert np.max(abs(R[:,:2,3]))<.0001
                z=u.mesh(d).bounds[:,2].mean()
                lo,hi=u.mesh(k).bounds[:,2,None]+R[:,2,3]
                spans=[]
                for l,h in [(z-7,z+7),u.mesh(sleeve).bounds[:,2]]:
                    lengths=np.maximum(0,np.minimum(h,hi)-np.maximum(l,lo))
                    assert np.max(abs(lengths-14))<.0001
                    spans.append([lengths.min(),lengths.max()])
                samples.append(dict(length=u.mesh(k).extents[2],bore=spans[0],actual=spans[1]))
            assert samples[0]==samples[1]
            report['engagement'][tag]=samples
        loads=[]
        for u in [a,b]:
            mass=inertia(u,s)
            kg=sum(r['kg'] for r in mass); acc=max(r['amax24_m_s2'] for r in mass)
            loads.append(dict(kg=kg,acc=acc,B_N=3*kg*(model.G+acc)))
        assert loads[0]==loads[1]
        report['loads'][s]=loads
    log(folder/'geometry.json',report)
    angles=compare(a,{'final':(b,changed)},[1,88],folder/'angles.json')
    assert max(r['outerPx'] for p in angles['variants']['final']['poses'].values() for r in p)==0

def collisions(folder,scan=True):
    a=unit();b=unit(folder)
    old=read(BASE/'Receivers/30-raw.json')
    assert old['sha']==a.r.sha
    if scan:
        hits=raw_pairs.capture('30',folder/'Models')
        log(folder/'Receivers/30-raw.json',dict(sha=b.r.sha,times=hits))
        measure.survey('30',folder/'Models',folder/'After',4,end=205)
    rec=read(folder/'Receivers/30-raw.json')
    assert rec['sha']==b.r.sha
    hits=rec['times']
    prev=read(BASE/'After/30.json')
    after=read(folder/'After/30.json')
    assert prev['names']==after['names']
    result=dict(source=a.r.sha,sha=b.r.sha,local_samples=len(T),whole_samples=817,
       raw=check.delta(old['times'],hits),local=check.delta(check.group(old['times']),check.group(hits)),
       whole=check.delta(check.full(prev,a.r),check.full(after,b.r),prev['names']))
    log(folder/'contacts.json',result)
    for k in ['local','raw','whole']:
        v=result[k]
        print(k,v['before'],v['after'],v['extra_samples'],flush=True)
        assert v['extra_samples']==v['new_pairs']==v['increased']==0
    assert result['local']['before']==14 and result['local']['after']<14
    return result

if __name__=='__main__':
    folder=WORK/sys.argv[1]
    for mode in sys.argv[2:] or ['geometry','collisions']:
        {'geometry':geometry,'collisions':collisions}[mode](folder)
