# Fold v2 (closed legs) = fold2.py with FOLD_OUT mm of extra room between the folded legs and the pocketed leg solids (FOLD_LEGS) in every contact test.
# Fold v2 = fold.py (legs turn over) + more turning joints (TURNS below: plates and the stay arm swing on a hinge of their parent).
# Fold variant of the joint ledger: each leg (hip drive + axle, one rigid unit) turns over about a transverse shaft on its parent
# and slides along it; the wheel stays on the axle through the whole motion.  Everything else comes from build.py's plan.
# usage: python fold.py <rig_src.pkl> <plan.pkl from build.py> <out plan.pkl>      (FOLD_OPT=1 searches direction and timing)
import sys,os,numpy as np,pickle,json,trimesh,collections
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
rig,pin,out=sys.argv[1:4];R=Rig(rig);P0=pickle.load(open(pin,'rb'));Pm=pickle.load(open(pin.replace('.pkl','-motion.pkl'),'rb'))
F=list(range(1,89));Xc={f:R.xf(f) for f in F};X1=Xc[1];Xv=Pm['Xn'];OFFv=Pm['OFF']
def T(v): M=np.eye(4);M[:3,3]=v;return M
def rotx(P,a): M=np.eye(4);M[:3,:3]=Ro.from_rotvec([a,0,0]).as_matrix();return T(P)@M@T(-np.array(P))
def ss(x): x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
def prog(w,f): return float(ss((f-w[0])/(w[1]-w[0])))
def V(b): return np.vstack([v for _,v,_ in R.bm[b]])
lab=lambda b:R.bm[b][0][0].replace('V2_','').replace('LTI_','').replace('L bit lamp0','L wheel').replace('R bit lamp0','R wheel')
OUTX=float(os.environ.get('FOLD_OUT','0'))
LEG={'L':('Guide020','Guide019','Guide018'),'R':('Guide017','Guide016','Guide015')};LEGB=sum(LEG.values(),());PAR=os.environ.get('FOLD_PARENT','Guide022')
if os.environ.get('FOLD_LEGS'):
    LP=pickle.load(open(os.environ['FOLD_LEGS'],'rb'))['parts']
    for b,(n,v,t) in LP.items():
        R.bm[b]=[(n,v,t)];R.cm.remove_object(b);R.cm.add_object(b,trimesh.Trimesh(v,t,process=False))
ARM=[b for b in R.objs if b.startswith('Arm181')];BODY=[b for b in R.objs if b not in ARM];VV={b:V(b) for b in R.objs}
cw={s:(lambda w:(w.min(0)+w.max(0))/2)(VV[LEG[s][2]]) for s in 'LR'}      # wheel centre in the standing pose
def pivot(s,phi1):
    h,a,w=LEG[s];c=cw[s];aa=X1[w][:3,3];ep=X1[PAR][:3,3];M=Ro.from_rotvec([phi1,0,0]).as_matrix()[1:,1:]-np.eye(2)
    yz=c[1:]+np.linalg.solve(M,(ep-aa)[1:]);return np.array([0,yz[0],yz[1]])
def legs(X,f,sg,ws,wf):
    phi1=sg*np.pi;out={}
    for s in 'LR':
        h,a,w=LEG[s];Pv=pivot(s,phi1);ep=X[PAR][:3,3];u=1-prog(ws,f);sig=(X1[h][0,3]-X1[PAR][0,3]+(OUTX if s=='L' else -OUTX))*u;phi=phi1*(1-prog(wf,f))
        Xh=T(ep+[sig,0,0])@rotx(Pv,phi);c=cw[s];cc=(Xh@np.r_[c,1])[:3];dl=(X1[w][0,3]-X1[h][0,3]-(OUTX if s=='L' else -OUTX))*u
        if s=='R': Xh=T(NEST(sg)*u)@Xh          # the two hip drives nest face to face in the core: keep their source offset (under 1 mm)
        out[h]=Xh;out[a]=Xh;out[w]=T([ep[0]+sig+dl,cc[1]-c[1],cc[2]-c[2]])
    return out
_nest={}
def NEST(sg):
    if sg not in _nest:
        hL,hR=LEG['L'][0],LEG['R'][0];M=Ro.from_rotvec([sg*np.pi,0,0]).as_matrix();_nest[sg]=M@((X1[hR][:3,3]-X1[hL][:3,3])*[0,1,1])
    return _nest[sg]
