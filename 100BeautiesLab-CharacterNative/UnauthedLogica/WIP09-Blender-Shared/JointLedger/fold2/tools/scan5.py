# Free search of a turned core pose (rotation about the group centre + shift); reports the hinge it implies.
# Hinge search.  For one ledger group (a part with everything that rides on it): try a real hinge on its parent
# (axis x/y/z through a point near both parts, angle), keep the standing pose, and see where the group then lies in the core pose:
# inside the core sphere? what does it meet?  The group's own inner arrangement in the core pose is kept.
# usage: python scan3.py <rig_src.pkl> <base plan-motion.pkl (Xn)> <ledger plan-motion.pkl (L)> <out.json> <group root> [more roots]
import sys,numpy as np,pickle,json,collections,trimesh,time,itertools
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
R=Rig(sys.argv[1]);Pm=pickle.load(open(sys.argv[2],'rb'));L=pickle.load(open(sys.argv[3],'rb'))['L'];Xn=Pm['Xn'];X1=dict(Xn[1]);X88=Xn[88];C=np.array([0,0,175.]);RC=174.9
par={c:p for c,p,_,_ in L};kids=collections.defaultdict(list)
for c,p in par.items(): kids[p].append(c)
ARM={'L':[b for b in R.objs if b.startswith('Arm181.L')],'R':[b for b in R.objs if b.startswith('Arm181.R')]}
def sub(r):
    o=[r]
    for k in kids[r]: o+=sub(k)
    if r=='Guide005': o+=ARM['L']
    if r=='Guide004': o+=ARM['R']
    return o
mem=lambda n:n.split(' ')[0] in('Rail','Shoe','Pin','Link')
VV={b:np.vstack([v for n,v,_ in R.bm[b] if not mem(n)]) for b in R.objs};lab=lambda b:R.bm[b][0][0].replace('V2_','').replace('LTI_','').replace('L bit lamp0','L wheel').replace('R bit lamp0','R wheel').replace('Carrier0-1 foot0','Carrier foot')
rs=np.random.RandomState(0);VS={b:(v if len(v)<=500 else v[rs.choice(len(v),500,replace=False)]) for b,v in VV.items()}
def mesh(b):
    l=[(v,t) for n,v,t in R.bm[b] if not mem(n)];return trimesh.Trimesh(np.vstack([v for v,_ in l]),np.vstack([t+k for (v,t),k in zip(l,np.cumsum([0]+[len(v) for v,_ in l][:-1]))]),process=False)
MS={b:mesh(b) for b in R.objs}
MIR={'Guide005':'Guide004','Guide008':'Guide006','Guide009':'Guide007','Guide025':'Guide024','Guide020':'Guide017'};Mx=np.diag([-1,1,1,1.])
def rot(c,a,rad):
    M=np.eye(4);M[:3,:3]=Ro.from_rotvec(rad*np.array(a,float)).as_matrix();M[:3,3]=np.array(c)-M[:3,:3]@np.array(c);return M
def T(v): M=np.eye(4);M[:3,3]=v;return M
class Group:
    def __init__(s,r):
        s.r=r;s.p=par[r];s.S=sub(r);s.side=r in MIR;s.S2=sub(MIR[r]) if s.side else [];s.r2=MIR.get(r);s.all=set(s.S)|set(s.S2)
        s.A=trimesh.collision.CollisionManager();s.B=trimesh.collision.CollisionManager()
        for b in R.objs: (s.A if b in s.all else s.B).add_object(b,MS[b])
        for b in R.objs:
            if b not in s.all: s.B.set_transform(b,X1[b])
        s.carry=X1[s.p]@np.linalg.inv(X88[s.p])
    def pose(s,a,p,rad,sl=0.0):
        Xr=s.carry@T(sl*np.array(a,float))@rot(p,a,rad)@X88[s.r];D=Xr@np.linalg.inv(X1[s.r]);X={b:D@X1[b] for b in s.S}
        if s.side:
            Dm=Mx@D@Mx
            for b in s.S2: X[b]=Dm@X1[b]
        return X
    def inside(s,X): return max(float(np.linalg.norm(VS[b]@X[b][:3,:3].T+X[b][:3,3]-C,axis=1).max()) for b in X)
    def clash(s,X,th=1.0):
        for b,M in X.items(): s.A.set_transform(b,M)
        dep=collections.defaultdict(float)
        hit,data=s.A.in_collision_other(s.B,return_data=True)
        for c in data:
            k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
        if s.side:
            hit,data=s.A.in_collision_internal(return_data=True)
            for c in data:
                k=tuple(sorted(c.names))
                if (k[0] in s.S)!=(k[1] in s.S): dep[k]=max(dep[k],c.depth)
        return {k:v for k,v in dep.items() if v>=th}
