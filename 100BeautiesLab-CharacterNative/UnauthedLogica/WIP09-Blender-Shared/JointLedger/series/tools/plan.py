# model -> plan.pkl    usage: plan.py <unit> <out.pkl>
import sys,pickle,importlib;sys.path[:0]=['bl','bl/bi'];from geo import *
u,out=sys.argv[1:3];from mend import build;m=build(u);R=m.R;S=np.diag([.001,.001,.001,1.]);Si=np.diag([1000.,1000,1000,1])
dep=lambda f:f if f<=88 else (88 if f<118 else 206-f)
W={};lows=[]
DW={f:m.world(f) for f in range(1,89)};lo1=float(__import__('os').environ.get('LO1',DW[1][1]+m.tz-0));lo1=min(max(lo1,0),12.);hov=getattr(m,'hover',0.);z={f:lo1*(1-ss((f-1)/15))+hov*ss((f-1)/19)-DW[f][1] for f in DW}   # hover: a machine that floats keeps its height
# core: the whole machine is moved so that its smallest ball sits on the fixed centre (0,0,174.7); the shift is gone by frame 13 and comes back the same way
def ball(P):
    from scipy.spatial import ConvexHull
    P=P[ConvexHull(P).vertices];c=(P.min(0)+P.max(0))/2
    for i in range(20000): d=P-c;j=(d*d).sum(1).argmax();c=c+d[j]/(i+2)
    from scipy.optimize import linprog
    for r_ in(1.,.2,.04,.008):        # small steps of the exact problem
        d=P-c;l=np.linalg.norm(d,axis=1);x=linprog([0,0,0,1],A_ub=np.c_[-d/l[:,None],-np.ones(len(P))],b_ub=-l,bounds=[(-r_,r_)]*3+[(0,None)]).x;c2=c+x[:3]
        if np.linalg.norm(P-c2,axis=1).max()<l.max(): c=c2
    return c,np.linalg.norm(P-c,axis=1).max()
P1=np.vstack([ap(DW[1][0][b],t.reshape(-1,3)) for b,l in m.obj.items() for _,t in l if len(t)])+[0,0,z[1]];c1,r1=ball(P1);shift=np.array([0,0,174.7])-c1;print('core ball radius %.2f'%r1,'from the fixed centre before %.2f'%np.linalg.norm(P1-[0,0,174.7],axis=1).max(),'shift',shift.round(2),'floor %.2f'%(P1[:,2].min()+shift[2]))
sh={f:shift*(1-ss((f-1)/12)) for f in DW}
for b in m.obj: W[b]=np.array([S@T(sh[dep(f)])@T([0,0,z[dep(f)]])@DW[dep(f)][0][b]@T([0,0,-m.dz])@Si for f in range(1,206)])
bones=[];meshes=[]
src={b:{n:v for n,v,t in R.bm[b]} for b in R.objs}
for b,l in m.obj.items():
    if b not in R.objs:
        P=np.vstack([t.reshape(-1,3) for _,t in l]);bones.append(dict(name=b,parent=m.bpar.get(b,R.bones[m.body[b]]['parent'] if b in m.body else 'chest'),head=(np.asarray(m.bhead.get(b,(P.min(0)+P.max(0))/2))+[0,0,m.dz])/1000))
for b in R.objs:
    orig={n:(v,t) for n,v,t in R.bm[b]};cur=collections.defaultdict(list) if 0 else {}
    for n,t in m.obj.get(b,[]): cur.setdefault(n,[]).append(t)
    for n,(v,t) in orig.items():
        c=cur.pop(n,None);X=m.X88[b]
        if c is not None and len(c)==1 and len(c[0])==len(t) and np.allclose(c[0],ap(X,np.asarray(v))[np.asarray(t)]): continue
        q=np.vstack(c) if c else np.zeros((0,3,3));v2,t2=unsoup(q);iX=np.linalg.inv(X);meshes.append(dict(obj=n,keep=True,bone=b,v=ap(iX,v2)/1000 if len(v2) else v2,t=t2))
for b,l in m.obj.items():
    if b in R.objs: continue
    for n,t in l:
        if (b,n) in m.kind: continue
        v2,t2=unsoup(t);meshes.append(dict(obj=n,name='%s | %s'%(b,n),bone=b,v=(v2+[0,0,m.dz])/1000,t=t2))
for (b,n),k in m.kind.items():
    t=[x for q,x in m.obj[b] if q==n][0];v2,t2=unsoup(t);iX=np.linalg.inv(m.X88[b]) if b in R.objs else T([0,0,m.dz]);meshes.append(dict(obj=k[1:] if k[0]=='=' else None,name=n,bone=b,v=ap(iX,v2)/1000,t=t2,kind=k,smooth=True))
print('world shift of the standing pose',{b:float(np.abs(W[b][87]-np.eye(4)).max()) for b in list(W)[:1]},'max |W88-1|',max(float(np.abs(W[b][87]-np.eye(4)).max()) for b in W))
stand={b:(np.linalg.inv(R.A)@S@T([0,0,m.dz])@m.X88[b]@Si@R.A)@R.bones[b]['rest'] for b in R.objs}
local={n:np.array([R.local(n,f) for f in range(1,206)]) for n in R.order}
pickle.dump(dict(W=W,stand=stand,local=local,bones=bones,meshes=meshes,lo1=lo1),open(out,'wb'));print('bones',len(bones),'meshes',len(meshes),'lo1',lo1)
pickle.dump(dict(W={b:W[b] for b in W},names={b:m.lab.get(b,b) for b in W}),open(out.replace('.pkl','-W.pkl'),'wb'))