LED=Pm['L'];LPAR={c:p for c,p,_,_ in LED}
def subtree(r): return [r]+sum([subtree(c) for c,p in LPAR.items() if p==r],[])
# root bone, hinge axis, hinge point in the standing pose (mm), turn (deg, standing -> core), window (frames, core side first)
TURNS=json.load(open(os.environ['FOLD_TURNS'])) if os.environ.get('FOLD_TURNS') else []
def rota(P,ax,a): M=np.eye(4);M[:3,:3]=Ro.from_rotvec(a*np.array(ax,float)).as_matrix();return T(P)@M@T(-np.array(P))
def turn(X,f,t):
    r=t['root'];p=LPAR[r];u=1-prog(t['win'],f);Xr=X[p]@np.linalg.inv(Xc[88][p])@T(np.array(t['axis'],float)*t.get('slide',0.0)*u)@rota(t['point'],t['axis'],np.radians(t['deg'])*u)@Xc[88][r]
    D=Xr@np.linalg.inv(X[r]);return {b:D@X[b] for b in subtree(r)}
def allX(sg,ws,wf,plant=True,turns=None):
    Xn={};G={}
    for f in F:
        X=dict(Xv[f]);X.update(legs(X,f,sg,ws,wf))
        for t in (TURNS if turns is None else turns): X.update(turn(X,f,t))
        Xn[f]=X
    # wheels stay planted: the body swings over them (same shift for every part); then the ground rule
    yw={f:(Xn[f][LEG['L'][2]]@np.r_[cw['L'],1])[1] for f in F};low={}
    for f in F:
        gy=(yw[1]+(yw[88]-yw[1])*prog((1,88),f)-yw[f]) if plant else 0.0
        low[f]=min((VV[b]@Xn[f][b][:3,:3].T+Xn[f][b][:3,3])[:,2].min() for b in R.objs);G[f]=np.array([0,gy,0.])
    for f in F:
        G[f][2]=low[1]+(low[88]-low[1])*(f-1)/87-low[f]
        for b in R.objs: Xn[f][b]=T(G[f])@Xn[f][b]
    return Xn,G
def quick(X,fs,th=1.0):
    n=0;ds=0.0
    for f in fs:
        for b in R.objs: R.cm.set_transform(b,X[f][b])
        hit,data=R.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
        for c in data:
            k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
        v=[x for x in dep.values() if x>=th];n+=len(v);ds+=sum(v)
    return ds+2*n,n,round(ds)
wj=out.replace('.pkl','-win.json')
if os.environ.get('FOLD_OPT'):
    fo=list(range(2,88,3));res=[]
    for sg in (1,-1):
        for ws in ((2,12),(2,8)):
            for wf in ((10,30),(6,26),(8,28),(4,22),(6,30),(10,26)):
                sc=quick(allX(sg,ws,wf)[0],fo);res.append((sc,sg,ws,wf));print(sc,sg,ws,wf,flush=True)
    res.sort(key=lambda r:r[0][0]);sc,sg,ws,wf=res[0];json.dump(dict(sg=sg,ws=ws,wf=wf),open(wj,'w'));print('best',res[0])
W=json.load(open(wj));sg,ws,wf=W['sg'],tuple(W['ws']),tuple(W['wf']);Xn,G=allX(sg,ws,wf)
# ---- checks: standing pose identical; core pose identical except the turned-over legs; wheels identical at both ends
e88=max(np.abs(Xn[88][b]-Xc[88][b]).max() for b in R.objs);TB=set(sum([subtree(t['root']) for t in TURNS],[]))|{'Guide020','Guide019','Guide017','Guide016'};e1=max(np.abs(Xn[1][b]-Xc[1][b]).max() for b in R.objs if b not in TB)
print('F88 max diff %.2e | F1 max diff (parts that do not turn) %.2e'%(e88,e1),'| turning parts',sorted(lab(b) for b in TB));assert e88<1e-4 and e1<1e-6
piv={s:pivot(s,sg*np.pi) for s in 'LR'};print('parent',lab(PAR),'pivot (standing pose, mm)',piv['L'].round(1),'arm %.1f'%np.linalg.norm(piv['L'][1:]-cw['L'][1:]),'turn',180*sg,'slide %.1f'%abs(X1[LEG['L'][0]][0,3]-X1[PAR][0,3]),'hub slide %.1f'%abs(X1[LEG['L'][2]][0,3]-X1[LEG['L'][0]][0,3]),'windows',ws,wf)
# what the turned-over leg meets in the core pose -> clearance cuts
for b in R.objs: R.cm.set_transform(b,Xn[1][b])
hit,data=R.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
for c in data:
    k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
