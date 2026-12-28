"""Check shape equivalence before reusing a linear load solution between 27 and 280."""
from machine import *
def run():
    n='280'
    folder=CACHE/n/'rim'
    a=source(n);b=Source(n,folder)
    ref=source('27');edited=Source('27',CACHE/'27/rim')
    srcdata=read(HERE/'27-stress.json')
    assert srcdata['source']==ref.r.sha and srcdata['trial']==edited.r.sha
    dst,d=start(n,folder)
    assert srcdata['protocol']==d['protocol']
    d.update(label='rim',method=srcdata['method'],assemblies={},equivalence={},reference_sha256=sha(HERE/'27-stress.json'))
    for s in 'LR':
        F=d['loads'][s]=load(a,s)
        ratio=F/srcdata['loads'][s]
        for tag,keys in [('rail',[shoe(s),'Rail rail cross rod '+s+'R']),
                         ('rod',[rod(s,473),'Shoe hinge arm '+s+' 473','Shoe hinge riser '+s+' 473'])]:
            member=tag+s
            checks=[]
            for m,base in [(a,ref),(b,edited)]:
                for k in keys:
                    q=m.mesh(k);r=base.mesh(k)
                    # Same closed solid up to the stated coordinate precision.
                    assert q.is_volume and r.is_volume
                    diff=max(cKDTree(u.vertices).query(v.vertices)[0].max() for u,v in [(q,r),(r,q)])
                    checks.append([k,diff,abs(q.volume/r.volume-1)])
                if tag=='rail':
                    lands=[tm.boolean.intersection([o.mesh(shoe(s)),o.mesh('Rail door post '+s)]) for o in [m,base]]
                    checks.append(['load_fingerprint',abs(lands[0].bounds-lands[1].bounds).max(),abs(lands[0].volume/lands[1].volume-1)])
            good=all(dx<.0001 and dv<.0001 for k,dx,dv in checks)
            print(member,good,ratio,checks[:len(checks)//2],flush=True)
            d['equivalence'][member]=dict(matched=good,ratio=ratio,geometry=checks)
            if not good:continue
            rows=d['assemblies'][member]=copy.deepcopy(srcdata['assemblies'][member])
            for row in rows:
                for t in ['baseline','candidate']:
                    g=row[t]
                    g['resultant_N']=F
                    g['imbalance_N']*=ratio
                    for probe in g['data'].values():probe['peak_MPa']*=ratio
            for k in keys:
                vals=np.array([[r[t]['data'][k]['peak_MPa'] for t in ('baseline','candidate')] for r in rows])
                d['probes'][k]=dict(source=member,test=check(vals))
    log(dst,d)
    if len(d['assemblies'])<4:
        import quadratic
        quadratic.run(n)
    assert len(read(dst)['assemblies'])==4
if __name__=='__main__':run()
