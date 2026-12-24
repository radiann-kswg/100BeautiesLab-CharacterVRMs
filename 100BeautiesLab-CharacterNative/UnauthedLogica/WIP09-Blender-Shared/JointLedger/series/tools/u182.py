# 182 (Lucca).  The four legs keep their armour outside: folded, they are the lower half of the core like petals of a bud, and the torso, telescoped to
# 2/3 of its height, sits down between them.  Reference body = the arch of the hip beam (D = 1), the floor is found per frame.
from quad import *
PZ=182.                     # height of the core centre in the frame of the arch
AZ=36.                      # azimuth of a leg from the x axis, standing
CORE=dict(azc=47.,lat=-32.,tilt=-40.,rb=127.,col=45.,calf=33.,headz=-164.,up=-135.,low=-71.,fx=17.5,lx=21.5,cheek=52.,chy=19.,chz=-114.,chin=40.,pky=-6.,pkz=-146.,pkl=37.,
  podx=-50.,podz=-136.,pody=7.,plow=48.,fore=114.,elb=88.,hz=0.,hx=0.,cht=8.,pkt=8.,spz=-45.,spx=30.,stz=20.,col_z=-168.,fbz=4.,fby=6.,pr=(28.,20.),prz=0.,ring=30.,ringz=-30.)