cuts=[];mx=np.array([-1,1,1.])
for (a,b),v in sorted(dep.items(),key=lambda kv:-kv[1]):
    if v<0.3: continue
    la,lb=a in LEGB,b in LEGB
    if la and lb:
        continue
    tgt,cut=(a,b) if la else (b,a)
    if tgt in ('Guide018','Guide015'): tgt,cut=cut,tgt
    if tgt not in LEGB: continue
    cuts.append(dict(target=tgt,cutter=cut,depth=round(float(v),1)))
print('core-pose contacts of the turned legs:',[(lab(c['target']),lab(c['cutter']),c['depth']) for c in cuts])
# ---- members (standing pose coordinates, mm)
def cyl(x0,x1,yz,r):
    Cy=trimesh.creation.cylinder(radius=r,height=abs(x1-x0),sections=20);M=np.eye(4);M[:3,:3]=Ro.from_rotvec([0,np.pi/2,0]).as_matrix();M[:3,3]=[(x0+x1)/2,yz[0],yz[1]];Cy.apply_transform(M);return Cy
hx={s:(VV[LEG[s][0]][:,0].min(),VV[LEG[s][0]][:,0].max()) for s in 'LR'};px=(VV[PAR][:,0].min(),VV[PAR][:,0].max());MEM=[]
MEM.append(('Rail hip shaft',PAR,cyl(px[0],px[1],piv['L'][1:],6.0)))
for s,sgn in (('L',1),('R',-1)):
    h,a,w=LEG[s];inner=hx[s][0] if sgn>0 else hx[s][1];MEM.append(('Shoe %s hip sleeve'%s,h,cyl(inner,inner+sgn*14,piv[s][1:],10.5)))
    ax=VV[a][:,0];outer=ax.max() if sgn>0 else ax.min();MEM.append(('Pin %s wheel hub'%s,a,cyl(outer-sgn*8,outer+sgn*14,cw[s][1:],6.0)))
def cyla(p,ax,h,r):
    Cy=trimesh.creation.cylinder(radius=r,height=h,sections=20);ax=np.array(ax,float);M=np.eye(4)
    if abs(ax[2])<0.99: M[:3,:3]=Ro.align_vectors([ax],[[0,0,1.]])[0].as_matrix()
    M[:3,3]=p;Cy.apply_transform(M);return Cy
for t in TURNS:
    r=t['root'];p=LPAR[r];ax=np.array(t['axis'],float);pt=np.array(t['point'],float);k=int(np.argmax(np.abs(ax)));vr=VV[r]@Xc[88][r][:3,:3].T+Xc[88][r][:3,3]
    lo,hi=vr[:,k].min(),vr[:,k].max();h=min(hi-lo,60.0);c=pt.copy();c[k]=(lo+hi)/2;nm=lab(r)
    toL=lambda M_,b:(lambda m:(m.apply_transform(np.linalg.inv(Xc[88][b])),m)[1])(M_)      # members are stored in the bone's rest (= standing) frame
    MEM.append(('Pin %s hinge'%nm,p,toL(cyla(c,ax,h+8,3.0),p)));MEM.append(('Shoe %s knuckle'%nm,r,toL(cyla(c,ax,h*0.6,5.5),r)))