def box(b,X,pad): w=VV[b]@X[:3,:3].T+X[:3,3];return w.min(0)-pad,w.max(0)+pad
import os
def screw(D):
    rv=Ro.from_matrix(D[:3,:3]).as_rotvec();th=np.linalg.norm(rv)
    a=rv/th;t=D[:3,3];sl=float(a@t);tp=t-sl*a;p=0.5*(tp+np.cross(a,tp)/np.tan(th/2));return a,p,sl,np.degrees(th)
def dist_axis(P,a,p): d=P-p;return float(np.linalg.norm(d-np.outer(d@a,a),axis=1).min())
STEP=float(os.environ.get('STEP',10));SPAN=float(os.environ.get('SPAN',40));out=[]
for r in sys.argv[5:]:
    g=Group(r);t0=time.time();cur={b:X1[b] for b in g.all};d0=g.clash(cur);print('==',lab(r),'| parent',lab(g.p),'| parts',len(g.S),'| now: pairs',len(d0),'depth %.0f'%sum(d0.values()),'reach %.1f'%g.inside(cur),flush=True)
    P=np.vstack([VV[b]@X1[b][:3,:3].T+X1[b][:3,3] for b in g.S]);c0=(P.min(0)+P.max(0))/2
    if not g.side: c0[0]=0
    res=[];gr=np.arange(-SPAN,SPAN+1e-6,STEP)
    for ai,a in enumerate([(1,0,0),(0,1,0),(0,0,1)]):
        angs=[d for d in range(-180,181,15) if d!=0] if (g.side or ai==0) else [180]
        txs=gr if g.side else [0.0];n=k=0
        for deg in angs:
            Q=rot(c0,a,np.radians(deg))
            for tx in txs:
                for ty in gr:
                    for tz in gr:
                        n+=1;D=T([tx,ty,tz])@Q;X={b:D@X1[b] for b in g.S}
                        if g.side:
                            Dm=Mx@D@Mx
                            for b in g.S2: X[b]=Dm@X1[b]
                        rm=g.inside(X)
                        if rm>RC: continue
                        k+=1;d=g.clash(X);res.append((float(sum(d.values()))+2*len(d),a,deg,(float(tx),float(ty),float(tz)),len(d),round(float(sum(d.values())),1),round(rm,1),D,[(round(float(x),1),lab(kk[0]),lab(kk[1])) for kk,x in sorted(d.items(),key=lambda kv:-kv[1])[:5]]))
        print('   axis',a,'tried',n,'inside the sphere',k,'%.0fs'%(time.time()-t0),flush=True)
    res.sort(key=lambda x:x[0]);best=[]
    for sc,a,deg,t,np_,dp,rm,D,worst in res[:60]:
        Dj=(np.linalg.inv(X1[g.p])@D@X1[r])@np.linalg.inv(np.linalg.inv(X88[g.p])@X88[r]);aa,pp,sl,th=screw(Dj)
        best.append(dict(axis=a,deg=deg,shift=t,pairs=np_,depth=dp,reach=rm,worst=worst,hinge=dict(dir=[round(float(x),2) for x in aa],point=[round(float(x),1) for x in pp],slide=round(sl,1),turn=round(float(th),1),to_child=round(dist_axis(VV[r],aa,pp),1),to_parent=round(dist_axis(VV[g.p],aa,pp),1))))
    for x in best[:8]: print('   ',x['axis'],x['deg'],x['shift'],'pairs',x['pairs'],'depth',x['depth'],'reach',x['reach'],'| hinge',x['hinge']['point'],'slide',x['hinge']['slide'],'to child/parent',x['hinge']['to_child'],x['hinge']['to_parent'],'|',x['worst'][:3])
    out.append(dict(root=r,name=lab(r),parent=lab(g.p),parts=len(g.S),now=dict(pairs=len(d0),depth=round(float(sum(d0.values())),1)),best=best,n_inside=len(res)))
    json.dump(out,open(sys.argv[4],'w'),ensure_ascii=False)
