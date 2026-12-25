# Two-bar link frame -> breast (pushes the chest plate forward).   usage: chestlink.py <seconds> <seed>
import sys;_a=sys.argv;sys.argv=['x','none'];os_=__import__('os');os_.environ['FQ']='bl/jnt/fq5.json';exec(open('bl/jnt/armlink3.py').read());sys.argv=_a
RB=2.5;NPH=24
def solve2(ai,bi,L,FR,wt=.12):
    E=[];K=[]
    for f in FR:
        X,P=world(f);a=ap(P['breast'],ai);b=ap(P['frame'],bi);e=elbows(a,b,L,P['frame']);ex=('breast','frame')
        cut=lambda s,t,c:t+(s-t)*max(0,1-c/np.linalg.norm(s-t))   # the end that enters its own part is not counted
        K.append([capcol(b,x,RB,ex)+capcol(x,a,RB,ex)+.35*(capcol(cut(x,b,9),x,RB,())+capcol(x,cut(x,a,9),RB,())) for x in e]);E.append((np.linalg.inv(P['frame'])@np.c_[e,np.ones(len(e))].T).T[:,:3])
    K=np.array(K);cost=K[0].copy();back=[]
    for i in range(1,len(FR)):
        dE=np.linalg.norm(E[i][:,None]-E[i-1][None],axis=2);t=cost[None]+wt*dE+.004*dE**2;j=t.argmin(1);back.append(j);cost=t[np.arange(NPH),j]+K[i]
    p=[int(cost.argmin())]
    for j in back[::-1]: p.append(int(j[p[-1]]))
    p=p[::-1];return float(cost.min()),p,float(sum(K[i][p[i]] for i in range(len(FR)))),[(FR[i],round(K[i][p[i]])) for i in range(len(FR)) if K[i][p[i]]>0]
if __name__=='__main__':
    from multiprocessing import Pool
    FR=[1,25,37,40,42,44,47,50,53,56,59,62,70,76,79,82,85,88];rng=np.random.default_rng(int(sys.argv[2]))
    A0=trimesh.sample.sample_surface(pc['breast'],3000,seed=1)[0];B0=trimesh.sample.sample_surface(pc['frame'],5000,seed=1)[0]
    [world(f) for f in FR];Da=lambda a,b:np.array([np.linalg.norm(ap(PO[f][1]['breast'],[a])[0]-ap(PO[f][1]['frame'],[b])[0]) for f in FR])
    def job(c): r=solve2(np.array(c[2]),np.array(c[3]),tuple(c[1]),FR);return (r[2]+.1*r[0],c[1],c[2],c[3],r[1],r[3])
    new=[]
    while len(new)<48:
        a=A0[rng.integers(len(A0))];b=B0[rng.integers(len(B0))]
        if np.linalg.norm(a-b)>45: continue
        d=Da(a,b)
        if d.max()>90 or d.min()<8: continue
        s=max(d.max()+2,60);new.append((0,[s/2,s/2],a.tolist(),b.tolist()))
    tA,tB=cKDTree(A0),cKDTree(B0);t0=time.time()
    with Pool(4) as p:
        cur=sorted(p.map(job,new),key=lambda x:x[0])[:10];print('first',[round(c[0]) for c in cur],round(time.time()-t0))
        while time.time()-t0<float(sys.argv[1]):
            new=[]
            for c in cur[:5]*4:
                sc=rng.choice([4,10,20]);a=A0[tA.query(np.array(c[2])+rng.normal(0,sc,3))[1]];b=B0[tB.query(np.array(c[3])+rng.normal(0,sc,3))[1]];d=Da(a,b);dl=rng.normal(0,6);s=max(d.max()+2,sum(c[1])+rng.normal(0,5));L=[s/2+dl,s/2-dl]
                if abs(2*dl)>d.min()-2 or d.max()>95: continue
                new.append((0,L,a.tolist(),b.tolist()))
            cur=sorted(cur+p.map(job,new),key=lambda x:x[0])[:10]
    for c in cur[:4]: print('%.0f'%c[0],np.round(c[1]),'breast',np.round(c[2]),'frame',np.round(c[3]),c[5])
    json.dump(cur,open('bl/jnt/chestlink-local.json','w'))