# ---- .blend data
A,Ai,S,Si=R.A,R.Ai,R.S,R.Si
def dep_(f): return f if f<=88 else (88 if f<118 else 206-f)
def sk(Xw): return Ai@Si@Xw@S@A
SH={'leftShoulder':[b for b in ARM if '.L.' in b],'rightShoulder':[b for b in ARM if '.R.' in b]}
want={b:{f:sk(Xn[f][b])@R.bones[b]['rest'] for f in F} for b in BODY}
for s in SH: want[s]={f:sk(T(OFFv[s][f]+G[f]))@R.pose(f)[s] for f in F}
Lloc={};Lq={};Ldev={}
for f in F:
    P={}
    for n in R.order:
        b=R.bones[n];base=b['rest'] if b['parent'] is None else P[b['parent']]@R.resti[b['parent']]@b['rest']
        if n in want:
            P[n]=want[n][f];Lm=np.linalg.inv(base)@P[n];Lloc.setdefault(n,{})[f]=Lm[:3,3]
            Lq.setdefault(n,{})[f]=Ro.from_matrix(Lm[:3,:3]).as_quat()[[3,0,1,2]];Ldev[n]=max(Ldev.get(n,0),float(np.abs(Lm[:3,:3]-R.local(n,f)[:3,:3]).max()))
        else: P[n]=base@R.local(n,f)
    chk=max(np.abs(S@A@P[b]@R.resti[b]@Ai@Si-Xn[f][b]).max() for b in R.objs);assert chk<1e-4,(f,chk)
Lq={n:v for n,v in Lq.items() if Ldev[n]>1e-5};print('bones that now carry a rotation:',sorted(Lq))
drop=lambda nm:any(k in nm for k in ('hip drive','axle','bit lamp0'))
m2=lambda X:np.block([[X[:3,:3],X[:3,3:4]/1000],[np.zeros((1,3)),np.ones((1,1))]])
plan=dict(loc={n:np.array([Lloc[n][dep_(f)] for f in range(1,206)]) for n in Lloc},quat={n:np.array([Lq[n][dep_(f)] for f in range(1,206)]) for n in Lq},
 static=[m for m in P0['static'] if not drop(m['name'])]+[dict(name=n,bone=b,v=np.array(m.vertices)/1000,f=np.array(m.faces)) for n,b,m in MEM],
 bars=[b for b in P0['bars'] if not drop(b['name'])],
 cuts=[dict(target=c['target'],cutter=c['cutter'],M=m2(np.linalg.inv(Xn[1][c['target']])@Xn[1][c['cutter']])) for c in cuts])
pickle.dump(plan,open(out,'wb'));pickle.dump(dict(Xn=Xn,G=G,piv=piv,sg=sg,ws=ws,wf=wf,parent=PAR,cuts=cuts,turns=TURNS,L=LED),open(out.replace('.pkl','-motion.pkl'),'wb'))
print('statics',len(plan['static']),'bars',len(plan['bars']),'cuts',len(plan['cuts']),'| body swing over the wheels: max |y shift| %.0f mm, max z lift %.0f'%(max(abs(G[f][1]) for f in F),max(abs(G[f][2]) for f in F)))
# ---- report: what the turning parts meet on the way, and how close each hinge sits to its two parts
fo=list(range(1,89,2));per=collections.defaultdict(lambda:[0,0.0,[]])
for f in fo:
    for b in R.objs: R.cm.set_transform(b,Xn[f][b])
    hit,data=R.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
    for c in data:
        k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
    for k,v in dep.items():
        if v>=1.0 and ((k[0] in TB)!=(k[1] in TB) or (k[0] in TB and k[1] in TB)): per[k][0]+=1;per[k][1]=max(per[k][1],v);per[k][2].append(f)
print('contacts of the turning parts on the way (>=1 mm):',len(per))
for k,v in sorted(per.items(),key=lambda kv:-kv[1][1])[:16]: print('   %-16s %-16s max %.1f frames %d (%d-%d)'%(lab(k[0]),lab(k[1]),v[1],v[0],v[2][0],v[2][-1]))
import trimesh.proximity as tp
for t in TURNS:
    r=t['root'];p=LPAR[r];ax=np.array(t['axis'],float);k=int(np.argmax(np.abs(ax)));d=[]
    for b in (r,p):
        v=VV[b].copy();v[:,k]=0;q=np.array(t['point'],float);q[k]=0;d.append(float(np.linalg.norm(v-q,axis=1).min()))
    print('hinge',lab(r),'on',lab(p),'axis',t['axis'],'point',t['point'],'turn',t['deg'],'window',t['win'],'| distance from the hinge line to child / parent (seen along the axis): %.1f / %.1f mm'%tuple(d))
