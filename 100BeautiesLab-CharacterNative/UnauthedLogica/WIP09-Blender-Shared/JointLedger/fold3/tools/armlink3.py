# Two-bar shoulder link: ball on the breast wing (B) -> elbow -> ball on the pauldron (A).  DP over the elbow angle.   usage: armlink2.py scan|final
exec(open('bl/jnt/armlink.py').read().split("bases={")[0]);C=Full()
import time;RB=3.0;NPH=24
WS=pc['breast strip'];ws,wf=trimesh.sample.sample_surface(WS,1200,seed=1);ws=ws+WS.face_normals[wf]*0
def world(f):
    X,P=PO[f] if f in PO else full(q,f);PO[f]=(X,P);[C.cm.set_transform(b,x) for b,x in X.items()]
    for k,x in P.items(): C.cm.set_transform(k,x);C.cm.set_transform(k+' R',MX4@x@MX4)
    return X,P
FC=trimesh.collision.CollisionManager
def capcol(a,b,r,ex):
    m=trimesh.creation.cylinder(radius=r,segment=np.array([a,b]),sections=8);h,n,d=C.cm.in_collision_single(m,return_names=True,return_data=True);dp={}
    for c in d:
        o=[z for z in c.names if z!='__external'][0]
        if o not in ex: dp[o]=max(dp.get(o,0),c.depth)
    return sum(v+3 for v in dp.values() if v>.5)
def elbows(a,b,L,Pw):
    L1,L2=(L,L) if np.isscalar(L) else L   # L1 wing-side bar, L2 arm-side bar
    n=a-b;d=np.linalg.norm(n);n/=d;s1=(L1*L1-L2*L2+d*d)/(2*d);h=np.sqrt(max(L1*L1-s1*s1,0));z=Pw[:3,1];u=z-(z@n)*n
    if np.linalg.norm(u)<.15: z=Pw[:3,2];u=z-(z@n)*n
    u/=np.linalg.norm(u);v=np.cross(n,u);ph=np.arange(NPH)*2*np.pi/NPH;return b+n*s1+h*(np.cos(ph)[:,None]*u+np.sin(ph)[:,None]*v)
def solve(ai,bi,L,FR,wt=.12):
    E=[];K=[]
    for f in FR:
        X,P=world(f);a=ap(X[pa],ai);b=ap(P['breast strip'],bi);e=elbows(a,b,L,P['breast strip']);k=[]
        for x in e:
            s=lambda p,q_,c=10:p+(q_-p)*c/np.linalg.norm(q_-p)
            k.append(capcol(b,x,RB,('breast strip',pa))+capcol(x,a,RB,('breast strip',pa))+.5*capcol(s(b,x,12),s(a,x,12) if False else x,RB,())*0)
        E.append((np.linalg.inv(P['breast strip'])@np.c_[e,np.ones(len(e))].T).T[:,:3]);K.append(k)
    K=np.array(K);n=len(FR);cost=K[0].copy();back=[]
    for i in range(1,n):
        dE=np.linalg.norm(E[i][:,None]-E[i-1][None],axis=2);t=cost[None]+wt*dE+.004*dE**2;j=t.argmin(1);back.append(j);cost=t[np.arange(NPH),j]+K[i]
    p=[int(cost.argmin())]
    for j in back[::-1]: p.append(int(j[p[-1]]))
    p=p[::-1];return cost.min(),p,sum(K[i][p[i]] for i in range(n)),[(FR[i],round(K[i][p[i]])) for i in range(n) if K[i][p[i]]>0]

def names(ai,bi,L,p,FR):
    out=collections.defaultdict(list)
    for f,j in zip(FR,p):
        X,P=world(f);a=ap(X[pa],ai);b=ap(P['breast strip'],bi);x=elbows(a,b,L,P['breast strip'])[j]
        for nm,(s,e) in (('bar1',(b,x)),('bar2',(x,a))):
            m=trimesh.creation.cylinder(radius=RB,segment=np.array([s,e]),sections=8);h,n,d=C.cm.in_collision_single(m,return_names=True,return_data=True);dp={}
            for c in d:
                o=[z for z in c.names if z!='__external'][0]
                if o not in ('breast strip',pa): dp[o]=max(dp.get(o,0),c.depth)
            for o,v in dp.items():
                if v>.5: out[nm,o if o not in REST else lab3(o)].append((f,round(v,1)))
    return {k:(max(v for _,v in l),l[0][0],l[-1][0],len(l)) for k,l in out.items()}
if __name__=='__main__' and sys.argv[1]=='local':
    from multiprocessing import Pool
    FR=[1,7,13,28,40,43,46,49,52,55,58,61,64,67,70,73,76,79,82,88];top=json.load(open('bl/jnt/armlink-scan.json'))[:5];rng=np.random.default_rng(int(sys.argv[3]));tA,tB=cKDTree(sp),cKDTree(ws)
    cur=[(o[0]+.3*o[1],[o[2],o[2]],o[3],o[4],None) for o in top];cur=[(1e9,)+c[1:] for c in cur]
    def dr(a,b): d=np.array([np.linalg.norm(ap(PO[f][0][pa],[a])[0]-ap(PO[f][1]['breast strip'],[b])[0]) for f in FR]);return d.min(),d.max()
    def job(c):
        _,L,a,b,_=c;r=solve(np.array(a),np.array(b),tuple(L),FR);return (r[2]+.1*r[0],L,a,b,r[1])
    [world(f) for f in FR];t0=time.time()
    with Pool(4) as p:
        cur=p.map(job,cur)
        while time.time()-t0<float(sys.argv[2]):
            new=[]
            for c in sorted(cur,key=lambda x:x[0])[:4]*4:
                sc=rng.choice([4,10,18]);a=sp[tA.query(np.array(c[2])+rng.normal(0,sc,3))[1]];b=ws[tB.query(np.array(c[3])+rng.normal(0,sc,3))[1]];mn,mx=dr(a,b);dl=rng.normal(0,8);s=max(mx+2,sum(c[1])+rng.normal(0,4));L=[s/2+dl,s/2-dl]
                if abs(L[0]-L[1])>mn-2 or mx>125: continue
                new.append((0,L,a.tolist(),b.tolist(),None))
            cur=sorted(cur+p.map(job,new),key=lambda x:x[0])[:8]
        for c in cur[:4]: print('%.0f'%c[0],np.round(c[1]),'arm',ap(Rp,[c[2]])[0].round(),'wing',np.round(c[3]),names(np.array(c[2]),np.array(c[3]),tuple(c[1]),c[4],FR))
    json.dump(cur,open('bl/jnt/armlink-local.json','w'))