LG={'LF':('group1',1,-1),'RF':('group0',-1,-1),'LH':('group3',1,1),'RH':('group2',-1,1)}
class U(Quad):
    dz=0.
    def __init__(s):
        c={**QB,**dict(psi=90-AZ,S=(0.,0.),N=(33.,33.),V={'blade':8.,'window':8.,'':8.},w=0.,col=45.,dz=0.,bR=None,sw=1),**CORE};c['t']=T182;Bi.__init__(s,'182',c);s.p=dict(dy=0.);s.miss=[]
        L=s.L={v:k for k,v in s.lab.items()};s.lft=lambda k:1 if k=='L' else -1;s.Z0=PZ;s.tz=175.-PZ;s.q={}
        for q,(gr,sg,fb) in LG.items():
            b=lambda n:L[gr+' '+n];e=dict(sg=sg,fb=fb,i=0 if fb<0 else 1,hip=[b('hip'),b('G')],arm=b('shin armour'),calf=b('calf'),toe=[],foot=[b('shoe'),b('cuff')],cd=[],dec=[b('blade'),b('window')],psi=90-AZ,xm=0.)
            r,o=np.sin(np.radians(90-AZ)),np.cos(np.radians(90-AZ));e['M']=M=np.array([[sg*o,-fb*r,0],[sg*r,fb*o,0],[0,0,1.]]);M4=np.eye(4);M4[:3,:3]=M;e['M4']=M4;e['ac']=0.;s.q[q]=e
        s.edit()
    # ---- geometry
    def hipbox(s,q,e): pass
    def feet(s,q,e):
        b=e['foot'][0];P=s.loc(e,b,'shoe');n=[m for m,_ in s.obj[b] if m.endswith('shoe')][0]
    def cutp(s,b,key,new,planes):
        """the closed armour (and the ornaments) of b inside the planes becomes the body new"""
        s.carve([b],planes,new=new)
    def edit(s):
        L=s.L;s.legs();cl=s.obj
        half=lambda ax,sg,v:[(tuple(-sg*np.eye(3)[ax]),-sg*v)]      # sg*x >= sg*v
        hb,rg=L['hip beam'],L['belly ring']
        for q,e in s.q.items(): s.carve([hb],half(0,e['sg'],e['sg']*45.)+half(1,e['fb'],0.),new='Bar '+q)
        for n,fb in(('Prow F',-1),('Prow R',1)): s.carve([hb],half(1,fb,fb*80.),new=n)
        for k in 'LR': s.carve([rg],half(0,s.lft(k),0.),new='Ring '+k)
        s.obj.pop(rg)
        for k,b in (('L',L['core frame B']),('R',L['core frame A'])):
            sg=s.lft(k);s.carve([b],box((-200,-90,200),(200,-36,385)));s.carve([b],half(2,-1,309.),new='Low '+k)
            sp=L['spine rail1' if k=='L' else 'spine rail-1'];s.carve([sp],half(2,-1,300.),new='Stub '+k)
        ch=L['Seat no 182'];P=s.pts(ch,'breast base');s.shell(ch,'breast base',(0,-40,315),3.5,open_=(0,14,0),P=P)
        for k in 'LR':
            sg=s.lft(k);s.carve([ch],half(0,sg,sg*62.)+half(2,-1,272.),new='Cheek low '+k);s.carve([ch],half(0,sg,sg*62.),new='Cheek '+k)
        s.carve([ch],half(2,-1,272.),new='Chin');s.carve(['Chin'],half(1,1,-108.))
        bp=L['back pack'];P=s.pts(bp,'back pack');s.shell(bp,'back pack',(0,91,323),3.,open_=(0,-14,0),P=P);s.carve([bp],half(2,-1,288.),new='Pack low')
        for k in 'LR':
            sg=s.lft(k);pod=L['L pod' if k=='L' else 'R no'];pre='V2_%s '%k;nm=lambda x:pre+x
            A=np.vstack([t.reshape(-1,3) for n,t in s.obj[pod] if n in(nm('pod'),nm('pod edge'))]);c0=(A.min(0)+A.max(0))/2;c0[2]=A[:,2].min();s.obj[pod]=[(n,t) for n,t in s.obj[pod] if n not in(nm('pod'),nm('pod edge'))]
            s.sol.setdefault(pod,[]).append((nm('pod'),hollow(hullm(A),A,c0,2.6,(0,0,-14))))
            i=[n for n,_ in s.obj[pod]].index(nm('pod lower'));n,t=s.obj[pod].pop(i);B=t.reshape(-1,3);c1=(B.min(0)+B.max(0))/2;b='Sleeve '+k;s.obj[b]=[];s.body[b]=pod;s.sol[b]=[(n,hollow(hullm(B),B,c1,2.,[(0,0,-14),(0,0,14)]))]
            fo=L[k+' forearm'];F_=s.pts(fo,'forearm');c2=(F_.min(0)+F_.max(0))/2;s.shell(fo,'forearm',c2,2.4,open_=[(0,0,14),(0,0,-14)],P=c2+(F_-c2)*[.97,1,1])
    # ---- motion
    def legD(s,D,f,u):
        c=s.c
        for q,e in s.q.items():
            A=e['A'];c0=(A.min(0)+A.max(0))/2;v=u('fold');a=np.radians(c['lat'])
            b_=c0[1]+(c['rb']*np.cos(a)-c0[1])*u('legin');z_=c0[2]+(PZ+c['rb']*np.sin(a)-c0[2])*u('legup');az=(c['azc']-AZ)*e['sg']*e['fb']*u('yaw')
            L=rot((0,0,0),(0,0,1),az)@s.W(e,T([c0[0],b_,z_])@rot((0,0,0),(1,0,0),c['tilt']*v)@T(-c0));e['L']=L
            X=lambda a,b,z:s.W(e,T([a,b,z]));Ca=L@X(0,c['N'][e['i']]*u('calf'),0);co=X(0,0,-c['col']*u('collar'));D[e['arm']]=L;D[e['calf']]=Ca;D['Collar '+q]=L@co;D['Calf collar '+q]=Ca@co
            for b in e['dec']: D[b]=L@X(0,-s.depth(b)*u('win'),0)
            sh,cu=e['foot'];D[cu]=L@X(0,0,14*u('foot'));D[sh]=L@s.W(e,T([0,0,s.c.get('shz',46.)*u('foot')])@rot((0,c['shp'][0],c['shp'][1]),(1,0,0),c['shr']*u('foot')))
            for b in e['hip']: D[b]=L@X(0,0,-c['hs']*u('hip'))
            D['Bar '+q]=s.barD(e,L@X(0,0,-c['hs']*u('hip')),u)
    def D(s,f):
        c=s.c;t=c['t'];u=lambda k:1-pr(*t[k],f);L=s.L;D={b:np.eye(4) for b in s.obj};s.legD(D,f,u)
        D['Prow F'],D['Prow R']=s.prow(-1,u),s.prow(1,u);D[L['front block']]=D['Prow F']@T([0,c['fby']*u('block'),c['fbz']*u('block')])
        D[L['brow']]=T([0,0,c['headz']*u('head')]);D[L['collar']]=D[L['neck']]=D[L['brow']]
        CH=T([0,c['chy']*u('chest'),c['chz']*u('torso')])@rot((0,-110,397),(1,0,0),c['cht']*u('chest'));D[L['Seat no 182']]=CH;D['Chin']=CH@T([0,5*u('chin'),c['chin']*u('chin')])
        PK=T([0,c['pky']*u('pack'),c['pkz']*u('torso')])@rot((0,100,397),(1,0,0),-c['pkt']*u('pack'));D[L['back pack']]=PK;D['Pack low']=PK@T([0,-4.5*u('chin'),c['pkl']*u('chin')])
        for k in 'LR':
            sg=s.lft(k);fr=L['core frame B' if k=='L' else 'core frame A'];D[fr]=T([-sg*c['fx']*u('wide'),0,c['up']*u('torso')]);D['Low '+k]=T([-sg*c['lx']*u('wide'),0,c['low']*u('sit')]);D['Ring '+k]=T([-sg*c['ring']*u('wide'),0,c['ringz']*u('sit')])
            sp=L['spine rail1' if k=='L' else 'spine rail-1'];D[sp]=T([-sg*c['spx']*u('wide'),0,(c['up']+c['spz'])*u('torso')]);D['Stub '+k]=T([-sg*c['spx']*u('wide'),0,(c['low']+c['stz'])*u('sit')])
            ck=T([-sg*c['cheek']*u('cheek'),4*u('cheek'),0]);D['Cheek '+k]=CH@ck;D['Cheek low '+k]=CH@T([-sg*4*u('chin'),4*u('chin'),c['chin']*u('chin')])@ck
            pod=L['L pod' if k=='L' else 'R no'];PD=T([sg*c['podx']*u('podin'),c['pody']*u('podin'),c['podz']*u('torso')]);D[pod]=PD;D[L[k+' shoulder axle']]=PD
            D['Sleeve '+k]=PD@T([-2.*sg*u('ext'),0,c['plow']*u('ext')]);FO=PD@T([-sg*4*u('ext'),0,c['fore']*u('ext')]);D[L[k+' forearm']]=FO;D[L[k+' elbow']]=D[L[k+' conductor']]=PD@T([-sg*4*u('ext'),0,c['elb']*u('ext')])
            h=L['Seat %s pin00'%k];lo,hi=(s.hb0 if hasattr(s,'hb0') else s.hb)[k];ce=(lo+hi)/2;D[h]=FO@T([0,0,c['hz']*u('hand')])@T([sg*c['hx']*u('hand'),-ce[1]*u('hand'),0])@rot(ce,(0,0,1),sg*90*u('wrist'))
        s.extraB(D,f,u);s.linkD(D)
        return D
    def prow(s,fb,u): return T([0,-fb*s.c['pr'][0 if fb<0 else 1]*u('prow'),s.c['prz']*u('prow')])
    def barD(s,e,H,u):
        """the arm of the hip beam turns about its root and keeps pointing at the hip"""
        p0=np.array([e['sg']*44.,e['fb']*104.,214.]);h=s.hipc(e);PR=s.prow(e['fb'],u);q=ap(np.linalg.inv(PR)@H,h);a=(h-p0)/np.linalg.norm(h-p0);b=(q-p0)/np.linalg.norm(q-p0);e['bl']=np.linalg.norm(q-p0)-np.linalg.norm(h-p0);w=np.cross(a,b);n=np.linalg.norm(w)
        return PR if n<1e-9 else PR@rot(p0,w/n,np.degrees(np.arctan2(n,a@b)))
    def hipc(s,e): return np.array([0,163.,214.])@e['M']
    def pelvisD(s,f,u): return np.eye(4)
    @property
    def hb(s): return {k:s.R and s.bnd([s.L['Seat %s pin00'%k]]) for k in 'LR'}
    def extraB(s,D,f,u):
        c=s.c
        for q,e in s.q.items():
            if 'Shoe ankle '+q in s.obj: D['Shoe ankle '+q]=e['L']@s.W(e,T([0,0,c['shz']*u('foot')]))
        for k in 'LR':
            if 'Shoe wrist '+k in s.obj: sg=s.lft(k);ce=sum(s.hb0[k])/2;D['Shoe wrist '+k]=D[s.L[k+' forearm']]@T([sg*c['hx']*u('hand'),-ce[1]*u('hand'),0])
    def members(s,joints=True):
        s.hb0=s.hb;s.bake();s.span={}
        if joints: s.D0={f:s.D(f) for f in range(1,89)};s.joints()
    def ln(s,A,pA,B,pB,k=3.):
        d=[np.linalg.norm(ap(D[A],np.array(pA,float))-ap(D[B],np.array(pB,float))) for D in s.D0.values()];L=max(d)/2+k;s.span[A,B,tuple(pA)]=(round(min(d)),round(max(d)));return L,L
    def joints(s):
        L,c=s.L,s.c;sl=lambda *x:s.slide.update(frozenset(q) for q in x);HB,BR,NK=L['hip beam'],L['brow'],L['collar'];CH,PK=L['Seat no 182'],L['back pack'];ro=lambda b,n,a,z,r=3.:s.mem(b,n,cy(a,z,r),'Rail');sv=lambda b,n,a,z,r=5.4:s.mem(b,n,cy(a,z,r),'Shoe')
        for y in(-28,28): ro(BR,'neck post %d'%y,(0,y,392),(0,y,432),5.)
        s.mem(NK,'neck bridge',bx((-50,-31,390),(50,31,396)),'Shoe');sl((NK,BR),(NK,L['neck']),(BR,L['neck']))
        for k in 'LR':
            sg=s.lft(k);X=lambda x,y,z:(sg*x,y,z);fr=L['core frame B' if k=='L' else 'core frame A'];lo='Low '+k;ri='Ring '+k;sp=L['spine rail1' if k=='L' else 'spine rail-1'];st='Stub '+k;ck='Cheek '+k;cl='Cheek low '+k
            pod=L['L pod' if k=='L' else 'R no'];ax=L[k+' shoulder axle'];sle='Sleeve '+k;fo=L[k+' forearm'];el=L[k+' elbow'];co=L[k+' conductor'];h=L['Seat %s pin00'%k];wr='Shoe wrist '+k
            # torso: folding knees between the arch and the lower frame, posts between the two halves of the frame
            for y in(0,28):
                s.link('lift %s%d'%(k,y),HB,X(32,y,214),lo,X(77,y,262),s.ln(HB,X(32,y,214),lo,X(77,y,262)),(0,-1 if y<9 else 1,0),3.2,par='hips');s.mem(lo,'lift lug %s%d'%(k,y),bx(X(77,y-4,258),X(88,y+4,266)),'Shoe')
                ro(lo,'frame post %s%d'%(k,y),X(80,y+11,242),X(80,y+11,336),3.);s.mem(lo,'post foot %s%d'%(k,y),bx(X(78,y+7,242),X(89,y+15,248)),'Shoe');sv(fr,'frame sleeve %s%d'%(k,y),X(80,y+11,318),X(80,y+11,330),6.);s.mem(fr,'sleeve lug %s%d'%(k,y),bx(X(82,y+7,320),X(89,y+15,328)),'Shoe')
            sl((lo,fr),(HB,lo),(HB,fr))
            s.link('ring '+k,HB,X(38,0,216),ri,X(82,0,218),s.ln(HB,X(38,0,216),ri,X(82,0,218)),(0,0,-1),2.6,par='hips');sl((ri,lo),(ri,HB))
            for y in(-34,34): s.link('neck %s%d'%(k,y),fr,X(76,y,384),NK,X(46,y,393),s.ln(fr,X(76,y,384),NK,X(46,y,393)),(0,1 if y>0 else -1,0),3.);s.mem(fr,'neck lug %s%d'%(k,y),bx(X(76,y-4,380),X(88,y+4,388)),'Shoe')
            sl((fr,NK),(fr,BR),(fr,L['neck']))
            # chest: two pairs of folding arms on the centre line (the cheeks slide in on both sides of them); back pack: the same at its edges
            for w,B,z,zz,x in(('hi',fr,336,336,30),('lo',lo,286,292,40)):
                s.link('chest %s %s'%(w,k),B,X(x,-40,z),CH,X(x-22,-118,zz),s.ln(B,X(x,-40,z),CH,X(x-22,-118,zz)),(0,0,1),3.);s.mem(B,'chest beam %s %s'%(w,k),bx(X(x,-41,z-3),X(83,-35,z+3)),'Shoe')
            for w,B,z,zz,x in(('hi',fr,358,360,82),('lo',lo,284,294,84)):
                s.link('pack %s %s'%(w,k),B,X(x,66,z),PK,X(48 if w=='hi' else 64,110,zz),s.ln(B,X(x,66,z),PK,X(48 if w=='hi' else 64,110,zz)),(0,0,1),3.);s.mem(B,'pack lug %s %s'%(w,k),bx(X(x,62,z-4),X(89,70,z+4)),'Shoe')
            sl((CH,fr),(CH,lo),(PK,fr),(PK,lo))
            # chest: the cheeks run on rods behind the plate, the lower edges on posts
            for z in(296,344):
                z+=4*sg;ro(ck,'cheek rod %s%d'%(k,z),X(66,-117,z),X(12,-117,z),2.8);s.mem(ck,'cheek foot %s%d'%(k,z),bx(X(64,-126,z-4),X(70,-112,z+4)),'Shoe');sv(CH,'cheek sleeve %s%d'%(k,z),X(46,-117,z),X(57,-117,z),4.8);s.mem(CH,'cheek sleeve lug %s%d'%(k,z),bx(X(46,-138,z-4),X(57,-120,z+4)),'Shoe')
            ro('Chin','chin post '+k,X(28,-122,250),X(28,-122,306),2.8);s.mem('Chin','chin foot '+k,bx(X(24,-136,250),X(32,-119,256)),'Shoe');sv(CH,'chin sleeve '+k,X(28,-122,276),X(28,-122,286),4.8);s.mem(CH,'chin lug '+k,bx(X(24,-138,277),X(32,-125,285)),'Shoe')
            ro(cl,'cheek post '+k,X(112,-84,250),X(112,-84,306),2.8);s.mem(cl,'cheek post foot '+k,bx(X(109,-87,250),X(121,-81,256)),'Shoe');sv(ck,'cheek post sleeve '+k,X(112,-84,276),X(112,-84,286),4.8);s.mem(ck,'cheek post lug '+k,bx(X(114,-87,277),X(121,-81,285)),'Shoe')
            ro('Pack low','pack post '+k,X(40,112,268),X(40,112,322),2.8);s.mem('Pack low','pack foot '+k,bx(X(36,109,268),X(44,120,274)),'Shoe');sv(PK,'pack sleeve '+k,X(40,112,292),X(40,112,302),4.8);s.mem(PK,'pack guide '+k,bx(X(36,114,293),X(44,121,301)),'Shoe')
            sl((ck,CH),(cl,ck),(cl,'Chin'),(cl,CH),('Chin',CH),(ck,'Chin'),('Pack low',PK),('Cheek L','Cheek R'))
            # spine stubs
            s.link('stub '+k,fr,X(80,-44,372),sp,X(80,-34,392),s.ln(fr,X(80,-44,372),sp,X(80,-34,392)),X(-1,0,0),2.6);ro(st,'stub post '+k,X(82,-23,244),X(82,-23,292),4.);sv(lo,'stub sleeve '+k,X(82,-23,262),X(82,-23,270),6.);sl((sp,fr),(st,lo),(st,HB),(sp,lo))
            # arm
            s.mem(fr,'shoulder bearing '+k,trimesh.creation.annulus(r_min=24.3,r_max=28.,height=8.,sections=24).apply_transform(rot((0,0,0),(0,1,0),90)).apply_translation(X(84,0,376)),'Shoe');sl((fr,ax),(ax,pod),(lo,ax))
            for y in(-52,54): s.mem(pod,'pod tube %s%d'%(k,y),cy(X(166,y,364),X(166,y,416),4.6),'Shoe');ro(sle,'sleeve rod %s%d'%(k,y),X(166,y,322),X(166,y,376),2.6);s.mem(sle,'sleeve rod foot %s%d'%(k,y),bx(X(162,y-3,322),X(170,y+(9 if y>0 else -9)*.8,328)),'Shoe')
            for n_,x,y in(('a',149,-22),('b',194,0)):
                w=134 if x<170 else 208;ro(sle,'fore rod %s%s'%(k,n_),X(x,y,282),X(x,y,344),2.6);s.mem(sle,'fore rod foot %s%s'%(k,n_),bx(X(min(x,w),y-3,338),X(max(x,w),y+3,344)),'Shoe');sv(fo,'fore sleeve %s%s'%(k,n_),X(x,y,278),X(x,y,289),4.6);s.mem(fo,'fore lug %s%s'%(k,n_),bx(X(min(x-3,w+6) if x<170 else x+3,y-3,279),X(x-3 if x<170 else w-3,y+3,288)),'Shoe')
            ro(fo,'elbow rod '+k,X(178,-5,262),X(178,-5,318),3.);sl((pod,sle),(sle,fo),(pod,fo),(el,fo),(el,pod),(el,sle),(co,el),(co,fo),(co,sle),(ax,fo),(ax,sle))
            ce=sum(s.hb0[k])/2;s.obj[wr]=[];s.bpar[wr]='leftLowerArm' if k=='L' else 'rightLowerArm';s.bhead[wr]=[ce[0],ce[1],236];s.mem(wr,'wrist shoe '+k,bx((ce[0]-7,ce[1]-7,230),(ce[0]+7,ce[1]+7,238)),'Shoe')
            s.mem(fo,'wrist rail '+k,bx((ce[0]-3,-40,235),(ce[0]+3,14,239)),'Rail');s.mem(h,'wrist shaft '+k,cy((ce[0],ce[1],182),(ce[0],ce[1],234),5.),'Pin');s.mem(h,'wrist base '+k,bx((ce[0]-46,ce[1]-5,181),(ce[0]+46,ce[1]+5,185)),'Shoe');sl((wr,fo),(wr,h),(h,fo),(h,sle),(wr,sle))
        for y,n,b in((-1,'F','Prow F'),(1,'R','Prow R')):
            for x in(-30,30): ro(b,'prow rod %s%d'%(n,x),(x,y*104,213),(x,y*36,213),2.8);sv(HB,'prow sleeve %s%d'%(n,x),(x,y*62,213),(x,y*74,213),4.8)
            sl((HB,b))
        FB=L['front block']
        for x in(-26,26): s.mem(FB,'block post %d'%x,bx((x-4,-118,208),(x+4,-96,214)),'Shoe')
        sl((FB,'Prow F'),(FB,HB))
        # legs
        for q,e in s.q.items():
            Mi=e['M4'].T;add=lambda b,n,m,kind:s.mem(b,n+' '+q,m.apply_transform(Mi),kind);hp,G=e['hip'];sh,cu=e['foot'];A=e['arm'];Ca=e['calf'];an='Shoe ankle '+q;bar='Bar '+q;pr_='Prow F' if e['fb']<0 else 'Prow R';legs=[hp,G,sh,cu,A,Ca,an,'Collar '+q,'Calf collar '+q]+e['dec']
            s.obj[an]=[];s.bpar[an]=s.par[sh];P_=[s.lab[A]];s.bhead[an]=np.array([0,c['shp'][0],c['shp'][1]])@e['M']
            for a in(-42,42): add(A,'hip rail %d'%a,cy((a,194,104),(a,194,152),2.6),'Rail');add(A,'hip rail foot %d'%a,bx((a,191,104),(a+np.sign(a)*11,197,110)),'Shoe');add(hp,'hip tube %d'%a,cy((a,194,142),(a,194,198),4.6),'Shoe');add(hp,'hip shoe %d'%a,bx((np.sign(a)*28,190,190),(a+np.sign(a)*3,198,198)),'Shoe')
            for a in(-46.,46.): add(Ca,'calf rod %d'%a,cy((a,186,104),(a,238,104),2.),'Rail');add(A,'calf sleeve %d'%a,bx((a-2.6,212,101),(a+2.6+np.sign(a)*1.5,220,107)),'Shoe')
            for a in(-16,16): add(A,'ankle rail %d'%a,cy((a,259,34),(a,259,104),2.8),'Rail');add(an,'ankle shoe %d'%a,cy((a,259,36),(a,259,46),5.),'Shoe');add(an,'ankle arm %d'%a,bx((a-3,c['shp'][0]-3,37),(a+3,256,43)),'Shoe');add(sh,'ankle knuckle %d'%a,cy((a+np.sign(a)*3.6,c['shp'][0],40),(a+np.sign(a)*10,c['shp'][0],40),5.),'Shoe');add(sh,'ankle post %d'%a,bx((a+np.sign(a)*3.6,c['shp'][0]-4,16),(a+np.sign(a)*10,c['shp'][0]+4,40)),'Shoe')
            add(an,'ankle pin',cy((-28,c['shp'][0],40),(28,c['shp'][0],40),2.4),'Pin')
            h=np.array([0,163.,214.]);p0=np.array([e['sg']*44.,e['fb']*104.,214.]);hw=s.hipc(e);d=(hw-p0)/np.linalg.norm(hw-p0);s.mem(bar,'hip bar '+q,cy(p0+d*30,hw+d*s.c.get('hbar',10.),5.),'Rail');s.mem(hp,'hip ball '+q,trimesh.creation.icosphere(subdivisions=2,radius=9.5).apply_translation(hw),'Pin')
            s.mem(pr_,'bar ball '+q,trimesh.creation.icosphere(subdivisions=2,radius=8.).apply_translation(p0),'Pin');s.mem(bar,'bar socket '+q,cy(p0+d*5,p0+d*18,9.),'Shoe')
            for b in e['dec']:
                Q=s.loc(e,b);o=Q.mean(0);add(b,'post '+s.lab[b][-6:],cy((o[0],Q[:,1].min()-12,o[2]),(o[0],Q[:,1].mean(),o[2]),3.),'Pin')
            sl(*[(x,y) for x in legs for y in legs if x<y],(bar,pr_),(bar,hp),(bar,G),(bar,A),(bar,HB),(hp,pr_))
