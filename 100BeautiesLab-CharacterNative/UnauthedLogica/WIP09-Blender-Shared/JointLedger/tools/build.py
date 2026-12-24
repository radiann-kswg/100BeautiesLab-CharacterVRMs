# Joint ledger -> motion.  Every moving rigid body gets one parent body and one joint
# (slide on a rail / parallel link pair / crank / wedge rail between mirror halves).  F1 and F88 are kept exactly.
import sys,numpy as np,pickle,json,trimesh,collections
sys.path.insert(0,'bl');sys.path.insert(0,'bl/jnt');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
from scipy.spatial import cKDTree
rig,out=sys.argv[1],sys.argv[2];R=Rig(rig);np.random.seed(7)
F=list(range(1,89));Xc={f:R.xf(f) for f in F};X1=Xc[1];C0=np.array([0,0,175.]);RC=174.8
def T(v): M=np.eye(4);M[:3,3]=v;return M
def lab(b): return R.bm[b][0][0].replace('V2_','').replace('LTI_','')
def mesh(b,X):
    V=np.vstack([v for _,v,_ in R.bm[b]]);Tr=np.vstack([t+k for (_,v,t),k in zip(R.bm[b],np.cumsum([0]+[len(v) for _,v,_ in R.bm[b]][:-1]))])
    return trimesh.Trimesh((np.c_[V,np.ones(len(V))]@X.T)[:,:3],Tr,process=False)
ARM=[b for b in R.objs if b.startswith('Arm181')];BODY=[b for b in R.objs if b not in ARM]
M1={b:mesh(b,X1[b]) for b in R.objs}
for b in BODY: assert max(np.abs(Xc[f][b][:3,:3]-X1[b][:3,:3]).max() for f in F)<1e-6,b
d88={b:Xc[88][b][:3,3]-X1[b][:3,3] for b in BODY}
S1={b:np.vstack([trimesh.sample.sample_surface(M1[b],1500)[0],M1[b].vertices]) for b in BODY};K1={b:cKDTree(S1[b]) for b in BODY}
def ss(x): x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
def prog(win,f): return float(ss((f-win[0])/(win[1]-win[0])))
# ---------------- ledger (child, parent, joint, options) ----------------
L=[('Guide021',None,'root',dict(win=(20,46))),
 ('Guide020','Guide021','para',dict(axis=(0,1,0),win=(2,24))),('Guide017','Guide021','para',dict(axis=(0,1,0),win=(2,24))),
 ('Guide019','Guide020','slide',dict(win=(12,24))),('Guide016','Guide017','slide',dict(win=(12,24))),
 ('Guide018','Guide019','crank',dict(axis=(1,0,0),win=(4,20))),('Guide015','Guide016','crank',dict(axis=(-1,0,0),win=(4,20))),
 ('Guide028','Guide021','para',dict(axis=(1,0,0),win=(4,24))),
 ('Guide024','Guide028','slide',dict(win=(18,28))),('Guide025','Guide028','slide',dict(win=(18,28))),
 ('Guide026','Guide021','slide',dict(win=(4,14))),('Guide023','Guide021','slide',dict(win=(40,50))),
 ('Guide022','Guide021','slide',dict(win=(20,46))),
 ('Guide011','Guide022','slide',dict(win=(28,48))),
 ('Guide012','Guide011','slide',dict(win=(48,56))),('Guide027','Guide011','slide',dict(win=(50,62))),
 ('Guide005','Guide011','para',dict(axis=(0,1,0),win=(40,62),mono=0)),('Guide004','Guide011','para',dict(axis=(0,1,0),win=(40,62),mono=0)),
 ('Guide008','Guide005','slide',dict(win=(54,66))),('Guide006','Guide004','slide',dict(win=(54,66))),
 ('Guide009','Guide005','slide',dict(win=(54,68))),('Guide007','Guide004','slide',dict(win=(54,68))),
 ('Guide010','Guide005','wedge',dict(twin='Guide004')),
 ('Guide000','Guide010','slide',dict(win=(62,66))),('Guide001','Guide010','slide',dict(win=(62,70))),
 ('Guide014','Guide008','wedge',dict(twin='Guide006')),('Guide013','Guide014','slide',dict(win=(66,72))),
 ('chest','Guide009','wedge',dict(twin='Guide007')),('Carrier0','chest','slide',dict(win=(66,80)))]
