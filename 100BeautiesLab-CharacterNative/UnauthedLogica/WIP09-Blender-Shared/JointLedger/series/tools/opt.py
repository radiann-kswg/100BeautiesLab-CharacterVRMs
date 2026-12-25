import sys,time,json;sys.path[:0]=['bl','bl/bi'];from model import *
import u182
m=u182.U();m.members(False);seed=int(sys.argv[1]);T_=float(sys.argv[2]);rng=np.random.default_rng(seed);nm=lambda b:m.lab.get(b,b);ix={'1':'LF','0':'RF','3':'LH','2':'RH'}
# light copies: big parts thinned is not needed, only skip tiny ornaments
def grp(b):
    n=nm(b)
    if n.startswith('group'): return ix[n[5]]
    if n[-2:] in('LF','RF','LH','RH'): return 'arch' if n.startswith('Bar') else n[-2:]
    if n.startswith(('Seat no','Chin','Cheek')): return 'chest'
    if 'ack' in n: return 'pack'
    if n.startswith(('hip beam','front block','Prow')): return 'arch'
    if n=='brow': return 'head'
    if n[0] in 'LR' and n[1]==' ' or n.startswith(('Seat L','Seat R','Sleeve')): return 'arm'+(n[5] if n.startswith('Seat') else n[-1] if n.startswith('Sleeve') else n[0])
    if n in('collar','neck'): return 'head'
    if n.startswith(('Stub','spine')): return 'spine'
    if n.startswith('Ring'): return 'ring'
    return 'frame'
G={b:grp(b) for b in m.obj};PV={b:np.vstack([t.reshape(-1,3) for _,t in l if len(t)]) for b,l in m.obj.items() if any(len(t) for _,t in l)}
PV={b:v[trimesh.convex.convex_hull(v).vertices.shape[0]*0:] for b,v in PV.items()};PV={b:np.asarray(trimesh.convex.convex_hull(v).vertices) if len(v)>8 else v for b,v in PV.items()};m.cm()
def ev(c,full=False):
    c=dict(c);c['pr']=(c.pop('pr0'),c.pop('pr1'));m.c.update(c)
    try: D=m.D(1)
    except Exception: return 1e9
    r=sum(max(0,np.linalg.norm(ap(D[b],v)-[0,0,m.Z0],axis=1).max()-174.6)*4 for b,v in PV.items());h=m.hits(D,.8);o=collections.defaultdict(float)
    for (a,b),v in h.items():
        if G[a]!=G[b]: o[tuple(sorted((G[a],G[b])))]+=min(v,40)
    return (r+sum(o.values()),round(r),dict(sorted(o.items(),key=lambda x:-x[1]))) if full else r+sum(o.values())
K=dict(azc=3,lat=3,tilt=4,rb=2,headz=4,up=6,low=6,fx=2,lx=2,cheek=3,chy=5,chz=6,cht=5,chin=5,pky=5,pkz=6,pkt=5,pkl=5,podx=3,podz=6,pody=4,hx=5,hz=5,fbz=8,fby=8,ring=6,ringz=10,spz=12,spx=6,stz=12,fore=4,pr0=6,pr1=6,prz=5)
m.c['pr0'],m.c['pr1']=m.c['pr'];x={k:m.c[k] for k in K};x.update(json.load(open('bl/bi/out/best.json')));SC=float(sys.argv[3]) if len(sys.argv)>3 else 1.;t0=time.time();e=ev(x);print('start',ev(x,True),'t',round((time.time()-t0)/2,2),flush=True)
n=0
while time.time()-t0<T_:
    ks=rng.choice(list(K),rng.integers(1,4),replace=False);y=dict(x)
    for k in ks: y[k]=x[k]+rng.normal()*K[k]*SC
    y['headz']=max(-172,min(-150,y['headz']));y['pr0']=min(60,max(0,y['pr0']));y['pr1']=min(60,max(0,y['pr1']));y['chin']=max(20,min(75,y['chin']));y['pkl']=max(20,min(75,y['pkl']));y['fore']=min(y['fore'],116);n+=1;v=ev(y)
    if v<e: x,e=y,v
print(n,'end',ev(x,True));print(json.dumps({k:round(v,1) for k,v in x.items()}))
