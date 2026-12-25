"""Resolve assembled contact groups to named parts in representative poses."""
from clearance import *
def detail(folder,n):
    d=np.load(folder/(n+'.npz'));names=d['names'].tolist();bones=d['labels'].tolist()
    tag='7274IS'+n+'-Armored'
    kit=set(json.loads((W/'series16/Armored'/tag/'core.json').read_text())['gear'])
    report=json.loads((folder/('clearance-'+n+'.json')).read_text())
    b=d['bind'];T=d['motion'];geo={};obj={}
    def pick(g):
        return [i for i,k in enumerate(names) if bones[b[i]]==g[0] and ('kit' if k in kit else 'core' if k.startswith('Core_') else 'shell')==g[1]]
    results={}
    for case in report['intersections']:
        A=pick(case['a']);B=pick(case['b'])
        for j in A+B:
            if j in obj:continue
            v=geo[j]=d['v'+str(j)];f=d['f'+str(j)]
            mesh=fcl.BVHModel();mesh.beginModel(len(f),len(v))
            mesh.addSubModel(np.ascontiguousarray(v,dtype='d'),np.ascontiguousarray(f,dtype='i'));mesh.endModel()
            obj[j]=fcl.CollisionObject(mesh)
        for k in range(0,349,4):
            lim={}
            for j in A+B:
                m=T[k,b[j]];R=Rotation.from_matrix(m[:3,:3]).as_matrix();t=np.ascontiguousarray(m[:3,3])
                pts=geo[j]@R.T+t
                lim[j]=(pts.min(0),pts.max(0))
                obj[j].setTransform(fcl.Transform(R,t))
            for a in A:
                for c in B:
                    if (lim[a][1]<lim[c][0]).any() or (lim[c][1]<lim[a][0]).any():continue
                    if fcl.collide(obj[a],obj[c],fcl.CollisionRequest(),fcl.CollisionResult()):
                        results.setdefault(names[a]+' / '+names[c],[]).append(1+k//4)
    (folder/('mounts-'+n+'.json')).write_text(json.dumps(results))
    print(n,[(p,ts[0],ts[-1]) for p,ts in list(results.items())[:15]],flush=True)
if __name__=='__main__':
    for n in sys.argv[2:]:detail(Path(sys.argv[1]),n)
