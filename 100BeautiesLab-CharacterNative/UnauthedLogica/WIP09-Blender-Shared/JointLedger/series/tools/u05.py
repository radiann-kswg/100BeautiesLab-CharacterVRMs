import os,sys;sys.path[:0]=['bl','bl/bi'];from model import *
C05=dict(hip=(0.0,301.0),dx=20.0,shin=60.0,foot=0.0,ly=3.0,pz=9.6,hx=89.5,disp=28.0,bay=1,
 t=dict(head=(2,20),railT=(7,21),visor=(6,24),door_open=(8,22),door_out=(8,20),wide=(1,9),swing=(20,52),shin=(26,36),foot=(28,42),dx=(44,54),door_close=(50,62),drop=(46,60),ext=(20,34),ret=(64,76),cap=(36,52),uarm=(36,52),fore_x=(36,52),fore_z=(48,62),hand=(48,70),ant_up=(66,84),ant_turn=(58,68),disp=(54,66),lid=(50,60),cheek=(1,7),cheekc=(19,29),neck=(8,20),railB=(8,20),nest=(56,66)))
class U(Bi):
    def __init__(s,u='05',cfg=C05):
        super().__init__(u,cfg);g=s.g;hy,hz=s.c['hip'];s.edit()
    def legsil(s,to,frames=(1,)):
        """silhouette (plan view) of both legs in the frame of a body, over the given frames"""
        g=s.g;out=[]
        for f in frames:
            D=s.D(f);iH=np.linalg.inv(D[to])
            for k in 'LR':
                for r in('hip','shin','foot'):
                    for b in g[r+k]: out.append(ap(iH@D[b],np.vstack([t.reshape(-1,3) for _,t in s.obj[b]])))
        return np.vstack(out)
    def legsil3(s,to):
        g=s.g;D=s.D(1);iH=np.linalg.inv(D[to]);out=[]
        for k in 'LR':
            for r in('hip','shin','foot'):
                for b in g[r+k]:
                    q=ap(iH@D[b],np.vstack([t.reshape(-1,3) for _,t in s.obj[b]]));q=q[q[:,2]>550]
                    if len(q)>8 and np.ptp(q[:,2])>2: out.append(q)
        return out
    def edit(s):
        g=s.g;hy,hz=s.c['hip'];W=104.;hm=g['helmet'][0]
        # the hole the folded legs need, seen from above
        L=s.legsil(hm);s.hole=L[L[:,2]>555][:,:2];s.hole2=L[L[:,2]>606][:,:2]
        L=s.legsil(g['railT'][0],(1,21,22,23,24,25,26));s.holeT=L[L[:,2]>536][:,:2]
        # closed armour from the hulls (the source skins are open where parts used to overlap)
        s.wall={}
        for b in g['side']:
            sg=np.sign(s.bnd([b])[0][0]);P=s.pts(b,'side shell')
            s.wall['L' if sg>0 else 'R']=shrink(hullm(P),P,(sg*84,2,439),4.5)^poly(sbox(sg,(125.4,-84,340),(127.4,88,560)))
            s.pts0=getattr(s,'pts0',{});s.pts0[b]=P;s.shell(b,'side shell',(sg*84,2,439),4.)
            for v in g['vent']:
                if s.bnd([v])[0][0]*sg<0: continue
                V=np.vstack([x for _,x in s.obj[v]]);zs=V.mean(1)[:,2];cl=[]
                for z in np.sort(np.unique(zs)):
                    if not cl or z-cl[-1][-1]>4: cl.append([z])
                    else: cl[-1].append(z)
                for c_ in cl:
                    q=V[(zs>=c_[0]-.1)&(zs<=c_[-1]+.1)].reshape(-1,3);lo,hi=q.min(0),q.max(0);s.carve([b],sbox(sg,(100,lo[1],lo[2]),(170,hi[1],hi[2])))
        for i,k in enumerate('LR'):
            sg=1-2*i;s.shell(g['cap'+k][0],'cap',(sg*112,0,512),3.5,open_=(0,0,-14));s.shell(g['fore'+k][0],'forearm',(sg*182,-16,378),3.5,open_=(0,0,14))
        for ab in 'AB': s.shell(g['back'+ab][0],'back shell',(0,84,392 if ab=='A' else 489),4.)
        for b in g['pelvis']: s.shell(b,'pelvis plate' if 'plate' in s.lab[b] else 'pelvis',(0,0,340),0 if 'plate' in s.lab[b] else 6.)
        # helmet: what is left of the lower edge between the outer skin and the hole
        P=s.pts(hm,'V2_helmet');P=P[P[:,2]<606];H=hullm(P);H=shrink(H,P,(0,0,600),2.2)^poly(box((-200,-200,562),(200,200,600)));I=shrink(hullm(P),P,(0,0,612),5.5);ring=H-(I^poly(box((-200,-200,566),(200,200,700))));s.sol[hm]=[('V2_helmet A',ring)]
        Lh=s.legsil3(hm);HZ=593.5;Pa=s.pts(hm,'V2_helmet');Pa=Pa[Pa[:,2]<640]
        O=shrink(hullm(Pa),Pa,(0,0,600),-.7);Oi=shrink(hullm(Pa),Pa,(0,0,612),3.4);legs=[hullm(q) for q in Lh];O2=shrink(hullm(Pa),Pa,(0,0,600),1.)
        for i,k in enumerate('LR'):           # side flap: hinged under the ear, swings outwards while the legs pass
            sg=1-2*i;b='Cheek '+k;s.obj[b]=[];s.body[b]=hm;fl=(O-Oi)^poly(prism(s.hole,.3,570.5,HZ))^poly(sbox(sg,(58,-95,560),(125,95,HZ)))
            for q in legs: fl=fl-(shrink(q,mt(q)[0],mt(q)[0].mean(0),-.5)^O2)
            s.sol[b]=[('V2_helmet A',fl)]
        s.carve([hm],prism(s.hole,.8,500.,HZ+.4));s.carve([hm],box((-58,60,500),(58,130,573.5)))
        for z0,z1 in ((HZ+.4,602.),(602.,611.)):
            q=np.vstack(Lh);q=q[q[:,2]>z0-3];s.carve([hm],prism(q[:,:2],-1.4,z0-.01,z1))
        s.vy=-88.
        for i,k in enumerate('LR'): s.carve([hm],sbox(1-2*i,(62.8,-125,550),(69.2,-70,618)))
        # upper rail: hole with a rim
        rt=g['railT'][0];pT=prism(s.holeT,1.,500.,600.);rim=poly(prism(s.holeT,4.,541.,553.8));s.carve([rt],pT);s.carve([rt],box((-103,-72,500),(103,76,600)));s.sol[rt]=[('V2_rail top',rim-poly(pT)-poly(box((-103,-72,500),(103,76,600))))]
        for sg in(1,-1):
            s.carve([rt],sbox(sg,(124.6,-85,500),(128.2,89,600)));s.carve([rt],sbox(sg,(103,80,500),(115,92,600)))
            q=np.array([(122,86),(134,52)],float);d=(q[1]-q[0])/np.linalg.norm(q[1]-q[0]);n=np.array([-d[1],d[0]]);C_=[q[0]-d*6+n*7.5,q[0]-d*6-n*7.5,q[1]+d*6+n*7.5,q[1]+d*6-n*7.5];s.carve([rt],prism(np.array(C_)*[sg,1],0.,500.,600.))
        # back doors: shells split at the middle; gate: rear of the lower rail, split at the middle
        for i,k in enumerate('LR'):
            hb=[((1 if i else -1,0,0),0.0)]
            for ab in 'AB': s.carve(g['back'+ab][:1] ,hb,new='Door %s %s'%(ab,k))
            s.carve(g['railB'],hb+box((-W,56,300),(W,120,345)),new='Gate '+k)
        for ab in 'AB':
            for b in g['back'+ab]: del s.obj[b];s.sol.pop(b,None)
        s.carve(g['railB'],box((-W,-84,300),(W,56.01,345)));s.carve(['Gate L','Gate R'],box((-101,50,300),(101,70,345)))
        # frame: rear foot beam removed, rear posts moved outwards (legs pass between them)
        s.carve(g['frame'],box((-W,50,300),(W,120,346)));s.carve(g['frame'],box((-130,20,300),(130,72,346)))
        s.carve(g['frame'],box((-125,60,346),(125,120,538)))
        for b in g['side']:
            P=s.pts0[b];sg=np.sign(P[:,0].mean());fb=[q for q in g['frame'] if sum(s.bnd([q]))[0]*sg>0][0]
            s.sol[fb]=s.sol.get(fb,[])+[('V2_core frame '+('B' if sg>0 else 'A'),shrink(hullm(P),P,(sg*84,2,439),5.)^poly(sbox(sg,(112,82,338),(127,100,546))))]
        for b in g['side']: sg=np.sign(s.pts0[b][:,0].mean());s.carve([b],sbox(sg,(0,-82,300),(106,86,570)));s.carve([b],sbox(sg,(0,80,300),(100,130,570)))
        for b in g['door']: s.carve([b],box((-115,-98,450),(115,-60,570)))
        # shins and calves are sleeves over the hip; slots for the hip shaft
        for i,k in enumerate('LR'):
            for b in g['shin'+k]:
                for key,o in (('shin armour',[(0,0,14),(0,14,0)]),('calf',[(0,0,14),(0,-14,0)])):
                    if key in s.lab[b]:
                        P=s.pts(b,key);s.shell(b,key,(P.min(0)+P.max(0))/2,3.5,open_=o);s.carve([b],box((-130,-10,hz-s.c['shin']-12),(130,10,270)))
        for i,k in enumerate('LR'): s.carve(g['shin'+k],[((-(1-2*i),0,0),-116.6)])
        # pelvis: open at the top and behind, round the hip axis
        th=np.radians(np.arange(-90,91,15));c=np.array([0,hy,hz])
        for b in g['pelvis']:
            s.carve([b],[((-1,0,0),W),((1,0,0),W),((0,0,-1),-(hz-17)),((0,-1,0),30.)])
            for a0,a1 in zip(th[:-1],th[1:]):       # outside r=46, wedge by wedge
                am=(a0+a1)/2;d=np.array([0,np.cos(am),np.sin(am)]);l=np.array([0,-np.sin(a0),np.cos(a0)]);r=np.array([0,np.sin(a1),-np.cos(a1)])
                s.carve([b],[(-d,-(46.+d@c)),(-l,-l@c),(-r,-r@c),((-1,0,0),W),((1,0,0),W)])
        if s.c['bay']:
            
            q=np.sqrt(.5);ch=lambda y0,y1,z0,z1,c_:[p for p in box((0,y0,z0),(0,y1,z1)) if not p[0][0]]+[((0,-q,-q),q*(-y0-z0)-q*c_),((0,q,-q),q*(y1-z0)-q*c_)]
            s.carve(g['side'],ch(-79,83,433,570,16));s.carve(g['side'],ch(-59,33,366,433.01,12))
        for i,k in enumerate('LR'):
            sg=1-2*i;s.carve(g['cap'+k],[((sg,0,0),159.)],new='Cap in '+k);s.carve(g['fore'+k],[((sg,0,0),158.)],new='Fore in '+k)
        s.bake();s.obj={b:[(n,t) for n,t in l if len(t)] for b,l in s.obj.items()};s.obj={b:l for b,l in s.obj.items() if l}
    def D(s,f):
        c,t,g=s.c,s.c['t'],s.g;u=lambda k:1-pr(*t[k],f);hy,hz=c['hip'];D={}
        rel=lambda b,U=1.0:T(np.asarray(U)*s.rel[b]);TOR=np.eye(4)
        for b in g['neck']: D[b]=TOR
        for b in g['frame']+g['door']: D[b]=rel(b,u('wide'))
        for b in g['disp']: D[b]=T([0,c['disp']*u('disp'),s.rel[b][2]*u('disp')])
        for b in g['side']: D[b]=rel(b,u('wide'))
        for b in g['vent']: D[b]=T([(1 if s.bnd([b])[0][0]>0 else -1)*-34*u('wide'),0,0])
        for b in g['railB']+['Gate L','Gate R']: D[b]=rel(g['railB'][0],u('railB'))
        for b in g['railT']: D[b]=rel(b,u('railT'))
        H=rel(g['helmet'][0],u('head'))
        for b in g['helmet']: D[b]=H
        # visor: parallel link, arc of radius r round the ear side
        for b in g['visor']:
            e=(s.rel[b]-s.rel[g['helmet'][0]])[1:];v=s.arc(e,s.c.get('visor_r',62.),1-u('visor'));D[b]=H@T([0,*v])
        for i,b in enumerate(g['ant']):
            lo,hi=s.bnd([b]);D[b]=H@T([0,0,-88*u('ant_up')])@rot([0,17,775],(1,0,0),-90*u('ant_turn'))
        for b in g['pelvis']: D[b]=T([0,0,c['pz']*u('drop')])
        P=T([0,0,c['pz']*u('drop')])
        for i,k in enumerate('LR'):
            sg=1-2*i;hd=u('door_open')if f<=t['door_open'][1] else (1-pr(*t['door_close'],f))*0;op=pr(*t['door_open'],f)*(1-pr(*t['door_close'],f))
            s.op=op;yo=42*u('door_out');za=s.rel[g['backA'][0]][2]*u('nest');zb=s.rel[g['backB'][0]][2]*u('nest')
            ox=sg*c.get('door_x',17.)*ss(op*1.4);M=T([ox,yo+14*op,0])@rot([sg*c['hx'],99,0],(0,0,1),-sg*112*op);D['Door hinge '+k]=T([ox,yo+14*op,za])
            D['Door A '+k]=M@T([0,0,za]);D['Door B '+k]=M@T([0,-5.*u('nest'),zb]);D['Gate '+k]=D[g['railB'][0]]@rot([sg*102.5,76.5,0],(0,0,1),-sg*118*op)
            L=P@T([-sg*c['dx']*u('dx'),c['ly']*u('dx'),0])@rot([0,hy,hz],(1,0,0),180*u('swing'))
            for b in g['hip'+k]: D[b]=L
            Ls=L@T([0,0,c['shin']*u('shin')])
            for b in g['shin'+k]: D[b]=Ls
            for b in g['foot'+k]: D[b]=Ls@T([0,0,c['foot']*u('foot')])
            cr=s.rel[g['cap'+k][0]];wx=np.array([s.rel[[q for q in g['frame'] if sum(s.bnd([q]))[0]*sg>0][0]][0],0,0]);CP=T((cr-wx)*u('cap')+wx*u('wide'))
            for b in g['cap'+k]+g['uarm'+k]: D[b]=CP
            D['Cheek '+k]=H@rot([sg*99,0,594],(0,1,0),-sg*c.get('flap',20.)*pr(*t['cheek'],f)*(1-pr(*t['cheekc'],f)))
            D['Cap in '+k]=CP@T([sg*31*u('cap'),0,0])
            for b in g['elb'+k]: D[b]=T([*((s.rel[b]-wx)[:2]*u('cap')+wx[:2]*u('wide')),s.rel[b][2]*u('fore_z')])
            fr=s.rel[g['fore'+k][0]];fr=np.array([*cr[:2],fr[2]]);FA=T([*((cr-wx)[:2]*u('cap')+wx[:2]*u('wide')),fr[2]*u('fore_z')])
            for b in g['fore'+k]: D[b]=FA
            D['Fore in '+k]=FA@T([sg*17*u('cap'),0,0])
            for b in g['hand'+k]:
                d=s.rel[b]-fr;v=s.arc2(d[:2]*[sg,1],86.,1-u('hand'))*[sg,1];s.ha=getattr(s,'ha',{});s.ha[k]=s.hc[2]-s.hc[1];s.ext=c.get('ext',50.)*pr(*t['ext'],f)*(1-pr(*t['ret'],f));a_=s.hc[2];v=v+s.ext*np.array([np.cos(a_)*sg,np.sin(a_)]);D[b]=FA@T([*v,d[2]*u('hand')])
        if s.kind: s.memD(D,f)
        s.linkD(D)
        for b in s.obj:
            if b not in D: D[b]=np.eye(4);s.miss=getattr(s,'miss',set())|{b}
        return D
    def members(s):
        g=s.g;hy,hz=s.c['hip'];fr=g['frame'];A_,B_=(fr if s.bnd([fr[0]])[0][0]<-50 else fr[::-1]);nk=g['neck'][0];hm=g['helmet'][0];rt=g['railT'][0];rb=g['railB'][0];pv=g['pelvis'][0];ds=g['disp'][0]
        my=-67.
        # neck: two columns stand on a bridge under the neck; helmet and upper rail climb them
        for x in(-14,14): s.mem(nk,'neck column %+d'%x,cy((x,my,462),(x,my,577),4.2),'Rail');s.mem(hm,'helmet sleeve %+d'%x,cy((x,my,565),(x,my,577),6.6),'Shoe')
        for x in(-27,27): s.mem(nk,'rail column %+d'%x,cy((x,my,462),(x,my,557),3.2),'Rail');s.mem(rt,'upper rail sleeve %+d'%x,cy((x,my,543),(x,my,557),5.4),'Shoe');s.mem(rt,'upper rail lug %+d'%x,bx((x-4,my-24,546),(x+4,my-3,554)),'Shoe')
        s.mem(nk,'neck bridge',bx((-33,my-4,556),(33,-28,561)),'Rail');s.mem(nk,'column foot',bx((-33,my-4,462),(33,my+4,468)),'Rail')
        s.mem(hm,'visor recess',bx((-84,-82,610),(84,-80,650)),'Lid')
        # visor: parallel bars on both cheeks
        vz=s.g['visor'][0];lo,hi=s.bnd([vz]);s.arc((s.rel[vz]-s.rel[hm])[1:],62.,1.);cc=s.arcc;s.vb=[]
        for i,k in enumerate('LR'):
            sg=1-2*i;s.bpar['Cheek '+k]='head';s.bhead['Cheek '+k]=(sg*99,0,594)
            for y in(-48,48): s.mem(hm,'cheek hinge %s%d'%(k,y),cy((sg*98,y-5,595),(sg*98,y+5,595),2.4),'Pin')
            s.mem('Cheek '+k,'cheek knuckle '+k,cy((sg*98,-42,594),(sg*98,42,594),1.8),'Shoe')
        for i,k in enumerate('LR'):
            sg=1-2*i
            for j,dz in enumerate((-4.5,4.5)):
                q=np.array([sg*66,s.vy+dz,(lo[2]+hi[2])/2+dz]);p=q+[0,*cc];b='Link visor %s%d'%(k,j);s.obj[b]=[];s.bpar[b]='head';s.bhead[b]=p;s.vb.append((b,p));s.mem(b,'visor %s%d'%(k,j),cy(p,q,2.2),'Link')
                s.mem(hm,'visor pivot %s%d'%(k,j),cy(p-[4,0,0],p+[4,0,0],3.6),'Pin');s.mem(vz,'visor pin %s%d'%(k,j),cy(q-[4,0,0],q+[4,0,0],3),'Pin')
        for b,_ in s.vb: s.slide|={frozenset((b,hm)),frozenset((b,vz))}
        s.slide|={frozenset(('Cheek '+k,hm)) for k in 'LR'}|{frozenset(('Lid '+k+j,rt)) for k in 'LR' for j in('','2')}|{frozenset(('Lid '+k,'Lid '+k+'2')) for k in 'LR'}|{frozenset((hm,nk)),frozenset((rt,nk)),frozenset((ds,g['frame'][0])),frozenset((ds,g['frame'][1]))}
        for x in(-7,7): s.mem(pv,'waist rod %+d'%x,cy((x,-64,296),(x,-64,352),3.2),'Rail');s.mem(rb,'waist sleeve %+d'%x,cy((x,-64,312),(x,-64,324),5.4),'Shoe')
        s.mem(rb,'waist bracket',bx((-13,-92,314),(13,-68,322)),'Shoe');s.slide|={frozenset((pv,rb))}
        for i,b in enumerate(g['ant']):
            lo,hi=s.bnd([b]);q=np.vstack([x for _,x in s.obj[b]]).reshape(-1,3);q=q[q[:,2]<lo[2]+12];x=(q[:,0].min()+q[:,0].max())/2;s.mem(hm,'antenna tube %d'%i,cy((x,17,664),(x,17,lo[2]+3),5.2),'Shoe');s.slide|={frozenset((b,hm))}
        # hip shaft, telescoping shank
        s.mem(pv,'hip shaft',cy((-97,hy,hz),(97,hy,hz),7.5),'Rail')
        for i,k in enumerate('LR'):
            sg=1-2*i;h=g['hip'+k][0];sh=g['shin'+k][0];lo,hi=s.bnd(g['hip'+k]);xc=sg*70.
            s.mem(pv,'hip bearing %s'%k,cy((sg*89,hy,hz),(sg*96,hy,hz),9.4),'Shoe')
            for d in(-15,15): s.mem(h,'shank rod %s%+d'%(k,d),cy((xc+d,hy-4,hz-8),(xc+d,hy-4,hz-150),4.6),'Rail');s.mem(sh,'shank sleeve %s%+d'%(k,d),cy((xc+d,hy-4,hz-64),(xc+d,hy-4,hz-49),7.4),'Shoe')
            # back door: sleeve on the frame post, two bars, door hinge; the lower shell runs on rods of the upper one
            post=[q for q in fr if sum(s.bnd([q]))[0]*sg>0][0];px=sg*109.;b='Door sleeve '+k;c_='Door carriage '+k;h_='Door hinge '+k;hx=s.c['hx']
            for q in(b,c_,h_): s.obj[q]=[];s.bpar[q]='chest';s.bhead[q]=(px,90,400)
            s.mem(post,'door post %s'%k,cy((px,86,344),(px,86,544),4.5),'Rail')
            for z in(384,430):
                s.mem(b,'door sleeve %s %d'%(k,z),cy((px,86,z-8),(px,86,z+8),8),'Shoe');s.mem(b,'rod sleeve %s %d'%(k,z),cy((px+sg*7,79,z),(px+sg*7,93,z),5.5),'Shoe')
                s.mem(c_,'door rod %s %d'%(k,z),cy((px+sg*7,30,z),(px+sg*7,99,z),2.8),'Rail');s.mem(c_,'hinge arm %s %d'%(k,z),bx((sg*94.5,96,z-4),(px+sg*11,102,z+4)),'Shoe');s.mem(h_,'hinge rod %s %d'%(k,z),cy((sg*80,99,z),(sg*(hx+3),99,z),2.4),'Rail');s.mem('Door A '+k,'door knuckle %s %d'%(k,z),cy((sg*hx,99,z-13),(sg*hx,99,z-4),3.2),'Pin')
                s.mem('Door A '+k,'door strap %s %d'%(k,z),bx((sg*72,97.5,z-12),(sg*hx,100.5,z-5)),'Shoe')
            s.mem(h_,'hinge pin %s'%k,cy((sg*hx,99,369),(sg*hx,99,436),1.8),'Pin');s.slide|={frozenset(x) for x in ((h_,c_),(h_,'Door A '+k),(h_,post),(c_,'Door A '+k),(c_,'Door B '+k),(h_,'Door B '+k),(c_,g['side'][0]),(c_,g['side'][1]))}
            for x in(30,62): y=s.shell_y('Door A '+k,sg*x)-5;s.mem('Door A '+k,'shell rod %s%d'%(k,x),cy((sg*x,y,356),(sg*x,y,470),2.4),'Rail');s.mem('Door B '+k,'shell shoe %s%d'%(k,x),cy((sg*x,y,452),(sg*x,y,466),4.4),'Shoe')
            s.mem(rb,'gate pin %s'%k,cy((sg*102.5,76.5,317),(sg*102.5,76.5,331),2.6),'Pin');s.mem('Gate '+k,'gate knuckle %s'%k,cy((sg*102.5,76.5,319),(sg*102.5,76.5,329),4.2),'Shoe')
            for j,z in enumerate((548.6,545.2)):
                b='Lid %s%s'%(k,'2' if j else '');s.obj[b]=[];s.bpar[b]='chest' if j==0 else 'Lid '+k;s.bhead[b]=(sg*92,0,z);x1=103.5-21*j;s.mem(b,'lid %s%d'%(k,j),bx((sg*(x1-22),-78,z),(sg*x1,78,z+2.6)),'Lid')
            v,q=mt(s.wall[k]);s.mem(post,'bay wall %s'%k,trimesh.Trimesh(v,q,process=False),'Lid')
            # shoulder: two bars; arm: telescoping rod; hand: parallel bars under the forearm
            s.link('shoulder '+k,post,(sg*134,52,522),g['cap'+k][0],(sg*172,49,522),(22.,24.),(0,0,-1.),4.2,par='leftShoulder' if i==0 else 'rightShoulder')
            s.mem(post,'shoulder arm %s'%k,cy((sg*122,86,522),(sg*134,52,522),4.5),'Rail')
            ua=g['uarm'+k][0];fo=g['fore'+k][0];lo,hi=s.bnd([ua]);xa=(lo[0]+hi[0])/2;lf,hf=s.bnd([fo]);s.mem(ua,'arm rod %s'%k,cy((xa,-5,lo[2]+20),(xa,-5,hf[2]-30),6),'Rail');s.mem(fo,'arm sleeve %s'%k,cy((xa,-5,hf[2]-16),(xa,-5,hf[2]-3),9.5),'Shoe')
            s.slide|={frozenset(x) for x in ((ua,fo),(ua,g['elb'+k][0]),(ua,'Fore in '+k),('Door A '+k,'Door B '+k),('Door sleeve '+k,'Door carriage '+k),(post,'Door carriage '+k),(post,'Door sleeve '+k),('Door carriage '+k,'Door A '+k),(rb,'Gate '+k),(h,sh),(pv,h),(pv,sh),(pv,g['shin'+k][1]))}
            hd=g['hand'+k][0];lh,hh=s.bnd([hd]);b='Link hand '+k;s.obj[b]=[];s.bpar[b]='leftHand' if i==0 else 'rightHand'
            d=s.rel[hd]-s.rel[fo];d[:2]=(s.rel[hd]-s.rel[g['cap'+k][0]])[:2];s.arc2(d[:2]*[sg,1],86.,1.);c=s.hc[0]*[sg,1];zb=hh[2]-6;s.hb=getattr(s,'hb',{})
            q=np.array([(lh[0]+hh[0])/2+sg*28,(lh[1]+hh[1])/2,zb])
            v=-c/np.linalg.norm(c);v3=np.array([*v,0])
            for j,o in enumerate((-9,9)):
                b='Link hand %s%d'%(k,j);b2=b+' rod';qq=q+[sg*o,o,0];p=qq+[c[0],c[1],0];par='leftLowerArm' if i==0 else 'rightLowerArm'
                for x,y in((b,par),(b2,b)): s.obj[x]=[];s.bpar[x]=y;s.bhead[x]=p
                s.hb[b]=(k,p,None);s.hb[b2]=(k,p,v3);s.mem(b,'hand tube %s%d'%(k,j),cy(p,qq-v3*14,4.6),'Shoe');s.mem(b2,'hand rod %s%d'%(k,j),cy(p+v3*8,qq,3),'Rail')
                s.mem(hd,'hand pin %s%d'%(k,j),cy(qq-[0,0,6],qq+[0,0,6],4.4),'Pin');s.slide|={frozenset((b,b2)),frozenset((b2,hd)),frozenset((b,'Hand slide '+k)),frozenset((b2,'Hand slide '+k)),frozenset((b,hd))}
            s.slide|={frozenset(('Hand slide '+k,x)) for x in (fo,'Fore in '+k,'Link hand %s0'%k,'Link hand %s1'%k)}
            b='Hand slide '+k;s.obj[b]=[];s.bpar[b]='leftLowerArm' if i==0 else 'rightLowerArm';p=q+[c[0],c[1],0];s.mem(b,'hand slide %s'%k,bx(p-[5,18,5],p+[5,18,5]),'Shoe')
            s.mem(fo,'hand rail %s'%k,cy(p-[0,0,6],p+[0,0,62],4),'Rail')
        if s.obj.get('Link hand L')==[]: del s.obj['Link hand L'],s.obj['Link hand R']
        # display: two rods through the frame's front beams
        for z in(352,528): [s.mem(ds,'display rod %d %d'%(z,x),cy((x,-106,z),(x,-74,z),2.2),'Rail') for x in(-20.5,20.5)]
    def shell_y(s,b,x):
        t=np.vstack([q for _,q in s.obj[b]]).reshape(-1,3);return float(t[np.abs(t[:,0]-x)<12][:,1].min())
    def memD(s,D,f):
        for i,k in enumerate('LR'):
            for j in(0,1): D['Lid %s%s'%(k,'2' if j else '')]=D[s.g['railT'][0]]@T([(1-2*i)*21*(j+1)*(1-pr(*s.c['t']['lid'],f)),0,0])
        c,t,g=s.c,s.c['t'],s.g;u=lambda k:1-pr(*t[k],f)
        for b,p in s.vb: a=s.va;D[b]=D[g['helmet'][0]]@rot(p,(1,0,0),np.degrees(a))
        for i,k in enumerate('LR'):
            sg=1-2*i;za=D['Door A '+k][2,3];fb=s.g['frame'];post=[b for b in fb if sum(s.bnd([b]))[0]*sg>0][0];D['Door sleeve '+k]=D[post]@T([0,0,za]);D['Door carriage '+k]=D[post]@T([0,42*u('door_out')+14*s.op,za])
        for b,(k,p,vv) in s.hb.items():
            sg=1 if k=='L' else -1;dz=(D[g['hand'+k][0]]@np.linalg.inv(D[g['fore'+k][0]]))[2,3];sl=D[g['fore'+k][0]]@T([0,0,dz]);D['Hand slide '+k]=sl;D[b]=sl@rot(p,(0,0,1),np.degrees(s.ha[k])*sg)@T(np.zeros(3) if vv is None else vv*s.ext)
    def arc(s,e,r,v):
        # point on a circle of radius r through 0 (v=1) and e (v=0), bulging outwards (-y)
        e=np.array(e);L=np.linalg.norm(e);r=max(r,L/2+.5);n=np.array([e[1],-e[0]])/L;n=n if n[0]>0 else -n;c=e/2+n*np.sqrt(r*r-L*L/4);a0=np.arctan2(*(e-c)[::-1]);a1=np.arctan2(*(-c)[::-1]);d=(a1-a0+np.pi)%(2*np.pi)-np.pi;a=a0+d*v
        s.arcc=c;s.va=a-a1;return c+r*np.array([np.cos(a),np.sin(a)])
    def arc2(s,e,r,v):
        # plan view (x outwards, y back): 0 at v=1, e at v=0, bulging outwards and to the front
        e=np.array(e);L=np.linalg.norm(e);r=max(r,L/2+.5);n=np.array([e[1],-e[0]])/L;n=n if n[0]<0 else -n;c=e/2+n*np.sqrt(r*r-L*L/4);a0=np.arctan2(*(e-c)[::-1]);a1=np.arctan2(*(-c)[::-1]);d=(a1-a0+np.pi)%(2*np.pi)-np.pi
        a=a0+d*v;s.hc=(c,a1,a);return c+r*np.array([np.cos(a),np.sin(a)])
    def world(s,f):
        D=s.D(f);lo=min((ap(D[b],t.reshape(-1,3))[:,2].min()) for b,l in s.obj.items() for _,t in l);return D,lo
