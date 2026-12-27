"""Build clearance candidates, then reopen VRM and check every displaced group."""
from contact import *
from verify import check
from scipy.spatial import ConvexHull
from collections import defaultdict
import shutil,time
here=Path(__file__).resolve().parent
out=Path(os.environ.get('REVISED',here/'Models'))
def rules(n):
    return read(here/'Paths'/(n+'.json'))
def write(m,n,paths):
    F=np.arange(1,206);t=np.minimum(F,206-F)
    T=m.fk(F,True)
    d=read(next((base/n).glob('*-motion.json')))
    r=read(base/n/'model.json')
    delta=defaultdict(lambda:np.zeros((205,3)))
    for key,a,b,c,e,p,*coord in paths:
        node=m.j[m.geom[key][0]]
        g=ramp(a,b,t)*(1-ramp(c,e,t))
        v=np.array(p)*g[:,None]
        if coord and coord[0]=='world':
            parent=m.j.index(m.parent[node])
            v=np.einsum('tji,tj->ti',T[:,parent,:3,:3],v)
        delta[node]+=v
    deploy,roll=m.doc['animations']
    for node,off in delta.items():
        name=m.nodes[node]['name']
        q=sample(m,deploy,node,'translation')
        old=m.get(q['output'])
        a=(old+off*.001).astype('<f4')
        assert not np.any(off[87:118])
        q['output']=m.put(a)
        if np.any(off[0]):sample(m,roll,node,'translation')['output']=m.put(a[:1])
        track,=[i for i in d['tracks'] if i['bone']==name and not i['rotation']]
        track['data']=(a.astype(float)*[-1,1,1]).round(10).ravel().tolist()
    folder=out/n;folder.mkdir(exist_ok=True,parents=True)
    dst=folder/m.path.name
    m.write(dst)
    mo=folder/next((base/n).glob('*-motion.json')).name
    save(mo,d)
    ro=next((base/n).glob('*-roll.json'));shutil.copyfile(ro,folder/ro.name)
    r.update(parentDetail16=r['sha256'],sha256=digest(dst),motion=digest(mo),clearance=paths)
    save(folder/'model.json',r)
    return check(folder)
def affected(m,paths):
    ids={m.j[m.geom[k][0]] for k,*_ in paths}
    for _ in range(len(m.j)):
        d=ids|{c for i in ids for c in m.nodes[i].get('children',[])}
        if d==ids:break
        ids=d
    return [k for k,(j,v,ix)in m.geom.items() if m.j[j]in ids]
def ranges(arr,step):
    out=[]
    if not arr:return out
    for a in np.split(arr,np.where(np.diff(arr)>1.01/step)[0]+1):
        out.append([float(a[0]),float(a[-1]),len(a)])
    return out
def audit(m,r,paths,step):
    keys=affected(m,paths)
    changed=set(m.geom[k][0]for k in keys)
    assert m.doc['meshes']==r.doc['meshes'] and m.doc['skins']==r.doc['skins'] and m.doc['nodes']==r.doc['nodes']
    P=m.fk(np.arange(1,206));Q=r.fk(np.arange(1,206))
    assert np.array_equal(P[87:118],Q[87:118])
    assert np.array_equal(P[:,[j for j in range(len(m.j))if j not in changed]],Q[:,[j for j in range(len(m.j))if j not in changed]])
    v0=m.points(1);v1=r.points(1)
    if not np.array_equal(v0,v1):
        # An interior change is admissible only if the floor support is identical in all directions.
        h0=ConvexHull(v0);h1=ConvexHull(v1)
        assert np.array_equal(v0[h0.vertices],v1[h1.vertices])
        assert np.array_equal(Q[0],Q[-1]) or abs(Q[0]-Q[-1]).max()<1e-3
    mask=np.zeros(204*step+1,dtype=bool)
    F=1+np.arange(204*step+1)/step
    t=np.minimum(F,206-F)
    for k,a,b,c,d,*_ in paths:mask|=(t>=a)&(t<=d)
    F=F[mask]
    print(m.n,step,len(F),len(keys),'test',flush=True)
    old,new=[sweep(u,keys,F,step=100) for u in [m,r]]
    newpairs=[list(k)for k in new if k not in old]
    worse=[[a,b,len(old.get((a,b),[])),len(v)] for (a,b),v in new.items() if len(v)>len(old.get((a,b),[]))]
    lo=1e8;delta=0
    for start in range(0,len(F),100):
        fs=F[start:start+100];W=r.fk(fs);Z=m.fk(fs)
        for k in keys:
            j,v,_=m.geom[k]
            move=np.linalg.norm(W[:,j,:3,3]-Z[:,j,:3,3],axis=1)
            delta=max(delta,float(move.max()))
            lo=min(lo,float(((W[:,j,1,:3]@v.T).min(1)+W[:,j,1,3]).min()))
    def listing(q):return [[a,b,ranges(v,step)]for (a,b),v in q.items()]
    return dict(id=m.n,source=digest(m.path),model=digest(r.path),step=1/step,frames=ranges(F.tolist(),step),keys=keys,
        meshes=len(m.geom),unchangedNormal=True,identicalCoreHull=True,stroke_mm=delta,minChangedY=lo,
        baseline=counts(old),candidate=counts(new),newPairs=newpairs,longer=worse,before=listing(old),after=listing(new))
def run(n,step):
    p=rules(n);m=Model(n)
    proof=write(m,n,p)
    q=audit(Model(n),Model(n,out),p,step)
    q['clipCheck']=proof
    save(out/n/'audit.json',q)
    assert not q['newPairs'] and not q['longer'] and q['minChangedY']>=0 and q['candidate'][1]<q['baseline'][1]
    print(n,q['baseline'],q['candidate'],q['newPairs'][:5],q['longer'][:3],round(q['minChangedY'],4),flush=True)
if __name__=='__main__':
    for n in sys.argv[2:]:run(n,int(sys.argv[1]))

