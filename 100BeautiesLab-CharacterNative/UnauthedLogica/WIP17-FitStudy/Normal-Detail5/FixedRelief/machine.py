"""Unchanged rod assembly and modified rail seat under the same lateral B."""
from loads import *
from routes import shoe
def clear_box(p,m):
    lo,hi=m.bounds
    return np.linalg.norm(np.maximum(0.,np.maximum(lo-p,p-hi)),axis=1)>1.5
def assembly(a,s,F,keys,vol,is_shoe):
    members=[a.mesh(k) for k in keys]
    x,t,V=mesh(members,vol,ratio=1.9,limit=39000)
    p=x[t].mean(1)
    clear=np.ones(len(p),bool)
    for m,q in zip(members,members[1:]):
        joint=tm.boolean.intersection([m,q])
        assert joint.volume>0
        clear&=clear_box(p,joint)
    area=seats(x,t)
    if is_shoe:
        from analysis import patches
        land=tm.boolean.intersection([members[0],a.mesh('Rail door post '+s)])
        assert land.volume>0
        # Only the land near 473 is on this side of the joint.
        w,pad=patches(x,area,land)
        fixed=abs(x[:,0])<=abs(x[:,0]).min()+2.
        clear&=(abs(p[:,0])>abs(x[:,0]).min()+4.)&clear_box(p,land)
    else:
        tip=members[0].bounds[1,2]
        w=weighted(area,x[:,2]>=tip-.001)
        fixed=x[:,2]<x[:,2].min()+3.
        clear&=(p[:,2]>=x[:,2].min()+5)&(p[:,2]<=tip-1.4)
    load3=w[:,None,None]*F*np.eye(3)[:,:2]
    masks={}
    for k,m in zip(keys,members):
        mask=inside(m,p)
        masks[k]=mask&clear
        masks['raw '+k]=mask
        if k==shoe(s):
            section=abs(a.mesh('Rail rail cross rod '+s+'R').bounds[:,0]).max()+4.
            masks['cut']=mask&(abs(p[:,0])>section)
    obj=stats(x,t,fixed,load3,masks)
    assert abs(obj['volume_mm3']/V-1)<.005
    obj['resultant_N']=F
    if is_shoe:obj.update(joint_mm3=land.volume,load_center=(w@x).tolist())
    return obj
def assess(n):
    folder=CACHE/n/'shoes'
    a=source(n);b=Source(n,folder)
    dst,d=start(n,folder)
    d.setdefault('assemblies',{})
    for s in 'LR':
        if shoe(s) not in read(folder/f'{n}-fit.json')['changes']:continue
        F=d['loads'][s]=load(a,s)
        for tag,keys,volumes in [('rail',[shoe(s),'Rail rail cross rod '+s+'R'],[.25,.15,.095,.065,.045]),
                            ('rod',[rod(s,473),'Shoe hinge arm '+s+' 473','Shoe hinge riser '+s+' 473'],[.24,.14,.085,.06,.043])]:
            ref=tag+s
            entries=d['assemblies'].setdefault(ref,[])
            for vol in volumes:
                if vol not in [r['vol'] for r in entries]:
                    original=assembly(a,s,F,keys,vol,tag=='rail')
                    edited=assembly(b,s,F,keys,vol,True) if tag=='rail' else original
                    entries.append(dict(vol=vol,baseline=original,candidate=edited))
                for k in keys:
                    arr=np.array([[r[which]['data'][k]['peak_MPa'] for which in ('baseline','candidate')] for r in entries])
                    result=d['probes'][k]=dict(source=ref)
                    if len(entries)>1:result['test']=check(arr)
                    print(n,k,vol,arr[-1].round(4),result.get('test',{}).get('difference_pct'),flush=True)
                log(dst,d)
                if len(entries)>=3 and all(d['probes'][k]['test']['convergence'] for k in keys):break
if __name__=='__main__':assess(sys.argv[1])
