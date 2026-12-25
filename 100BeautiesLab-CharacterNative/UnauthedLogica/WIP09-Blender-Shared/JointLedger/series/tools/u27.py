from quad import *
from scipy.spatial.transform import Rotation
L3=dict(LF=('Third',1,-1),LH=('left',1,1),RH=('right',-1,1))
GAT=dict(LF=(2,0.),LH=(2,-28.),RH=(2,-28.))      # the quarter on which the others gather, and a small turn of the whole fan
LV={2:0,1:1,3:2,0:3}          # the order in which the four quarters of a hover foot nest (0 = outermost)
class U(Quad):
    hover=16.   # as in the source: the three domes float 16 mm
    def __init__(s): super().__init__('27',dict(kneecol=1,legs=L3,dz=43.,psi=dict(LF=0.,LH=60.,RH=60.),xm=dict(LF=0.,LH=51.4,RH=51.4),S=(98.,88.),col=50.,w=14.,N=(12.,12.),V={'input':26.,'':11.},sw=1,hiptrim=1,d=(0.,0.),tb=0.,yH=(60.,60.),th=(4.,1.),bR=(98.,98.),bH=108.,pz=3.,sa=1.,neckz=35.,HZ=606.,nape=60.,hy=-121.,hz=530.,zl=95.,px=133.,nx=(-74,-60,60,74),nsh=(-67,67),ZZ=(383,473),
        fy=(28.,28.),cb=138.5,ank=12.,lv=4.,sink=36.,topcut=0,kp=3.,kt=2.7,kH=(119.4,333.2,10.,137.),kn=(-16.,5.),t=dict(fan=(58,70),ankle=(66,74),chin=(30,42),kdownL=(9,17),kturnL=(15,26),kdownR=(1,9),kturnR=(7,20),kspread=(54,66),kset=(62,72),dip=(10,22))))
    def regroup(s):
        g=s.g;s.sk=[b for b in g['pelvis'] if 'skirt' in s.lab[b]];g['pelvis']=[b for b in g['pelvis'] if b not in s.sk]
        s.skobj={b:s.obj.pop(b) for b in s.sk}
        s.leaf={};s.panels();super().regroup()
        for q,e in s.q.items():
            e['air']=[b for b in e['dec'] if 'intake' in s.lab[b] or 'NOR' in s.lab[b]];e['dec']=[b for b in e['dec'] if b not in e['air']]
    def ctr(s): return np.array([0.,s.c['cb'],0.])
    def feet(s,q,e):
        """the round hover foot in four quarters that turn about the ankle and nest like a fan"""
        cb=s.c['cb'];C=s.ctr();dm=[b for b in e['foot'] if 'dome' in s.lab[b]][0];P=s.loc(e,dm,'dome');n=[m for m,_ in s.obj[dm] if m.endswith('dome')][0];c0=(P.min(0)+P.max(0))/2;c0[2]=P[:,2].min();H=hollow(hullm(P),P,c0,2.6,(0,0,-14));s.obj[dm]=[(m,t) for m,t in s.obj[dm] if m!=n]
        def wedge(k,r0,g_):
            a=np.radians(90-90*k);u=np.array([np.cos(a),np.sin(a),0]);v=np.array([-u[1],u[0],0]);w=lambda x:(-x,-(x@C+g_));p=(u+v)/2**.5;m_=(u-v)/2**.5;return [w(p),w(m_),(-u,-(u@C+r0))],u
        e['fan']=[];e['dir']={}
        for k in range(4):
            pl,u=wedge(k,20.,.2);b='Fan %s%d'%(q,k);e['fan'].append(b);e['dir'][k]=u;s.obj[b]=[];s.body[b]=dm;s.sol[b]=[(n,s.out(e,H^poly(pl)))]
            s.lab[b]='fan'
            for x in e['foot']:
                if not s.obj[x]: continue
                if 'pin' in s.lab[x]:
                    m_=s.loc(e,x).mean(0)-C
                    if m_@u<np.hypot(*m_[:2])*.7: continue
                    s.obj[b]+=s.obj[x];s.obj[x]=[];continue
                M=e['M']
                for i,(m,t) in enumerate(s.obj[x]):
                    kp,r=cut(t,[(np.asarray(a_)@M,d) for a_,d in pl])
                    if len(r): s.obj[x][i]=(m,kp);s.obj[b].append((m,r))
        for x in e['foot']:                      # what is left in the hair-thin seams between the quarters
            s.obj[x]=[(m,r) for m,r in ((m,cut(t,[(np.asarray(a_)@e['M'],d) for a_,d in box(C+[-20.1,-20.1,-60],C+[20.1,20.1,200])])[1]) for m,t in s.obj[x] if len(t)) if len(r)]
        s.sol[dm]=[(n,s.out(e,H^poly(box(C+[-14,-14,-50],C+[14,14,90]))))]
        for x in e['solb']: s.sol[x]=[(m,y-s.out(e,poly(box((-200,-100,-100),(200,400,48.))))) for m,y in s.sol[x]]      # the end of the shin that is hidden in the foot
        fy=s.c['fy'][e['i']];ank=s.c['ank'];X=s.c['cb'];room=hullm(np.vstack([cy((0,X,40),(0,X,62),9.9,24).vertices,cy((0,X+fy,40),(0,X+fy,62-ank),9.9,24).vertices]))+hullm(np.vstack([cy((0,X,40),(0,X,100),5.3,16).vertices,cy((0,X+fy,40),(0,X+fy,100),5.3,16).vertices]))
        for j in range(5): room=room+mf(cy((0,X+fy*j/4,30),(0,X+fy*j/4,61.5-ank*j/4),29.,32))
        rail=mf(bx((-13.5,X-16,72),(13.5,X+fy+8,85)));rail=rail+rail.translate((0,-6,0))+rail.translate((0,-12,0))
        for x in e['solb']: s.sol[x]=[(m,y-s.out(e,room+(rail if x!=e['arm'] else m3.Manifold()))) for m,y in s.sol[x]]
        # the intake sinks into the outer quarter
        for b in e['air']:
            A=s.loc(e,b);A=np.vstack([A,A-[0,s.c['sink']+4,0]]);A=A.mean(0)+(A-A.mean(0))*1.03;f=e['fan'][0];s.sol[f]=[(m,x-s.out(e,hullm(A))) for m,x in s.sol[f]]
        e['foot']=[b for b in e['foot'] if s.obj[b] or s.sol.get(b)];e['toe']=e['fan']+e['air'];e['dm']=dm
        for b in e['fan']+e['solb']+[dm]: [m.volume() for _,m in s.sol.get(b,[])]      # evaluate now: long lazy trees made the library crash
    def extraD(s,D,f,u):
        super().extraD(D,f,u);s.skirtD(D,f);t=s.c['t'];H=D[s.g['helmet'][0]]
        for i,k in enumerate('LR'):
            if hasattr(s,'chX'): D['Chin '+k]=H@rot([(1-2*i)*s.chX,s.chy,0],(0,0,1),-(1-2*i)*96*(1-pr(*t['chin'],f)))
        rf=1-pr(*t['fan'],f);an=1-pr(*t['ankle'],f)
        for q,e in s.q.items():
            if 'fan' not in e: continue
            L=D[e['arm']]@s.W(e,T([0,s.c['fy'][e['i']]*an,-s.c['ank']*an]));C=s.ctr()
            for b in e['foot']: D[b]=L
            for b in e['cd']: D[b]=D[b]@s.W(e,T([0,0,-9.*an]))
            for k,b in enumerate(e['fan']):
                l=LV[k]*s.c['lv'];g_,de=GAT[q];a=90.*((k-g_+2)%4-2)*1.;a=180. if a==-180. else a;D[b]=L@s.W(e,rot(C,(0,0,1),(a+de)*rf)@T(-e['dir'][k]*l*1.1*an-np.array([0,0,l*an])))
            D['Ankle '+q]=D[e['arm']]@s.W(e,T([0,s.c['fy'][e['i']]*an,0]))
            for b in e['air']: D[b]=D[e['fan'][0]]@s.W(e,T([0,-s.c['sink']*an,0]))
    # ---- the chin: two small doors that swing inward, clear of the front foot
    def helmet(s):
        super().helmet();g,p=s.g,s.p;hm=g['helmet'][0];zh=p['zh'];HZ=s.HZ;P=s.pts0h;Pa=P[P[:,2]<HZ+46];nm=s.sol[hm][0][0];O=shrink(hullm(Pa),Pa,(0,0,600+zh),.2);I=shrink(hullm(Pa),Pa,(0,0,612+zh),3.6);X=58.;s.chX=X-3.5
        s.carve([hm],box((-X,-140,500),(X,-60,HZ+.4)));q=P[(np.abs(P[:,2]-585-zh)<9)&(np.abs(np.abs(P[:,0])-X)<9)&(P[:,1]<-50)];s.chy=q[:,1].mean()+5.
        for i,k in enumerate('LR'):
            b='Chin '+k;s.obj[b]=[];s.body[b]=hm;s.sol[b]=[(nm,(O-I)^poly(sbox(1-2*i,(.3,-140,563.+zh),(X-.6,-60,HZ))))]
    def extraM(s):
        super().extraM();hm=s.g['helmet'][0];zh=s.p['zh']
        for i,k in enumerate('LR'):
            sg=1-2*i;x,y=sg*s.chX,s.chy
            for z in(576+zh,596+zh): s.mem('Chin '+k,'chin knuckle %s%d'%(k,z),cy((x,y,z-4),(x,y,z+4),2.8),'Shoe')
            s.mem(hm,'chin pin '+k,cy((x,y,570+zh),(x,y,s.HZ+3),1.6),'Pin');s.slide.add(frozenset((hm,'Chin '+k)))
        s.anklemem();s.skirtmem()
    def anklemem(s):
        cb=s.c['cb'];sl=lambda *x:s.slide.update(frozenset(q) for q in x)
        for q,e in s.q.items():
            Mi=e['M4'].T;add=lambda b,n,m,kind:s.mem(b,n+' '+q,m.apply_transform(Mi),kind);fy=s.c['fy'][e['i']];dm,sh,an=e['dm'],e['arm'],'Ankle '+q
            s.obj[an]=[];s.bpar[an]='hips';s.bhead[an]=np.array([0,cb,78.])@e['M']
            add(dm,'ankle post',cy((0,cb,0),(0,cb,90),4.5),'Rail');add(dm,'fan hub',cy((0,cb,54.6),(0,cb,57.8),8.6,24),'Pin')
            add(an,'ankle slider',bx((-13,cb-6,74),(13,cb+6,83)),'Shoe');add(an,'ankle collar',cy((0,cb,71),(0,cb,86),7.4,20),'Shoe')
            for d in(-9.5,9.5): add(sh,'ankle rail %+d'%d,bx((d-2,cb-15,76.5),(d+2,cb+fy+6,80.5)),'Rail');add(sh,'ankle riser %+d'%d,bx((d-2,cb-15,76.5),(d+2,cb-10,93)),'Shoe')
            for k,b in enumerate(e['fan']):
                u=e['dir'][k];w=np.array([-u[1],u[0],0]);R=np.eye(4);R[:3,0]=u;R[:3,1]=w;R[:3,3]=[0,cb,0]
                for d in(-1,1): add(b,'fan fork %d%+d'%(k,d),bx((9,d*5.4,54.8),(27,d*8.2,57.6)).apply_transform(R),'Shoe')
                add(b,'fan fork root %d'%k,bx((22,-8.2,54.8),(29,8.2,57.6)).apply_transform(R),'Shoe')
            f0=e['fan'][0];add(f0,'intake rail',bx((-3,cb+30,8),(3,cb+81,12)),'Rail')
            for b in e['air'][:1]: add(b,'intake shoe',bx((-6,cb+70,6.4),(6,cb+77,17)),'Shoe')
            X=[dm,sh,an,e['calf']]+e['fan']+e['air']+e['foot']+e['solb'];sl(*[(a,b) for a in X for b in X if a!=b and not(a in e['solb']+[sh,e['calf']] and b in e['solb']+[sh,e['calf']])])
    def skirtmem(s):
        pv=s.g['pelvis'][0];sl=lambda *x:s.slide.update(frozenset(q) for q in x);s.mem(pv,'skirt pin',cy((0,0,274),(0,0,302),5.),'Pin')
        for i,(k,sg) in enumerate((('L',1),('R',-1))):
            L=s.leaf[sg];F0=L[0]['F'];b0=L[0]['b'];A,S,C='Skirt arm '+k,'Skirt shoe '+k,'Skirt car '+k;z=(286.,280.)[i];pin=ap(F0,[[0,-2,-8.]])[0]
            for b,h in((A,(0,0,z)),(S,pin),(C,F0[:3,3])): s.obj[b]=[];s.bpar[b]='hips';s.bhead[b]=np.array(h,float)
            at=lambda b,n,m,kind,F=F0:s.mem(b,n+' '+k,m.apply_transform(F),kind)
            s.mem(A,'skirt arm hub '+k,cy((0,0,z-2.4),(0,0,z+2.4),8.5,24),'Shoe');s.mem(A,'skirt arm '+k,bx((0,3.4,z-2.2),(sg*70,10.6,z+2.2)),'Shoe');s.mem(A,'skirt strut '+k,cy((sg*68,7,z),(sg*(abs(pin[0])-6),7,pin[2]-2),3.2),'Shoe')
            s.mem(A,'skirt slot '+k,bx((sg*(abs(pin[0])-20),4.5,pin[2]-2.4),(sg*(abs(pin[0])+(1 if i==0 else 8)),9.5,pin[2]+2.4)),'Rail')
            at(S,'skirt shoe',bx((-9,-9,-9),(9,6,-5.5)),'Shoe');at(S,'skirt hinge',cy((-2,-2,-8),(12,-2,-8),2.2),'Pin')
            at(C,'skirt car',bx((-5.8,-46,-5.3),(5.8,0,-2.9)),'Rail')
            for d in(-1,1): at(b0,'skirt guide %+d'%d,bx((d*6.2,-128,-5.2),(d*8.4,-1,-2.6)),'Rail')
            for p in L:          # every panel runs on the upper edge of the one before it
                l=p['l'];r_=dict(((1,0),(2,0),(3,2),(4,1))).get(l);Q=p['F'];P=ap(np.linalg.inv(Q),p['P']);t=P[P[:,1]>-6];a,b=t[:,0].min(),t[:,0].max()
                if l<3: at(p['b'],'skirt rail %d'%l,bx((a+1,-1,-2.6),(b-1,2.6,-.2)),'Rail',Q)
                if r_ is None: continue
                o=[x for x in L if x['l']==r_][0];mid=ap(np.linalg.inv(Q),o['F'][:3,3][None])[0,0];e_=a if mid<0 else b;d=1 if mid<0 else -1;u0=e_+d*(2 if l<3 else 11)
                dn=(l-r_)*s.c['kp'];at(p['b'],'skirt hook %d'%l,bx((u0,-2,-2.6),(u0+d*7,5.6,-.2)),'Shoe',Q);at(p['b'],'skirt hook bar %d'%l,bx((u0,3.2,-2.6-dn),(u0+d*7,5.6,-.2)),'Shoe',Q);at(p['b'],'skirt hook tip %d'%l,bx((u0+d*2,1.6,-2.4-dn),(u0+d*5,4,-.4-dn)),'Pin',Q)
            X=[A,S,C]+[p['b'] for p in L];sl(*[(a,b) for a in X for b in X if a!=b],(pv,A),(pv,S))
        sl(('Skirt arm L','Skirt arm R'))
    # ---- the skirt: ten flat panels in two leaves of five
    def panels(s):
        s.kf=[]
        for b in s.sk:
            P=np.vstack([t.reshape(-1,3) for n,t in s.skobj[b] if not n.startswith('LTI')]);c=P.mean(0);a=np.arctan2(c[1],c[0]);best=None
            for da in np.radians(np.arange(-8,8.1,.5)):
                for ti in np.radians(np.arange(25,40,.5)):
                    n=np.array([np.cos(a+da)*np.cos(ti),np.sin(a+da)*np.cos(ti),np.sin(ti)]);q=np.ptp(P@n)
                    if best is None or q<best[0]: best=(q,a+da,ti,n)
            _,az,ti,n=best;u=np.array([-np.sin(az),np.cos(az),0]);w=np.cross(n,u);w=w if w[2]>0 else -w;F=np.eye(4);F[:3,0]=u;F[:3,1]=w;F[:3,2]=n;top=(P@w).max();F[:3,3]=u*((P@u).min()+(P@u).max())/2+w*top+n*(P@n).max()      # origin: middle of the upper edge, on the outer face
            s.kf.append(dict(b=b,F=F,az=np.degrees(az),P=P,sg=1 if c[0]>0 else -1))
        for sg in(1,-1):
            L=sorted([k for k in s.kf if k['sg']==sg],key=lambda k:abs(((k['az']-(0 if sg>0 else 180)+180)%360)-180));s.leaf[sg]=L
            for l,k in enumerate(L):
                k['l']=l;d=((0 if sg>0 else 180)-k['az']+180)%360-180;k['d']=d;F0=L[0]['F'];G=rot((0,0,0),(0,0,1),d)@k['F'];Y=F0@T([0,0,s.c['kp']*l]);k['C']=Y@np.linalg.inv(G)
    def extra(s):
        super().extra();pv=s.g['pelvis'][0];th=s.c['kt']
        for k in s.kf:
            b=k['b'];n=[m for m,_ in s.skobj[b] if not m.startswith('LTI')][0];H=hullm(k['P']);nn=k['F'][:3,2];s.obj[b]=[];s.body[b]=pv;s.sol[b]=[(n,H-H.translate(tuple(-nn*th)))]
    def skirtD(s,D,f):
        c=s.c;t=c['t'];P=D[s.g['pelvis'][0]];g=1-pr(*t['kspread'],f);off=1-pr(*t['kset'],f);hy,hz,ta,li=c['kH'];iF=np.linalg.inv
        for sg in(1,-1):
            k='L' if sg>0 else 'R';turn=1-pr(*t['kturn'+k],f);up=1-pr(*t['kdown'+k],f);L=s.leaf[sg];F0=L[0]['F'];tl=np.degrees(np.arcsin(F0[2,2]))
            az=rot((0,0,0),(0,0,1),sg*90.*turn);A=az@F0       # hanging, turned to the back
            # hinge line on the upper edge; the leaf tilts and slides up behind the rear legs
            h0=A[:3,3];h1=np.array([0,hy,hz]);til=(ta-tl)*turn;B=T((h1-h0)*turn*1.)@rot(h0,A[:3,0],-til) if turn>0 else np.eye(4)
            w=(B@A)[:3,1];nn=(B@A)[:3,2];k='L' if sg>0 else 'R';B=T(nn*turn*(c['kn'][0 if sg>0 else 1]))@B;D['Skirt arm '+k]=P@az;D['Skirt shoe '+k]=P@B@az;D['Skirt car '+k]=P@T(w*36.*up)@B@az;B=T(w*li*up)@B
            for k in L:
                C=k['C'];r=Rotation.from_matrix(C[:3,:3]).as_rotvec()*off;q=(rot((0,0,0),(0,0,1),k['d'])@k['F'])[:3,3];M=np.eye(4);M[:3,:3]=Rotation.from_rotvec(r).as_matrix();q1=q+(ap(C,q[None])[0]-q)*off;M[:3,3]=q1-M[:3,:3]@q
                D[k['b']]=P@B@az@M@rot((0,0,0),(0,0,1),k['d']*g)
