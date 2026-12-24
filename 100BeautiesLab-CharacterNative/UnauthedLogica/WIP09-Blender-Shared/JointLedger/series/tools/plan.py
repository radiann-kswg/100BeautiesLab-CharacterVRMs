# model -> plan.pkl    usage: plan.py <unit> <out.pkl>
import sys,pickle,importlib;sys.path[:0]=['bl','bl/bi'];from geo import *
u,out=sys.argv[1:3];M=importlib.import_module('u'+u);m=M.U();m.members();R=m.R;S=np.diag([.001,.001,.001,1.]);Si=np.diag([1000.,1000,1000,1])
dep=lambda f:f if f<=88 else (88 if f<118 else 206-f)
W={};lows=[]
DW={f:m.world(f) for f in range(1,89)};lo1=float(__import__('os').environ.get('LO1',DW[1][1]+m.tz-0));lo1=min(max(lo1,0),12.);hov=getattr(m,'hover',0.);z={f:lo1*(1-ss((f-1)/15))+hov*ss((f-1)/19)-DW[f][1] for f in DW}   # hover: a machine that floats keeps its height
for b in m.obj: W[b]=np.array([S@T([0,0,z[dep(f)]])@DW[dep(f)][0][b]@T([0,0,-m.dz])@Si for f in range(1,206)])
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
