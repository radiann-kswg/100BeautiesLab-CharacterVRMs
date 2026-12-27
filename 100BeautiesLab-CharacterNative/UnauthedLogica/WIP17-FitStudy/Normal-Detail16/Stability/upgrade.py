"""Apply the selected parent-local offsets to a separate WIP. Reopen the result and compare every displaced mesh."""
from pathlib import Path
import sys,os,shutil,time
here=Path(__file__).resolve().parent
base=Path(os.environ.get('NORMAL16',here.parent))
sys.path.insert(0,str(base/'Mechanics'))
import revise
from revise import Model,read,save,digest,check,np,ranges,Check,defaultdict,counts,ramp,sample
src=base/'Mechanics/Models'
out=Path(os.environ.get('STABLE_OUT',here/'Models'))
def make(n,paths):
    m=Model(n,src)
    guarded=read(here/'rigidPairs.json').get(n,{}).get('parentChanges',[])
    moved={m.nodes[m.j[m.geom[k][0]]]['name'] for k,*_ in paths}
    assert not moved.intersection(k for pair in guarded for k in pair)
    # Reuse the binary and deployment writer with the previous round as input.
    oldbase,olddst=revise.base,revise.out
    try:
        revise.base,revise.out=src,out
        proof=revise.write(m,n,paths)
    finally:
        revise.base,revise.out=oldbase,olddst
    meta=read(out/n/'model.json')
    prev=read(src/n/'model.json')
    meta.update(parentDetail16=prev['parentDetail16'],parentMechanics=prev['sha256'],priorClearance=prev['clearance'])
    save(out/n/'model.json',meta)
    return proof
def validate(n,paths,step=32):
    m=Model(n,src);r=Model(n,out)
    spans=defaultdict(list)
    for k,a,b,c,d,x in paths:
        j=m.geom[k][0]
        assert not m.nodes[m.j[j]].get('children') and 1<=a<b<=c<d<=88
        spans[j].append((a,d))
    assert m.nodes==r.nodes and m.doc['skins']==r.doc['skins']and m.doc['meshes']==r.doc['meshes']
    assert r.bin[:len(m.bin)]==m.bin and m.doc['animations'][1]==r.doc['animations'][1]
    P=m.fk(np.arange(1,206));Q=r.fk(np.arange(1,206))
    assert np.array_equal(P[87:118],Q[87:118]) and np.array_equal(P[[0,-1]],Q[[0,-1]])
    allowed=np.zeros(P.shape[:2],bool)
    F=np.arange(1,206);f=np.minimum(F,206-F)
    for j,rs in spans.items():
        for a,d in rs:allowed[:,j]|=(f>a)&(f<d)
    assert np.array_equal(P[~allowed],Q[~allowed])
    delta=np.linalg.norm(Q[:,:,:3,3]-P[:,:,:3,3],axis=2)
    assert np.array_equal(P[:,:,:3,:3],Q[:,:,:3,:3])
    keys=[k for k,(j,v,i)in m.geom.items()if j in spans]
    # Compare on the union of the affected windows. Unmoved pairs in a window are identical.
    F=np.arange(step,205*step+1)/step;t=np.minimum(F,206-F)
    mask={j:np.logical_or.reduce([(t>=a)&(t<=d)for a,d in rs]) for j,rs in spans.items()}
    groups=defaultdict(list)
    for i,f in enumerate(F):
        active=tuple(j for j in mask if mask[j][i])
        if active:groups[active].append(f)
    cache={};lo=1e6;mins={};hit=[]
    for model in [m,r]:
        found=defaultdict(list)
        for js,frames in groups.items():
            moving=[k for k in keys if m.geom[k][0]in js]
            for i in range(0,len(frames),144):
                w=Check(model,np.array(frames[i:i+144]));w.cache=cache
                for (k,u),ts in w.query(moving).items():
                    found[tuple(sorted((k,u)))].extend(ts)
                if model is r:
                    for k in moving:
                        j,v,_=r.geom[k];M=w.T[:,j,1]
                        y=float(((M[:,:3]@v.T).min(1)+M[:,3]).min())
                        lo=min(lo,y);mins[k]=min(mins.get(k,1e6),y)
        hit.append(found)
    before,after=hit
    def listing(d):return [[a,b,ranges(sorted(t),step)]for (a,b),t in sorted(d.items())]
    more=[[a,b,len(before.get((a,b),[])),len(ts)] for (a,b),ts in after.items() if len(ts)>len(before.get((a,b),[]))]
    new=[[a,b]for a,b in after if (a,b)not in before]
    return dict(id=n,previous=digest(m.path),sha=digest(r.path),step=1/step,keys=keys,meshes=len(m.geom),paths=paths,
        normalAndClosedExact=True,rollUnchanged=True,maxOffset=float(delta.max()),minY=lo,minimum=mins,
        before=counts(before),after=counts(after),new=new,longer=more,original=listing(before),residual=listing(after))
def run(n,step,prune):
    paths=read(here/'Paths'/(n+'.json'))
    start=time.time()
    for _ in range(len(paths)+1):
        assert paths
        proof=make(n,paths)
        q=validate(n,paths,step)
        print(n,len(paths),q['before'],q['after'],q['longer'][:5],q['minY'],round(time.time()-start,1),flush=True)
        if not q['longer'] and q['minY']>=0:
            assert q['after'][1]<q['before'][1]
            q['clipCheck']=proof
            save(out/n/'audit.json',q)
            if prune:save(here/'Paths'/(n+'.json'),paths)
            break
        if not prune:raise ValueError('clearance regression')
        m=Model(n,src)
        excluded=set(m.geom[k][0] for a,b,*_ in q['longer'] for k in [a,b])
        excluded.update(m.geom[k][0] for k in q['minimum'] if q['minimum'][k]<0)
        paths=[v for v in paths if m.geom[v[0]][0] not in excluded]
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),'--prune' in sys.argv)
