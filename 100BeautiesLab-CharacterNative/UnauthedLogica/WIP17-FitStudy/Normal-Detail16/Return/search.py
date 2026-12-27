from source import *
import time,itertools
from narrow import Narrow
dest=folder/'Search'
dest.mkdir(exist_ok=True)
def rank(m):
    guarded=protect(m)
    by=defaultdict(list)
    for a,(j,_,_) in m.geom.items():by[j].append(a)
    sched=defaultdict(list)
    for a,b,ts in scan(m.n)['contacts']:
        if ts[0][0]<=1 or any(t0<=88<=t1 for t0,t1,k in ts):continue
        for k in (a,b):
            j=m.geom[k][0];node=m.nodes[m.j[j]]
            if node.get('children') or node['name'] in guarded or len(by[j])>30:continue
            if (m.j[j],'translation') not in m.tracks or len(m.tracks[m.j[j],'translation'])!=205:continue
            if m.n=='189' and k in ['Tread.22','Tread.23','Tread.25','Tread.34']:continue
            nm=by[j][0].lower()
            if any(x in nm for x in ['pin ','signal','state','number','conductor','glyph',' light',' pip','screen','port hinge','cable','engraving','letter']):continue
            for l,r,s in ts:
                if l<3 or r>85 or r-l>36:continue
                sched[j].append((l,r))
    work=[]
    for j,events in sched.items():
        scored=[]
        for l,r in events:
            b=int(l);c=int(np.ceil(r));lo=max(b-3,1);hi=min(88,c+3)
            if lo==1 and b<3:continue
            cnt=sum(ll>=b-1 and rr<=c+1 for ll,rr in events)
            pts=sum(max(0,min(rr,c)-max(ll,b)) for ll,rr in events)
            score=(.65*min(cnt,9)+min(pts,18)*.22)/(1+.3*len(by[j]))/(1+.14*(hi-lo))
            if by[j][0].startswith('Tread.') and m.n=='189':continue
            scored.append((score,(lo,b,c,hi)))
        covered=set()
        for sc,(a,b,c,d) in sorted(scored,reverse=True):
            if covered.intersection(range(b,c+1)):continue
            covered.update(range(a,d+1))
            work.append((sc,j,by[j],a,b,c,d))
    return sorted(work,reverse=True)
