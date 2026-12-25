# mend.py: supports for the parts that the first series left hanging free during the transformation.
#   build(u) = the unit's model with these supports added; plan.py and every check use it.
from base import *
def lab(m,b): return m.lab.get(b,b)
def by(m,k): return [b for b in m.obj if m.obj[b] and lab(m,b).startswith(k)]
def specks(m):
    """what is left of the old shoulder axle is a sliver of six triangles; the cap itself hangs on its two-bar links"""
    for b in m.obj: m.obj[b]=[(n,t) for n,t in m.obj[b] if not('shoulder axle' in n and len(t) and np.sort(np.ptp(t.reshape(-1,3),axis=0))[1]>0 and len(t)<=12)]
def vents(m):
    """each louvre rides on two pins that stand on the bay wall"""
    for v in by(m,'vents'):
        lo,hi=m.bnd([v]);sg=1 if lo[0]>0 else -1;xo=max(abs(lo[0]),abs(hi[0]));xi=min(abs(lo[0]),abs(hi[0]));y=hi[1]-3.4
        post=next(b for b in m.obj for n,t in m.obj[b] if 'bay wall' in n and t[:,:,0].mean()*sg>0);xw=np.abs(next(t for n,t in m.obj[post] if 'bay wall' in n)[:,:,0]).max()
        m.mem(v,'vent strap %+d'%sg,bx((sg*xi,y-3.4,lo[2]),(sg*(xi+1.3),y+3.4,hi[2])),'Shoe')
        for z in(lo[2]+6,hi[2]-6): m.mem(post,'vent pin %+d %d'%(sg,z),cy((sg*(xw-1),y,z),(sg*(xo-.1),y,z),1.6),'Pin')
        m.slide.add(frozenset((v,post)))
def near(m,a,c):
    """nearest points of two bodies in the standing pose"""
    import fcl
    o=[]
    for q in(a,c): v,t=unsoup(np.vstack([x for _,x in m.obj[q]]));g=fcl.BVHModel();g.beginModel(len(v),len(t));g.addSubModel(v,t);g.endModel();o.append(fcl.CollisionObject(g))
    r=fcl.DistanceResult();d=fcl.distance(o[0],o[1],fcl.DistanceRequest(True),r);return (d,*map(np.array,r.nearest_points))
def lids(m):
    """07, 14, 20, 273: a slide pad fills the gap between the shoulder lid and the part it runs under"""
    for k in 'LR':
        c=[(near(m,l,b),l,b) for l in('Lid '+k,'Lid '+k+'2') for b in m.g['railT']+m.g['frame'] if m.obj[b]];(d,p,q),l,b=min(c,key=lambda x:x[0][0]);sg=1 if p[0]>0 else -1;x=abs(p[0]);y0,y1=sorted((p[1],q[1]));z0,z1=sorted((p[2],q[2]))
        m.mem(b,'lid pad '+k,bx((sg*(x-1),y0-2,z0+.3),(sg*(x+(24 if m.u=='273' else 13)),y1+2,z1+1)),'Shoe');m.slide|={frozenset((l,b)),frozenset(('Lid '+k,b)),frozenset(('Lid '+k+'2',b))};print('lid pad',k,l,lab(m,b),round(d,1))
def apron(m):
    """273: the four corner aprons slide on a guide that stands on the end of the waist riser"""
    pv=next(b for b in m.obj for n,_ in m.obj[b] if 'waist riser L' in n)
    for b in by(m,'apron-2')+by(m,'apron2'):
        lo,hi=m.bnd([b]);sg=1 if lo[0]>0 else -1;fb=1 if lo[1]>0 else -1;y=fb*63.;xi=min(abs(lo[0]),abs(hi[0]));nm='%+d%+d'%(sg,fb)
        m.mem(pv,'apron foot '+nm,bx((sg*82,min(y+fb*3,fb*38),297),(sg*87,max(y+fb*3,fb*38),301)),'Shoe');m.mem(pv,'apron guide '+nm,cy((sg*84.5,y,298),(sg*84.5,y,338),2.),'Rail')
        m.mem(b,'apron sleeve '+nm,bx((sg*81.5,y-3.6,304),(sg*(xi+1.6),y+3.6,310)),'Shoe');m.slide.add(frozenset((pv,b)))
def yaw(m):
    """11, 27: the front leg slides inwards on two rods that run through a bush in the pelvis"""
    pv=next(b for b in m.obj for n,_ in m.obj[b] if 'waist riser L' in n);lo,hi=m.bnd(['Yaw LF']);x=(lo[0]+hi[0])/2
    for d in(-4,4): m.mem('Yaw LF','front slide rod %+d'%d,cy((x+d,hi[1]-2,297.),(x+d,-58,297.),2.3),'Rail')
    m.mem(pv,'front slide bush',bx((x-7.5,-74,292),(x+7.5,-60,298.8)),'Shoe');m.slide.add(frozenset((pv,'Yaw LF')))