T182=dict(fold=(14,40),legin=(14,40),legup=(10,44),yaw=(20,44),calf=(30,42),collar=(34,46),win=(60,70),foot=(26,44),hip=(20,44),block=(30,44),prow=(28,42),head=(1,26),neck=(10,26),chest=(8,20),torso=(4,28),chin=(24,36),pack=(8,20),wide=(24,38),sit=(4,28),cheek=(26,40),podin=(20,36),ext=(36,56),hand=(20,36),wrist=(54,68))
CORE.update(shp=(225.,40.),shr=90.,hs=60.,shz=46.)
CORE.update(pr=(39.0, 0),**{'azc': 46.7, 'lat': -33.7, 'tilt': -38.2, 'rb': 127.9, 'headz': -162.9, 'up': -127.7, 'low': -76.3, 'fx': 20.2, 'lx': 16.4, 'cheek': 52.1, 'chy': 12.3, 'chz': -98.2, 'cht': 8.0, 'chin': 20, 'pky': 6.4, 'pkz': -129.7, 'pkt': -8.1, 'pkl': 70.0, 'podx': -49.3, 'podz': -143.8, 'pody': 6.1, 'hx': 3.8, 'hz': 30.4, 'fbz': 0.8, 'fby': -8.8, 'ring': 41.4, 'ringz': 1.7, 'spz': -50.7, 'spx': 25.1, 'stz': -22.1, 'fore': 105.7, 'prz': 26.0})
CORE.update(headz=-164.5)