def explore(n,maxgroups,verification=None):
    start=time.time()
    m=original(n);w=Check(m,np.arange(1,88.01,.5));T=m.fk(w.F,True)
    V=np.array([t for t in itertools.product((-1.,0.,1.),repeat=3)if any(t)])
    V=V[np.argsort(np.linalg.norm(V,axis=1))]
    work=rank(m);ans=[];current=read(source(n)/n/'model.json')['clearance']
    gpu=Narrow(w)
    print(n,gpu.device,flush=True)
    check='--compare' in sys.argv
    benchmarks=[]
    for count,(prio,j,keys,a,b,c,d)in enumerate(work[:maxgroups]):
        recent=any(r[0]==keys[0] and r[1]<d and r[4]>a for r in current)
        if any(s in keys[0] for s in ['CLK','eye']):continue
        if count>=75:break
        ix=[w.idx[k]for k in keys];sl=slice((a-1)*2,(d-1)*2+1)
        fr=w.F[sl];par=m.j.index(m.parent[m.j[j]]);R=T[sl,par,:3,:3]
        g=ramp(a,b,fr[::2])*(1-ramp(c,d,fr[::2]))
        scale=np.interp(fr,fr[::2],g)[:,None]
        # Conservative short list of all meshes within 15 mm on each translation axis.
        extent=15
        low=w.lo[sl];high=w.hi[sl];l=low.min(0);h=high.max(0)
        pairs=[(i,u)for i in ix for u in np.flatnonzero(((h>l[i]-extent)&(l<h[i]+extent)).all(1))if w.j[u]!=j]
        if not pairs:continue
        ii,uu=np.array(pairs).T;left=low[:,ii]-high[:,uu];right=high[:,ii]-low[:,uu]
        X=w.T[sl];O=X[:,j]
        bottom=np.minimum.reduce([(O[:,1,:3]@m.geom[k][1].T).min(1)+O[:,1,3]for k in keys])
        if bottom.min()<.012:continue
        def hits(off,prev=None):
            if min(bottom+off[:,1])<.01:return
            ok=((left+off[:,None,:]<0)&(right+off[:,None,:]>0)).all(2)
            mat=np.zeros_like(ok)
            for ti,r in zip(*np.nonzero(ok)):
                i,u=pairs[r]
                A=O[ti];B=X[ti,w.j[u]]
                obj=w.obj(i);other=w.obj(u)
                obj.setTransform(fcl.Transform(A[:3,:3],A[:3,3]+off[ti]))
                other.setTransform(fcl.Transform(B[:3,:3],B[:3,3]))
                if fcl.collide(obj,other,w.request,fcl.CollisionResult()):
                    if prev is not None and not prev[:,r].any():return
                    mat[ti,r]=True
            return mat
        if bottom.min()<.02:continue
        params=[np.zeros(3)];offsets=[np.zeros((len(fr),3))]
        for radius in (.75,2.25,4.8,8.0):
            for p in V*radius:
                if np.linalg.norm(p)>(3.95 if recent else 8.5):continue
                off=(R@p)*scale
                if min(bottom+off[:,1])<.01 or np.linalg.norm(p)/(b-a)>3.7:continue
                params.append(p);offsets.append(off)
        if len(params)<2:continue
        previous=gpu.time
        args=(X,ii,uu,left,right,np.asarray(offsets))
        if verification is not None:
            raw=None
            for reduced in ([True,False] if count%2 else [False,True]):
                tick,byte=gpu.time,gpu.download
                cur=gpu.test(*args,compact=reduced)
                if raw is not None:assert np.array_equal(cur,raw),(n,count)
                raw=cur
                item=verification['compact' if reduced else 'original']
                item['seconds']+=gpu.time-tick
                item['bytes']+=gpu.download-byte
            verification['counts']+=cur.size
            predicted=cur
        else:predicted=gpu.test(*args,compact='--per-frame' not in sys.argv)
        before=predicted[0]
        if check and before.sum()>0:
            started=time.perf_counter()
            exact=np.stack([hits(o).sum(0)for o in offsets])
            elapsed=time.perf_counter()-started
            bench=dict(key=keys[0],trajectories=len(offsets),frames=len(fr),pairs=len(ii),
                cpu=elapsed,gpu=gpu.time-previous,exactCells=int(exact.size),
                differences=int(np.count_nonzero(exact!=predicted)),peak=int(np.abs(predicted-exact).max()),
                cpuContacts=int(exact.sum()),gpuContacts=int(predicted.sum()))
            print('compare',bench,flush=True)
            benchmarks.append(bench)
            if len(benchmarks)>=3:break
        whole=before>0;opts=[]
        for p,new in zip(params[1:],predicted[1:]):
            if np.any(new>before):continue
            loss=int(before.sum()-new.sum());removed=int(whole.sum()-(new>0).sum())
            if removed==0 and loss<3:continue
            merit=removed*18+loss-.25*np.linalg.norm(p)
            opts.append((float(merit),removed,loss,[keys[0],a,b,c,d,p.tolist()]))
        if opts and not check:
            opts.sort(reverse=True)
            ans.append([int(j),opts[:8]])
            print(n,count,j,opts[0],round(time.time()-start,2),flush=True)
            if verification is None:save(dest/(n+'.json'),ans)
        if len(ans)>=14:break
    stats=dict(device=gpu.device,part=n,calls=gpu.calls,jobs=gpu.jobs,seconds=gpu.time,benchmarks=benchmarks)
    gpu.release()
    if verification is not None:
        verification.update(jobs=gpu.jobs//2,device=gpu.device,part=n)
        return
    if check:
        save(folder/'benchmark.json',stats)
        return
    save(dest/(n+'-gpu.json'),stats)
    print('done',n,len(work),len(ans),time.time()-start,flush=True)
    save(dest/(n+'.json'),ans)
if __name__=='__main__':explore(sys.argv[1],int(sys.argv[2]))