def report(U_,D,th=1.0,n=40):
    h=U_.hits(D,th);nm=lambda b:U_.lab.get(b,b)[:16];return len(h),sum(h.values()),sorted([(round(float(v),1),nm(a),nm(b)) for (a,b),v in h.items()],reverse=True)[:n]
if __name__=='__main__':
    m=U();print('tz',m.tz,'rest',[m.lab[b] for b in m.rest]);m.cm()
    for f in (1,88):
        D,lo=m.world(f);n,s_,l=report(m,D);P=np.vstack([ap(D[b],t.reshape(-1,3)) for b,k in m.obj.items() for _,t in k]);z0=lo if f==88 else 0
        Z=P-[0,0,-m.tz*0];c=[0,0,0]
        if f==1:
            core=[0,0,175-m.tz];r=np.linalg.norm(P-core,axis=1);print('core radius',r.max().round(1),'lowest above floor',(lo+m.tz).round(1))
            print('outside 175.5:',sorted([(round(float(np.linalg.norm(ap(D[b],t.reshape(-1,3))-core,axis=1).max()),1),m.lab.get(b,b)) for b,k in m.obj.items() for _,t in k if np.linalg.norm(ap(D[b],t.reshape(-1,3))-core,axis=1).max()>175.5],reverse=True))
        print('f',f,'pairs',n,round(float(s_)));[print('  ',x) for x in l]
    print('miss',[m.lab.get(b,b) for b in getattr(m,'miss',[])])
