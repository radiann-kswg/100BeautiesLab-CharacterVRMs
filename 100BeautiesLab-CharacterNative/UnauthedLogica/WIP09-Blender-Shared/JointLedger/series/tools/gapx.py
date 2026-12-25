# gapx.py <unit> [frame step] [json out]: parts further than 3 mm from the rest, by the exact distance between triangles
import sys,importlib,json,os;sys.path[:0]=['bl','bl/bi'];from model import *
import fcl
from multiprocessing import Pool
u=sys.argv[1];st=int(sys.argv[2]) if len(sys.argv)>2 else 4
from mend import build;m=build(u);GAP=3.;O={};V={}
for b,l in m.obj.items():
    q=[t for _,t in l if len(t)]
    if not q: continue
    v,t=unsoup(np.vstack(q))
    if len(t): g=fcl.BVHModel();g.beginModel(len(v),len(t));g.addSubModel(v,t);g.endModel();O[b]=fcl.CollisionObject(g);V[b]=v
B=list(O);lab=lambda b:m.lab.get(b,b)
def job(f):
    D=m.D(f);P={b:ap(D[b],V[b]) for b in B};lo=np.array([P[b].min(0) for b in B]);hi=np.array([P[b].max(0) for b in B])
    for b in B: O[b].setTransform(fcl.Transform(D[b][:3,:3],D[b][:3,3]))
    G=np.linalg.norm(np.maximum(0,np.maximum(lo[:,None]-hi[None],lo[None]-hi[:,None])),axis=2);par=list(range(len(B)));C={}
    def d(i,j):
        k=(min(i,j),max(i,j))
        if k not in C: r=fcl.DistanceResult();x=fcl.distance(O[B[i]],O[B[j]],fcl.DistanceRequest(True),r);C[k]=(max(0.,x),r.nearest_points)
        return C[k][0]
    def root(i):
        while par[i]!=i: i=par[i]
        return i
    I,J=np.where(np.triu(G<=GAP,1))
    for i,j in sorted(zip(I,J),key=lambda k:G[k]):
        if root(i)!=root(j) and d(i,j)<=GAP: par[root(i)]=root(j)
    S=collections.defaultdict(list);[S[root(i)].append(i) for i in range(len(B))];out=[]
    for g in sorted(S.values(),key=len)[:-1]:
        best=(1e9,0,0);gs=set(g)
        for i in g:
            for j in np.argsort(G[i]):
                if G[i,j]>=best[0]: break
                if j in gs: continue
                x=d(i,j)
                if x<best[0]: best=(x,i,int(j))
        out.append((round(best[0],1),lab(B[best[1]]),lab(B[best[2]]),len(g)))
    return f,out
if __name__=='__main__':
    fs=sorted(set(range(1,89,st))|{88})
    with Pool(4) as p: R=dict(p.imap_unordered(job,fs))
    mx=max([x[0] for r in R.values() for x in r],default=0);print(u,'frames',len(fs),'loose at',sum(bool(r) for r in R.values()),'max groups',1+max(len(r) for r in R.values()),'max gap',mx)
    for f in fs:
        if R[f]: print('  f%d'%f,R[f])
    if len(sys.argv)>3: json.dump({f:R[f] for f in fs},open(sys.argv[3],'w'),indent=0,ensure_ascii=False)