def neck_of(m):
    nr=next(b for b in m.obj for n,_ in m.obj[b] if 'neck bridge' in n);P=next(t for n,t in m.obj[nr] if 'neck bridge' in n).reshape(-1,3);return nr,P.min(0),P.max(0)
def bridge(m):
    """11, 27: lower arms carry the bridge of the neck out to the head bars, which stand further apart on these units"""
    nr,lo,hi=neck_of(m);y=(lo[1],lo[1]+8.4)
    for sg in(1,-1): m.mem(nr,'neck drop %+d'%sg,bx((sg*27,y[0]+5,lo[2]-28),(sg*32.5,y[1]+6,lo[2]+.5)),'Rail');m.mem(nr,'neck arm %+d'%sg,bx((sg*27,y[0],lo[2]-28),(sg*62,y[1],lo[2]-24)),'Rail')
def tongue(m,L=26.):
    """00, 273: a tongue under the bridge stays between the head bars while the head comes up"""
    nr,lo,hi=neck_of(m);m.mem(nr,'neck tongue',bx((-8,lo[1]+2.2,lo[2]-L),(8,lo[1]+6.2,hi[2]-.3)),'Rail')
def fork(m):
    """11, 27: the front hip and its thigh are one swinging part: two cheeks join them"""
    e=m.q['LF'];h=e['hb'];th=[b for b in e['hip'] if b!=h and m.obj[b]];zt=max(m.loc(e,b)[:,2].max() for b in th);y,z=m.c['bH'],m.c['zH']
    for d in(-14,14): m.mem(h,'hip cheek %+d'%d,bx((e['ac']+d-2,y-4.5,zt-17),(e['ac']+d+2,y+4.5,z+2)).apply_transform(e['M4'].T),'Shoe');m.mem(h,'hip toe %+d'%d,bx((e['ac']+d-2,y-26,zt-17),(e['ac']+d+2,y-4.4,zt-8)).apply_transform(e['M4'].T),'Shoe')
def stub(m,A,C):
    """a stub between two parts that move together but do not touch"""
    for a in by(m,A):
        c=[c for c in by(m,C) if lab(m,c)[0]==lab(m,a)[0]][0];d,p,q=near(m,a,c);n=(q-p)/np.linalg.norm(q-p);m.mem(a,'stub '+lab(m,a),cy(p-n*1.5,q+n*1.5,2.6),'Pin');m.slide.add(frozenset((a,c)))
def down(W,c):
    """first point of the mesh W under each point c, along -y"""
    v,f=W;t=v[f][:,:,[0,2]];y=v[f][:,:,1];o=np.full(len(c),np.nan);d=(t[:,1]-t[:,0]);e=(t[:,2]-t[:,0]);det=d[:,0]*e[:,1]-d[:,1]*e[:,0];k=np.abs(det)>1e-9;t,y,d,e,det=t[k],y[k],d[k],e[k],det[k]
    for i,p in enumerate(c):
        q=p[[0,2]]-t[:,0];a=(q[:,0]*e[:,1]-q[:,1]*e[:,0])/det;b=(d[:,0]*q[:,1]-d[:,1]*q[:,0])/det;h=(a>=0)&(b>=0)&(a+b<=1);Y=(y[:,0]+a*(y[:,1]-y[:,0])+b*(y[:,2]-y[:,0]))[h];Y=Y[Y<=p[1]+.05]
        if len(Y): o[i]=Y.max()
    return o