SH={'leftShoulder':('Guide005',[b for b in ARM if '.L.' in b]),'rightShoulder':('Guide004',[b for b in ARM if '.R.' in b])};SHWIN=(40,60)
par={c:p for c,p,_,_ in L};assert set(par)==set(BODY),set(BODY)^set(par)
# third-body managers at F1 and F88 for placement tests
def mgr(f):
    m=trimesh.collision.CollisionManager()
    for b in R.objs: m.add_object(b,mesh(b,Xc[f][b]))
    return m
MG={1:mgr(1),88:mgr(88)}
def bar(pa,pb,n,w=10,t=5,e=6):
    r=pb-pa;l=np.linalg.norm(r);x=r/l;y=np.cross(n,x);B=trimesh.creation.box((l+2*e,w,t));Mx=np.eye(4);Mx[:3,0]=x;Mx[:3,1]=y;Mx[:3,2]=n;Mx[:3,3]=(pa+pb)/2;B.apply_transform(Mx);return B
def third(m,f,skip):
    hit,names=MG[f].in_collision_single(m,return_names=True);return len([n for n in names if n not in skip])
def place_arc(c,p,o,single=False):
    d=d88[c]-d88[p];a=np.array(o['axis'],float)
    if single: n=a/np.linalg.norm(a);ax=float(d@n);dp=d-ax*n
    else: n=a-(a@d)*d/(d@d);n/=np.linalg.norm(n);ax=0.0;dp=d
    ch=np.linalg.norm(dp);dh=dp/ch;hh=np.cross(n,dh);best=[]
    if single:  # hub pivot on the wheel axis
        bb=M1[c].bounds;yc,zc=(bb[0][1]+bb[1][1])/2,(bb[0][2]+bb[1][2])/2;xs=np.linspace(bb[0][0],bb[1][0],40);cand=np.c_[xs,np.full(40,yc),np.full(40,zc)]
    else: cand=S1[c][::3]
    for Lf in (0.56,0.62,0.7,0.8,0.95,1.2,1.5):
        Ln=ch*Lf;h=np.sqrt(Ln*Ln-ch*ch/4);th=2*np.arcsin(ch/(2*Ln))
        for sg in (1,-1):
            r0=-dp/2+sg*h*hh
            # rotation sense: Rot(n,+-th) r0 must give r0+dp
            sgn=1 if np.linalg.norm(Ro.from_rotvec(n*th).apply(r0)-(r0+dp))<1e-6 else -1
            assert np.linalg.norm(Ro.from_rotvec(n*th*sgn).apply(r0)-(r0+dp))<1e-6
            if 'mono' in o:
                k=o['mono'];xs_=[(Ro.from_rotvec(n*th*sgn*s).apply(r0)-r0)[k] for s in np.linspace(0,1,41)];dx=np.diff(xs_)
                if not (np.all(dx>=-1e-9) or np.all(dx<=1e-9)): continue
            pa=cand-r0;da=K1[p].query(pa)[0]
            for i in np.argsort(da)[:60]:
                if da[i]>4: break
                b1=bar(pa[i],cand[i],n);b88=bar(pa[i]+d88[p],cand[i]+d88[c]-ax*n,n) if not single else bar(pa[i]+d88[p],cand[i]+d88[c]-ax*n,n)
                t1=third(b1,1,(c,p));t88=third(b88,88,(c,p));rad=np.linalg.norm(b1.vertices-C0,axis=1).max()
                best.append((t1*10+t88*3+(50 if rad>RC else 0)+da[i]*0.5+abs(Lf-0.8)*2,Ln,sg,sgn,th,pa[i],cand[i],r0,t1,t88,rad))
    best.sort(key=lambda t:t[0]);assert best,(c,p)
    b0=best[0];sel=[b0]
    if not single:
        for b in best:
            if abs(b[1]-b0[1])<1e-9 and b[2]==b0[2]:
                e=b[6]-b0[6];e2=e-(e@n)*n
                if np.linalg.norm(np.cross(e2,b0[7]))/b0[1]>14 and np.linalg.norm(e2)<70: sel.append(b);break
        assert len(sel)==2,(c,p,'no second bar')
    return dict(n=n,th=float(b0[4]*b0[3]),r0=b0[7],ax=ax,L=float(b0[1]),sg=b0[2],bars=[dict(pa=s[5],pb=s[6],t1=s[8],t88=s[9],rad=float(s[10])) for s in sel],d=d)
JP={};MIR={'Guide017':'Guide020','Guide015':'Guide018','Guide004':'Guide005'};Mx=np.array([-1,1,1.])
for c,p,k,o in L:
    if k in('para','crank'):
        if c in MIR:
            j=JP[MIR[c]];d=d88[c]-d88[p];single=(k=='crank');n=-Mx*j['n']
            if single: ax=float(d@n);dp=d-ax*n
            else: n=n-(n@d)*d/(d@d);n/=np.linalg.norm(n);ax=0.0;dp=d
            ch=np.linalg.norm(dp);hh=np.cross(n,dp/ch);Ln=j['L'];h=np.sqrt(Ln*Ln-ch*ch/4);th=2*np.arcsin(ch/(2*Ln));r0=-dp/2+j['sg']*h*hh
            sgn=1 if np.linalg.norm(Ro.from_rotvec(n*th).apply(r0)-(r0+dp))<1e-6 else -1;assert np.linalg.norm(Ro.from_rotvec(n*th*sgn).apply(r0)-(r0+dp))<1e-6
            JP[c]=dict(n=n,th=float(th*sgn),r0=r0,ax=ax,L=Ln,sg=j['sg'],bars=[dict(pa=Mx*b['pb']-r0,pb=Mx*b['pb'],t1=b['t1'],t88=b['t88'],rad=b['rad']) for b in j['bars']],d=d)
        else: JP[c]=place_arc(c,p,o,single=(k=='crank'))
        print(lab(c),k,'L=%.0f angle=%.0f axial=%.0f'%(JP[c]['L'],np.degrees(JP[c]['th']),JP[c]['ax']),[(b['pa'].round(0).tolist(),b['pb'].round(0).tolist(),b['t1'],b['t88'],round(b['rad'])) for b in JP[c]['bars']])
# ---------------- motion ----------------
def rel(c,p,k,o,f,D):
    d=d88[c]-d88[p]
    if k=='slide': return prog(o['win'],f)*d
    if k in('para','crank'):
        j=JP[c];s=prog(o['win'],f);v=Ro.from_rotvec(j['n']*j['th']*s).apply(j['r0'])-j['r0']+s*j['ax']*j['n']
        return v
    if k=='wedge':
        # stay centred between the mirror halves: progress = the half's sideways progress
        gx=D[p][f][0]-D[o['twin']][f][0];u=gx/(d88[p][0]-d88[o['twin']][0]);return u*d
def motion(L):
    D={b:{} for b in BODY};root=L[0][0]
    for f in F:
        D[root][f]=np.array([d88[root][0],d88[root][1],0.])*prog(L[0][3]['win'],f)
        for c,p,k,o in L[1:]: D[c][f]=D[p][f]+rel(c,p,k,o,f,D)
    # ground: lowest point follows a straight blend between the F1 and F88 clearances
    z1={b:M1[b].vertices[:,2].min() for b in BODY};low={f:min(z1[b]+D[b][f][2] for b in BODY) for f in F}
    g1=low[1];g88=min(z1[b]+d88[b][2] for b in BODY)
    for f in F:
        zr=g1+(g88-g1)*(f-1)/87-low[f]
        for b in BODY: D[b][f]=D[b][f]+np.array([0,0,zr])
    return D
def allX(L,SHWIN):
    D=motion(L);Xn={f:{b:T(D[b][f])@X1[b] for b in BODY} for f in F};OFF={}
    for s,(hb,bones) in SH.items():
        dsh=shf[s][88]-d88[hb];OFF[s]={f:D[hb][f]+prog(SHWIN,f)*dsh-shf[s][f] for f in F}
        for f in F:
            for b in bones: Xn[f][b]=T(OFF[s][f])@Xc[f][b]
    return D,Xn,OFF
sh1={s:R.pose(1)[s][:3,3]*1000 for s in SH};shf={s:{f:R.pose(f)[s][:3,3]*1000-sh1[s] for f in F} for s in SH}
def quick(X,fs,th=1.0):
    n=0;ds=0.0
    for f in fs:
        for b in R.objs: R.cm.set_transform(b,X[f][b])
        hit,data=R.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
        for c in data:
            k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
        v=[x for x in dep.values() if x>=th];n+=len(v);ds+=sum(v)
    return ds+2*n,n,ds