def standoffs(m):
    """112: the lines, gates and rims of the shin panel stand on pins that slide in the window plate"""
    for q,e in m.q.items():
        w=next(b for b in e['dec'] if 'window' in lab(m,b));M=e['M'];W=unsoup(np.vstack([t for _,t in m.obj[w]])@M.T)
        for b in e['dec']:
            if not any(k in lab(m,b) for k in('trace',' Q')) or 'rim' in lab(m,b): continue
            t=np.vstack([x for n,x in m.obj[b] if not n.startswith('LTI')])@M.T;c=t.mean(1);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);a=np.linalg.norm(n,axis=1);ok=(np.abs(n[:,1])>.6*a)&(a>1.);c=c[ok] if ok.sum()>1 else c
            c=c[::max(1,len(c)//400)];h_=down(W,c);ir=np.where(~np.isnan(h_))[0];H=np.c_[c[ir,0],h_[ir],c[ir,2]]
            if not len(H): print('no window under',lab(m,b));continue
            g=c[ir,1]-H[:,1];i0=g.argmin();far=np.linalg.norm(c[ir][:,[0,2]]-c[ir[i0]][[0,2]],axis=1);i1=np.where(far>.6*far.max(),g,1e9).argmin()
            for j,i in enumerate(sorted({int(i0),int(i1)})):
                p,h=c[ir[i]],H[i];x=cy((p[0],h[1]-1.5,p[2]),(p[0],p[1]+.4,p[2]),1.3);m.mem(b,'standoff %s %d'%(lab(m,b),j),x.apply_transform(e['M4'].T),'Pin')
            m.slide|={frozenset((b,w)),frozenset((b,e['arm']))}|{frozenset((b,x)) for x in e['dec'] if x!=b}
def fins(m):
    """112: a foot under each ear fin"""
    hm=m.g['helmet'][0]
    for b in by(m,'ear fin'):
        lo,hi=m.bnd([b]);sg=1 if lo[0]+hi[0]>0 else -1;xi=min(abs(lo[0]),abs(hi[0]));m.mem(b,'fin foot %+d'%sg,bx((sg*(xi-1.6),36,662),(sg*(xi+2.5),42,669)),'Shoe');m.slide.add(frozenset((b,hm)))
def pods(m):
    """182: the dark plates behind the numbers lose the holes that the old seven-segment digits left; the right number is redrawn from the left one"""
    at={n:(b,i) for b,l in m.obj.items() for i,(n,_) in enumerate(l) if n in('V2_L pod window','V2_R pod window','V2_number window','V2_L no','V2_R no','V2_no 182')};H={}
    for n in('V2_L pod window','V2_R pod window','V2_number window'):
        b,i=at[n];v,f=mt(hullm(m.obj[b][i][1].reshape(-1,3)));m.obj[b][i]=(n,soup(v,f));H[n]=(np.asarray(v)*[1,-1,1],np.asarray(f))
    import os
    face=lambda V,F,p:-down((V,F),np.c_[p[:,0],np.full(len(p),1e4),p[:,2]])          # front of a plate at these x,z
    b3,i3=next((b,i) for b,l in m.obj.items() for i,(n,_) in enumerate(l) if n=='Seat no 182');sv,sf=unsoup(m.obj[b3][i3][1]);H['seat']=(np.asarray(sv)*[1,-1,1],np.asarray(sf))
    here=os.path.dirname(os.path.abspath(__file__));g=trimesh.load(next(p for p in(os.path.join(here,d,'7274-brand-numerals-penchant.glb') for d in('data','../../../Numerals')) if os.path.exists(p))).geometry['brand182'];g.merge_vertices(merge_tex=True,merge_norm=True)
    f=g.faces[(g.face_normals[:,2]>.9)];v=g.vertices*1000
    for _ in range(3): v,f=trimesh.remesh.subdivide(v,f)                       # small triangles follow the plate
    e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);k={tuple(x) for x in e};rim_=np.array([x for x in k if x[::-1] not in k])
    for n,h,x,z,kx,kz in(('V2_L no','V2_L pod window',166.,391.,1.12,1.),('V2_R no','V2_R pod window',-166.,391.,1.12,1.),('V2_no 182','seat',0.,336.2,1.44,1.35)):
        Q=np.c_[v[:,0]*kx+x,np.zeros(len(v)),v[:,1]*kz+z];y=face(*H[h],Q);assert not np.isnan(y[np.unique(f)]).any(),n
        A,B=Q.copy(),Q.copy();A[:,1]=y-1.;B[:,1]=y+1.;a,c=rim_.T;b,i=at[n]
        m.obj[b][i]=(n,np.concatenate([A[f],B[f[:,::-1]],np.stack([A[a],B[a],B[c]],1),np.stack([A[a],B[c],A[c]],1)]))
def rim(m,R=174.55):
    """07: pins and bushes that decide the size of the core are ground flush with a sphere"""
    from scipy.spatial import ConvexHull;from scipy.optimize import linprog
    D=m.D(1);H=np.vstack([ap(D[b],t.reshape(-1,3)) for b,l in m.obj.items() for _,t in l if len(t)]);H=H[ConvexHull(H).vertices];c=(H.min(0)+H.max(0))/2
    for r in(5,2,1,.2,.04): d=H-c;l=np.linalg.norm(d,axis=1);c=c+linprog([0,0,0,1],A_ub=np.c_[-d/l[:,None],-np.ones(len(H))],b_ub=-l,bounds=[(-r,r)]*3+[(0,None)]).x[:3]
    for b,l in m.obj.items():
        for i,(n,t) in enumerate(l):
            if m.kind.get((b,n),'=')[0]=='=' or not len(t) or np.linalg.norm(ap(D[b],t.reshape(-1,3))-c,axis=1).max()<=R: continue
            q=mf(trimesh.Trimesh(*unsoup(t),process=False))
            if q.volume()<=0: continue
            v,f=mt(q^m3.Manifold.sphere(R,256).translate(tuple(c)).transform(np.linalg.inv(D[b])[:3]));l[i]=(n,soup(v,f))
def build(u):
    m=base(u)
    if u=='182': pods(m);return m
    specks(m);vents(m)
    if u in('07','14','20','273'): lids(m)
    if u=='273': apron(m)
    if u in('11','27'): yaw(m);bridge(m);fork(m)
    if u in('00','273','112'): tongue(m)
    if u=='30': stub(m,'L shoulder axle','L facet cap');stub(m,'R shoulder axle','R facet cap')
    if u=='112': standoffs(m);fins(m)
    if u=='07': rim(m)
    return m