import os
if os.environ.get('JNT_OPT'):
    import time;fo=list(range(2,88,3));G=[
     (['Guide008','Guide006'],[(54,66),(40,62),(62,74),(44,58),(32,42)]),(['Guide009','Guide007'],[(54,68),(40,62),(62,76),(32,44),(44,58)]),
     (['Guide001'],[(62,70),(40,62),(70,78)]),(['SH'],[(40,60),(46,60),(30,44),(50,62)]),(['Guide011'],[(28,48),(20,46),(36,52)]),
     (['Guide022','Guide021'],[(20,46),(14,40),(26,50)]),(['Guide012'],[(48,56),(28,48),(56,64)]),(['Guide027'],[(50,62),(40,54),(60,72)]),
     (['Guide020','Guide017'],[(2,24),(2,18),(6,28)]),(['Guide019','Guide016'],[(12,24),(2,24),(16,28)]),(['Guide018','Guide015'],[(4,20),(2,24),(10,26)]),
     (['Guide028'],[(4,24),(10,30),(2,16)]),(['Guide024','Guide025'],[(18,28),(4,24),(24,34)]),(['Carrier0'],[(66,80),(54,68)]),(['Guide005','Guide004'],[(40,62),(36,60),(44,66)]),(['Guide026'],[(4,14),(14,24),(2,24)]),(['Guide023'],[(40,50),(20,46),(2,12)])]
    def setw(bs,w):
        global SHWIN
        for b in bs:
            if b=='SH': SHWIN=w
            else:
                for r in L:
                    if r[0]==b: r[3]['win']=w
    t=time.time();best=quick(allX(L,SHWIN)[1],fo);print('opt start',best,'%.1fs/eval'%(time.time()-t),flush=True)
    for rnd in range(2):
        ch=False
        for bs,ws in G:
            cur=SHWIN if bs[0]=='SH' else [r for r in L if r[0]==bs[0]][0][3]['win'];bw=cur
            for w in ws:
                if w==cur: continue
                setw(bs,w);sc=quick(allX(L,SHWIN)[1],fo)
                if sc[0]<best[0]-1: best=sc;bw=w;ch=True
            setw(bs,bw)
        print('round',rnd,best,flush=True)
        if not ch: break
    print('windows',{lab(r[0]):r[3]['win'] for r in L if 'win' in r[3]},'SH',SHWIN)
    json.dump(dict(win={r[0]:r[3]['win'] for r in L if 'win' in r[3]},SH=SHWIN),open(out.replace('.pkl','-win.json'),'w'))
elif os.path.exists(out.replace('.pkl','-win.json')):
    Wj=json.load(open(out.replace('.pkl','-win.json')));SHWIN=tuple(Wj['SH'])
    for r in L:
        if r[0] in Wj['win']: r[3]['win']=tuple(Wj['win'][r[0]])
    print('windows loaded from',out.replace('.pkl','-win.json'))
D,Xn,OFF=allX(L,SHWIN)
err=max(np.abs(D[b][88]-d88[b]).max() for b in BODY);print('F88 error (mm)',err,'F1',max(np.abs(D[b][1]).max() for b in BODY));assert err<1e-6
for s,(hb,bones) in SH.items(): print(s,'rides',lab(hb),'slide',(shf[s][88]-d88[hb]).round(1))
print('F1/F88 identity check',max(np.abs(Xn[f][b]-Xc[f][b]).max() for f in (1,88) for b in R.objs))
# ---------------- checks ----------------
def clash(X,fs,th=1.0):
    tot=collections.defaultdict(lambda:[0,0.0]);pf={}
    for f in fs:
        for b in R.objs: R.cm.set_transform(b,X[f][b])
        hit,data=R.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
        for c in data:
            k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
        dep={k:v for k,v in dep.items() if v>=th};pf[f]=dep
        for k,v in dep.items(): tot[k][0]+=1;tot[k][1]=max(tot[k][1],v)
    return tot,pf
fs=list(range(1,89,3))
for nm,X in (('current',Xc),('jointed',Xn)):
    tot,pf=clash(X,fs);print(nm,'pairs',len(tot),'pair-frames',sum(v[0] for v in tot.values()),'depth sum %.0f'%sum(sum(d.values()) for d in pf.values()),'F1',len(pf[1]),'F88',len(pf[88]))
    if nm=='jointed':
        for k,v in sorted(tot.items(),key=lambda kv:-kv[1][1])[:14]: print('   ',lab(k[0]),'x',lab(k[1]),'frames',v[0],'max depth %.0f'%v[1])
    minz=min(min((np.c_[M1[b].vertices-X1[b][:3,3]*0,np.ones(len(M1[b].vertices))]@(X[f][b]@np.linalg.inv(X1[b])).T)[:,2].min() for b in R.objs) for f in F[::2]);print('   lowest point over frames %.2f'%minz)
exec(open("bl/jnt/members.py").read())
