# four-legged units (00, 112, 273): the legs fold up into the torso, the front pair through the chest, the rear pair through the back.
# Every leg is built in its own frame (a: outwards to the side when folded, b: outwards, z) and all four share this code.
from biped import *
QT=dict(wide=(1,9),head=(2,20),railT=(7,21),railB=(6,18),visor=(6,24),cap=(4,20),uarm=(4,20),fore_x=(4,20),fore_z=(16,30),hand=(12,34),ext=(7,17),ret=(30,42),neckup=(2,16),lid=(56,68),
  door_out=(8,20),door_open=(14,28),door_close=(62,76),gate_open=(16,28),gate_close=(62,74),hatch_o=(18,32),hatch_c=(62,78),disp=(56,68),nest=(66,76),drop=(20,32),dip=(20,32),undip=(54,66),
  swing=(30,54),shin=(38,52),collar=(46,58),foot=(46,58),calf=(56,64),flank=(52,62),yaw=(54,66),win=(62,72),cheek=(1,7),cheekc=(19,29),nape=(18,32),fin=(10,22))
QB=dict(psi=45.,th=(8.,8.),S=(50.,50.),N=(8.,8.),V=14.,d=(0.,0.),tb=0.,yH=(80.,92.),col=0.,w=0.,bH=93.,zH=304.,xm=51.4,dip=62.,hang=125.,bR=None,pz=3.,my=-85.,armback=20.,fin=(8.,36.),waist=((41.,106.),(-62.,104.)),px=None,silF=(1,20,24,28,30,32,34,36),sa=1.,bs=None)
LEG=dict(LF=('leftFront',1,-1),RF=('rightFront',-1,-1),LH=('left',1,1),RH=('right',-1,1))
class Quad(Bip):
    def __init__(s,u,cfg):
        c={**QB,**cfg};c['t']={**QT,**cfg.get('t',{})};super().__init__(u,c)
    def regroup(s):
        g=s.g
        if not g['backA']:                       # one-piece back: two halves of it become the doors
            b=[x for x in s.obj if 'back shell' in s.lab[x]][0];n,t=[q for q in s.obj[b] if 'back shell' in q[0]][0];s.latx=0.;s.src=b;l,r=split(t,np.array([1.,0,0]),0.)
            for k,x in(('A',l),('B',r)): q='back '+k;s.obj[q]=[(n,x)];s.lab[q]='back shell '+k;s.rel[q]=s.rel[b];s.body[q]=b;g['back'+k]=[q];s.par[q]='chest'
            del s.obj[b]
        s.q={}
        for q,(par,sg,fb) in s.c.get('legs',LEG).items():
            on=lambda *p:[b for b in s.obj if s.par[b] in ([dict(UpperLeg='Third',LowerLeg='ThirdShin',Foot='ThirdPad')[x] for x in p] if par=='Third' else [par+x for x in p])];has=lambda bs,k:[b for b in bs if any(k in n for n,_ in s.obj[b])]
            low,ft=on('LowerLeg'),on('Foot');e=dict(sg=sg,fb=fb,i=0 if fb<0 else 1,hip=on('UpperLeg'),arm=has(low,'shin armour')[0],calf=has(low,'calf')[0],toe=has(ft,'toe'),foot=[b for b in ft if 'toe' not in s.lab[b]])
            e['cd']=has(low,'knee');e['dec']=[b for b in low if b not in [e['arm'],e['calf']]+e['cd']]
            ps=s.c['psi'];ps=e['psi']=ps[q] if isinstance(ps,dict) else ps;r,o=(2**-.5,)*2 if ps==45. else (np.sin(np.radians(ps)),np.cos(np.radians(ps)));e['xm']=s.c['xm'][q] if isinstance(s.c['xm'],dict) else s.c['xm'];e['M']=M=np.array([[sg*o,-fb*r,0],[sg*r,fb*o,0],[0,0,1.]]);s.q[q]=e
            M4=np.eye(4);M4[:3,:3]=M;e['M4']=M4;e['ac']=0.
        for q,e in s.q.items():
            for b in e['cd']: pass
    def W(s,e,X): return e['M4'].T@X@e['M4']
    def loc(s,e,b,key=None): return np.vstack([t.reshape(-1,3) for n,t in s.obj[b] if (key is None or key in n) and not n.startswith('LTI')])@e['M'].T
    def out(s,e,m): return m.transform(np.c_[e['M'].T,np.zeros(3)])
    def legdims(s): s.hs=[]
    def legb(s,k): return [b for q in s.q if q[0]==k for b in s.lb[q]]
    # ---- legs
    def legs(s):
        c=s.c;s.lb={};s.hipsol={};s.pmove=[];s.gy=86.5+s.p['dy']
        for q,e in s.q.items():
            i=e['i'];S,N,V,w,col=c['S'][i],c['N'][i],c['V'],c['w'],c['col'];A,C=s.loc(e,e['arm'],'shin armour'),s.loc(e,e['calf'],'calf');hipP=np.vstack([s.loc(e,b) for b in e['hip'] if 'hip' not in s.lab[b]])
            for P in(A,C): m_=(A[:,0].min()+A[:,0].max())/2;P[:,0]=m_+(P[:,0]-m_)*c['sa']
            lo,hi=A[:,0].min(),A[:,0].max();e['ac']=(lo+hi-w)/2;e['seam']=sb=C[:,1].max();e['A'],e['C']=A,C;bR=e['bR']=c['bR'][i] if c['bR'] else sb+6+N+7
            c0=(A.min(0)+A.max(0))/2;c0[1]=A[:,1].min();cc=(C.min(0)+C.max(0))/2;cc[1]=sb;ea,ec=np.abs(A-c0).max(0),np.abs(C-cc).max(0)
            def shell(P,c_,o,t): return hollow(hullm(P),P,c_,t,o)
            oa=[(0,0,14),(0,-14,0)];oc=[(0,0,14),(0,14,0)]
            CC=C.copy();rx=min(1.,(ea[0]-4.4)/ec[0]);
            CC=cc+(C-cc)*[rx,1,1-4.4/ec[2]];lip=CC[CC[:,1]>sb-1.5]+[0,6.5,0];CC=np.vstack([CC,lip]);c2=cc+[0,6.5,0]
            sols={'arm':shell(A,c0,oa,3.5),'calf':shell(CC,c2,oc,3.)}
            far=lambda x:poly(box((x,-300,-300),(500,500,600)));tops=lambda z:poly(box((-300,-300,z),(500,500,600)))
            if w:
                xc=hi-w-1.
                for k,P,c_,o,t in(('arm',A,c0,oa,3.),('calf',CC,c2,oc,2.6)):
                    x=np.abs(P-c_).max(0);Q=c_+(P-c_)*[1,1-4.2/x[1],1-4.2/x[2]];F=shell(Q,c_,o,t);sols[k+'F']=F^far(xc-9);sols[k]=sols[k]-far(xc)
            if col:
                zt=A[:,2].max()
                for k,P,c_,o,t in(('arm',A,c0,oa,3.),('calf',CC,c2,oc,2.4)):
                    x=np.abs(P-c_).max(0);tt=4.2 if k=='arm' else 3.6;Q=c_+(P-c_)*[1-tt/x[0],1-tt/x[1],1];sols[k+'C']=shell(Q,c_,o,t)^tops(zt-col-9);sols[k]=sols[k]-tops(zt-col-1)
            # room for the thigh while the shin slides over it, for the ornaments that sink into the armour
            for k in sols:
                n=N if k.startswith('calf') else 0.;l=S-(col if k.endswith('C') else 0.);
                for piece in s.pieces(e,hipP): sols[k]=sols[k]-hullm(np.vstack([piece+[0,-n,0],piece+[0,-n,-l]]))-(hullm(np.vstack([piece,piece+[0,-n,0]])) if n else m3.Manifold())
            for b in e['dec']:
                P=s.loc(e,b);h=poly([((n[0],0.,n[1]),d) for n,d in prism(P[:,[0,2]],.8,0,1)[:-2]]+[((0,-1,0),-max(sb+8,P[:,1].min()-s.depth(b)-1.)),((0,1,0),400.)])
                if c.get('sw'): h=hullm(np.vstack([P*1.,P-[0,s.depth(b)+1.,0]]));h=h+h.translate((.9,0,0))+h.translate((-.9,0,0))
                for k in sols:
                    if k.startswith('arm'): sols[k]=sols[k]-(h if not k.endswith('F') else h+h.translate((w,0,0)))
            nm=dict(arm=[n for n,_ in s.obj[e['arm']] if 'shin armour' in n and not n.startswith('LTI')][0],calf=[n for n,_ in s.obj[e['calf']] if n.endswith('calf') and not n.startswith('LTI')][0])
            for b in(e['arm'],e['calf']): s.obj[b]=[(n,t) for n,t in s.obj[b] if n.startswith('LTI') or not('shin armour' in n or n.endswith('calf'))]
            body={'arm':e['arm'],'calf':e['calf'],'armF':'Flank '+q,'calfF':'Calf flank '+q,'armC':'Collar '+q,'calfC':'Calf collar '+q}
            for k,m in sols.items():
                b=body[k]
                if b not in s.obj: s.obj[b]=[];s.body[b]=e['arm']
                s.sol.setdefault(b,[]).append((nm[k[:4].rstrip('FC')] if k.startswith('calf') else nm['arm'],s.out(e,m)))
            e['solb']=[body[k] for k in sols]
            s.feet(q,e);s.hipbox(q,e)
            s.lb[q]=e['hip']+[e['arm'],e['calf']]+[b for b in e['solb'] if b not in(e['arm'],e['calf'])]+e['cd']+e['dec']+e['foot']+e['toe']
    def pieces(s,e,P):
        """the thigh in slices along z, as convex pieces, a little larger"""
        out=[]
        for z0,z1 in zip(np.linspace(P[:,2].min()-.1,P[:,2].max()+.1,5)[:-1],np.linspace(P[:,2].min()-.1,P[:,2].max()+.1,5)[1:]):
            x=P[(P[:,2]>=z0-3)&(P[:,2]<=z1+3)]
            if len(x)>8: h=x.mean(0);out.append(h+(x-h)*(1+1.2/np.abs(x-h).max(0)))
        return out
    def feet(s,q,e):
        c=s.c;tb=c['tb']
        if not tb: return
        sl=[b for b in e['foot'] if 'sole' in s.lab[b]][0];he=[b for b in e['foot'] if 'heel' in s.lab[b]];P=s.loc(e,sl,'sole');c0=(P.min(0)+P.max(0))/2;H=hullm(P);t0=min(s.loc(e,b)[:,1].min() for b in e['toe']);bs=t0+4.
        half=lambda lo,hi:poly(box((-300,lo,-300),(500,hi,600)));zt=P[:,2].max();x=np.abs(P-c0).max(0);I=c0+(P-c0)*(1-3./x)
        rear=(H^half(-300,bs-tb-.5))+(hullm(I)^half(-300,bs+7.));front=(H-hullm(c0+(P-c0)*(1-2.4/x)))^half(bs,500);n=[m for m,_ in s.obj[sl] if m.endswith('sole') and not m.startswith('LTI')][0]
        s.obj[sl]=[(m,t) for m,t in s.obj[sl] if m!=n];s.sol[sl]=[(n,s.out(e,rear))];tb_=e['toe'][0];s.sol.setdefault(tb_,[]).append((n,s.out(e,front)));gaps=[]
        for b in e['toe']:
            for m in [m for m,_ in s.obj[b] if 'toe' in m and not m.startswith('LTI')]:
                T_=s.loc(e,b,m);ct=(T_.min(0)+T_.max(0))/2;ct[2]=T_[:,2].min();ct[1]=T_[:,1].min();K=hollow(hullm(T_),T_,ct,2.4,[(0,-14,0),(0,0,-14)]);s.sol.setdefault(b,[]).append((m,s.out(e,K-(hullm(P)))));s.obj[b]=[(a,t) for a,t in s.obj[b] if a!=m];gaps.append((T_[:,0].min(),T_[:,0].max()))
        gaps.sort();g0,g1=gaps[0][1]-3.2,gaps[1][0]+3.2
        for b in he:
            m=[m for m,_ in s.obj[b] if 'heel' in m and not m.startswith('LTI')][0];K=s.loc(e,b,m);ck=(K.min(0)+K.max(0))/2;ck[2]=K[:,2].min();xk=np.abs(K-ck).max(0);a0,a1=gaps[0][0]+3.2,gaps[1][1]-3.2
            Kh=hullm(K);R=(Kh^half(-300,t0-tb-.8))+((hullm(ck+(K-ck)*[1,1,1-3.4/xk[2]])^poly(box((a0,-300,-300),(a1,500,600))))-poly(box((g0,t0-tb-.8,-300),(g1,500,600))));s.sol[b]=[(m,s.out(e,R-hullm(P)))];s.obj[b]=[(a,t) for a,t in s.obj[b] if a!=m]
    def hipbox(s,q,e):
        """the hip is cut to the part that turns with the leg and stays inside the core sphere"""
        c=s.c;b=[x for x in e['hip'] if any('hip' in n for n,_ in s.obj[x])][0];n=[m for m,_ in s.obj[b] if m.endswith('hip')][0];P=s.loc(e,b,n);iH=np.linalg.inv(s.hipD(e,1,T([0,0,c['pz']])));sp=m3.Manifold.sphere(173.6,96).translate((0,0,s.Z0)).transform(iH[:3])
        zt=c['zH']+9.;H=hullm(P)^poly(box((-300,c['bH']-21,-300),(500,500,zt)));H=s.out(e,H)^sp;lug=s.out(e,poly(box((e['ac']-7.5,-300,c['zH']-11),(e['ac']+7.5,c['bH']+11,500))))
        s.obj[b]=[(m,t) for m,t in s.obj[b] if 'hip' not in m or m.startswith('LTI')];s.sol[b]=[(n,H-lug)];e['hb']=b
        for x in e['hip']:
            if x!=b: s.carve([x],[(np.array([0,0,-1.]),-(zt))])
        if c.get('hiptrim'):           # the thigh keeps inside the core sphere as well
            A=s.hipD(e,1,T([0,0,c['pz']]));z0=np.array([0,0,s.Z0])
            for x in e['hip']:
                for _ in range(12):
                    if x==b or not s.obj[x]: break
                    V=s.verts(x);Q=ap(A,V)-z0;r=np.linalg.norm(Q,axis=1);j=r.argmax()
                    if r[j]<173.6: break
                    n_=Q[j]/r[j];nl=A[:3,:3].T@n_;s.carve([x],[(-nl,-(172.6-n_@(A[:3,3]-z0)))])
    def helmet(s):
        """the nape is a flap hinged at its upper edge: folded up against the back of the head in the core, where the rear feet are"""
        super().helmet();g,p=s.g,s.p;hm=g['helmet'][0];zh=p['zh'];HZ=s.HZ;K=s.c.get('hkey','V2_helmet');P=s.pts0h;Pa=P[P[:,2]<HZ+46];nm=s.sol[hm][0][0] if s.sol.get(hm) else 'V2_helmet A'
        O=shrink(hullm(Pa),Pa,(0,0,600+zh),.2);I=shrink(hullm(Pa),Pa,(0,0,612+zh),3.6);X=58.3;s.carve([hm],box((-X,60,500),(X,140,HZ+.4)));s.obj['Nape']=[];s.body['Nape']=hm
        s.sol['Nape']=[(nm,(O-I)^poly(box((-X+.6,60,563.+zh),(X-.6,140,HZ))))];q=P[(np.abs(P[:,2]-HZ)<9)&(np.abs(P[:,0])<50)];s.ny=(q[:,1].max() if len(q) else 94.)+1.5
    # ---- motion of one leg
    def K(s,e,v):
        """from the standing place of the hinge (v=0) to the folded one (v=1)"""
        c=s.c;H=np.array([e['ac'],c['bH'],0.])@e['M'];Hf=np.array([e['sg']*e['xm'],e['fb']*c['yH'][e['i']],0.])
        if not e['psi']: e['Cz']=None;return T((Hf-H)*v)
        a=np.radians(-e['psi']*e['sg']*e['fb']*-1.)
        R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]);C=np.linalg.solve(np.eye(2)-R,Hf[:2]-R@H[:2]);e['Cz']=np.array([*C,0.]);return rot(e['Cz'],(0,0,1),np.degrees(a)*v)
    def hipD(s,e,f,P):
        c,t=s.c,s.c['t'];u=lambda k:1-pr(*t[k],f);return P@s.K(e,u('yaw'))@s.W(e,rot((0,c['bH'],c['zH']),(1,0,0),(180-c['th'][e['i']])*u('swing')))
    def pelvisD(s,f,u): t=s.c['t'];return T([0,0,s.c['pz']*u('drop')-s.c['dip']*pr(*t['dip'],f)*(1-pr(*t['undip'],f))])
    def legD(s,D,P,k,sg,u,f):
        c=s.c
        for q,e in s.q.items():
            if q[0]!=k: continue
            i=e['i'];X=lambda a,b,z:s.W(e,T([a,b,z]));H=s.hipD(e,f,P);D['Yaw '+q]=P@s.K(e,u('yaw'))
            for b in e['hip']: D[b]=H
            L=H@X(0,0,c['S'][i]*u('shin'));Ca=L@X(0,c['N'][i]*u('calf'),0);co=X(0,0,-c['col']*u('collar'));fl=X(-c['w']*u('flank'),0,0)
            D[e['arm']]=L;D[e['calf']]=Ca;D['Collar '+q]=L@co;D['Calf collar '+q]=Ca@co;D['Flank '+q]=L@fl;D['Calf flank '+q]=Ca@fl
            for b in e['cd']: D[b]=Ca@co if c.get('kneecol') else Ca
            for b in e['dec']: D[b]=L@X(0,-s.depth(b)*u('win'),0)
            Fo=L@X(c.get('da',0.)*u('foot'),c['d'][i]*u('foot'),0)
            for b in e['foot']: D[b]=Fo
            for b in e['toe']: D[b]=Fo@X(0,-c['tb']*u('foot'),0)
    def depth(s,b): V=s.c['V'];return V if not isinstance(V,dict) else next((v for k,v in V.items() if k in s.lab[b]),V.get('',0.))
    def extraD(s,D,f,u):
        g,p,c,t=s.g,s.p,s.c,s.c['t'];h=pr(*t['hatch_o'],f)*(1-pr(*t['hatch_c'],f));og=pr(*t['gate_open'],f)*(1-pr(*t['gate_close'],f));y,z=c['hy'],c['hz']
        for b in g['door']+g['disp']: D[b]=rot((0,y,z),(1,0,0),-c['hang']*h)@D[b]
        for i,k in enumerate('LR'): sg=1-2*i;RB=T([-s.lft(k)*p['dB']*u('wide'),0,D['RailB mid'][2,3]]);D['Fgate '+k]=RB@rot([sg*(p['W']-1.5),-s.gy,0],(0,0,1),sg*118*og)
        D['Nape']=D[g['helmet'][0]]@rot([0,s.__dict__.get('ny',95.),s.HZ+.5 if hasattr(s,'HZ') else 594.],(1,0,0),c.get('nape',165.)*(1-pr(*t['nape'],f)))
        for b in s.obj:
            if 'ear fin' in s.lab.get(b,b): sg=1 if s.bnd([b])[1][0]>50 else -1;D[b]=D[g['helmet'][0]]@T(np.array([-sg*c['fin'][0],0,-c['fin'][1]])*u('fin'))
        for b in s.pmove: D[b]=D[g['pelvis'][0]]
        ap_=1-pr(*s.c['t'].get('apron',(66,78)),f)      # hanging aprons slide up on the pelvis in the core
        for b in g['pelvis']:
            if s.lab[b].startswith(('apron','common CL')): D[b]=D[g['pelvis'][0]]@T([0,0,s.c.get('apron',0.)*ap_])
    # ---- torso
    def pelvisfit(s,V):
        """the pelvis keeps clear of the turning hips and shins"""
        s.pmove=[];pv=[b for b in s.g['pelvis'] if s.sol.get(b)];cut_=m3.Manifold();F=list(range(1,89,6))+[84,88];s.gy=86.5+s.p['dy']
        for f in F:
            D=s.D(f);iP=np.linalg.inv(D[pv[0]])
            for q,e in s.q.items():
                for b in s.lb[q]:
                    Q=ap(iP@D[b],V(b))
                    if len(Q)<8 or Q[:,2].min()>316 or np.abs(Q[:,1]).min()>62 and (Q[:,1].min()>62 or Q[:,1].max()<-62): continue
                    try: h=hullm(Q);cut_=cut_+shrink(h,Q,Q.mean(0),-.7)
                    except Exception: pass
        for b in pv: s.sol[b]=[(n,m-cut_) for n,m in s.sol[b]]
        s.pcut=cut_.volume()
    def extra(s):
        g,p,c=s.g,s.p,s.c;W=p['W'];zt,dy=p['zt'],p['dy'];g['pelvis'].sort(key=lambda b:'plate' in s.lab[b] or 'pelvis' not in s.lab[b])
        for i,k in enumerate('LR'):
            sg=1-2*i;src=s.halfB.get(k,g['railB']);x0=p['dB']+.1 if s.halfB else 0.;s.obj.setdefault('Fgate '+k,[]);s.body['Fgate '+k]=src[0];s.carve(src,sbox(sg,(x0,-130,300),(W,-50,345)),new='Fgate '+k)
        for sg in(1,-1): s.carve([b for b in g['side'] if s.pts0[b][:,0].mean()*sg>0],sbox(sg,(0,-79,544.2+zt),(126,79,590)))
        s.carve(['Fgate L','Fgate R'],box((-W+3,-92,300),(W-3,-40,345)));s.carve(['Gate L','Gate R'],box((-W+3,40,300),(W-3,90+dy,345)))
        s.carve(g['frame'],box((-W,-130,300),(W,-50,346)));s.carve(g['frame'],box((-12,-130,346),(12,-50,547+zt)))
        s.carve(g['disp'],box((-140,-105.5,300),(140,-60,700)));s.carve(g['disp'],box((-36,-114,505+zt),(36,-60,700)))
        for b in g['door']: s.carve([b],[q for x in(1,) for q in box((-36,-100,505+zt),(36,-60,700))])
        for k in 'LR':
            sg=1 if k=='L' else -1;x=p['px'];RT=s.halfT.get(k,g['railT'])
            for y in(-86.,p['py']): s.carve(RT,sbox(sg,(x-20,y-5,530+zt),(x+5.5,y+5,570+zt)))   # slot for the post, under the rail shoe
            s.carve(RT,box((-34,c['my']-3.4,530+zt),(34,c['my']+3.4,570+zt)))
            for y,_ in c['waist']: s.wall[k]=s.wall[k]-poly(sbox(sg,(90,y-5.5,300),(140,y+5.5,415)))
            s.wall[k]=s.wall[k]-poly(sbox(sg,(x-11,60,300),(x+20,120,700)))-poly(sbox(sg,(x-9,-120,300),(x+20,-68,700)))
        if hasattr(s,'src'):
            for b,x in list(s.body.items()):
                if x in('back A','back B'): s.body[b]=s.src
    # ---- joints
    def neckmem(s,nk,nr,hm,rt,my,zt,zh):
        s.obj.pop(nk,None);sl=lambda *x:s.slide.update(frozenset(q) for q in x);nz=s.c['neckz'];g,p=s.g,s.p
        for x in s.c.get('nx',(-27,-13,13,27)): s.mem(hm,'head bar %+d'%x,bx((x-4,my-2.2,516+zt),(x+4,my+2.2,580+zh)),'Rail')
        for x in s.c.get('nsh',(-20,20)): s.mem(rt,'head bar shoe %+d'%x,bx((x-14,my-4.4,543+zt),(x+14,my+4.4,553+zt)),'Shoe')
        s.mem(rt,'head bar lug',bx((-34,-100,543+zt),(34,my-4.5,553+zt)),'Shoe');s.mem(nr,'neck bridge',bx((-33,my-4.2,556+zt),(33,-28,561+zt)),'Rail');sl((hm,rt),(nr,hm),(nr,rt))
        for i,k in enumerate('LR'):         # the upper rail runs on the frame posts through shoes that also slide sideways
            sg=1-2*i;post=[b for b in g['frame'] if sum(s.bnd([b]))[0]*sg>0][0];RT=s.halfT.get(k,g['railT'])[0]
            s.mem(post,'front post '+k,cy((sg*p['px'],-86,466+zt),(sg*p['px'],-86,545+zt),4.5),'Rail')
            for e_,y in(('F',-86.),('R',p['py'])):
                b='Rail shoe %s%s'%(k,e_);s.obj[b]=[];s.bpar[b]='chest';s.bhead[b]=(sg*p['px'],y,547+zt);s.mem(b,'rail shoe %s%s'%(k,e_),cy((sg*p['px'],y,540+zt),(sg*p['px'],y,550+zt),7.),'Shoe');s.mem(b,'rail cross rod %s%s'%(k,e_),cy((sg*(p['px']-4),y,546+zt),(sg*(p['px']-34),y,546+zt),2.4),'Rail')
                sl((b,post),(b,RT),(b,rt));s.rs=getattr(s,'rs',[])+[(b,post)]
    def members(s):
        super().members();D=s.D(1);R=173.7;c0=[0,0,s.Z0];ps=[]
        for k in 'LR':
            for j in('','2'):
                b='Lid '+k+j;X=[(q,np.linalg.inv(D[q])@D[b]) for q in s.g['cap'+k]]
                lo,hi=s.bnd([b])
                for q,M in X: s.carve([q],box(ap(M,np.array([lo]))[0]-.7,ap(M,np.array([hi]))[0]+.7)) if np.allclose(M[:3,:3],np.eye(3),atol=1e-3) else print('lid turned',q)
        for b,l in s.obj.items():                # nothing of the joints stands out of the core sphere
            for i,(n,t) in enumerate(l):
                if s.kind.get((b,n),'=')[0]=='=' or np.linalg.norm(ap(D[b],t.reshape(-1,3))-c0,axis=1).max()<=R+.2: continue
                v,f=unsoup(t);m=mf(trimesh.Trimesh(v,f,process=False))
                if m.volume()<=0: print('open member',n);continue
                k=m^m3.Manifold.sphere(R,128).translate((0,0,s.Z0)).transform(np.linalg.inv(D[b])[:3]);ps.append((n,round(k.volume()/m.volume(),2)))
                if k.volume()>1: v,f=mt(k);l[i]=(n,soup(v,f))
        print('trimmed to the sphere',[q for q in ps if q[1]<.9])
    def extraM(s):
        hm=s.g['helmet'][0];y,z=s.ny,s.HZ+.5
        for x in(-40,40): s.mem(hm,'nape pin %d'%x,cy((x-7,y,z),(x+7,y,z),1.6),'Pin');s.mem('Nape','nape knuckle %d'%x,cy((x-4,y,z),(x+4,y,z),2.8),'Shoe')
        s.slide.add(frozenset((hm,'Nape')))
    def memD(s,D,f):
        super().memD(D,f)
        for b,post in getattr(s,'rs',[]): X=D[post].copy();X[2,3]=D['Rail mid'][2,3];D[b]=X
    def waist(s,pv,rb):
        for i,k in enumerate('LR'):
            sg=1-2*i
            for y,x in s.c['waist']: s.mem(pv,'waist rod %s%d'%(k,y),cy((sg*x,y,314),(sg*x,y,396),3.),'Rail');s.mem(pv,'waist arm %s%d'%(k,y),bx((sg*84,y-4,313),(sg*(x+3),y+4,318)),'Shoe');s.mem(rb,'waist sleeve %s%d'%(k,y),cy((sg*x,y,321),(sg*x,y,332),5.2),'Shoe');s.mem(rb,'waist lug %s%d'%(k,y),bx((sg*(x+3),y-4,323),(sg*(s.p['W']+6),y+4,330)),'Shoe')
            s.mem(pv,'waist riser '+k,bx((sg*82,min(-20,*[y for y,_ in s.c['waist']]),300),(sg*87,max(20,*[y for y,_ in s.c['waist']]),318)),'Shoe')
        s.slide.add(frozenset((pv,rb)));[s.slide.add(frozenset((pv,b))) for b in s.g['railB']]
    def dispmem(s,ds):
        c=s.c;zt=s.p['zt'];g=s.g;sl=lambda *x:s.slide.update(frozenset(q) for q in x)
        for b in g['door']:
            sg=1 if sum(s.bnd([b]))[0]>0 else -1;fr=[q for q in g['frame'] if sum(s.bnd([q]))[0]*sg>0][0]
            for x in(58,84): s.mem(b,'display shoe %d'%(sg*x),bx((sg*(x-26 if 0 else x),-118,361),(sg*(x+6),-90,367)),'Shoe') if 0 else None
            s.mem(fr,'hatch arm %d'%sg,bx((sg*62,c['hy']-3,c['hz']-3.5),(sg*67,-86,c['hz']+3.5)),'Shoe');s.mem(fr,'hatch pin %d'%sg,cy((sg*55,c['hy'],c['hz']),(sg*74,c['hy'],c['hz']),2.4),'Pin')
            for x in(56,70): s.mem(b,'hatch knuckle %d'%(sg*x),cy((sg*(x),c['hy'],c['hz']),(sg*(x+4),c['hy'],c['hz']),4.),'Shoe')
            s.carve([b],sbox(sg,(60.5,-200,c['hz']-6),(68.5,-60,700)));sl((fr,b),(b,ds),(fr,ds))
        for z in(360,525+zt):
            for x in(-60,60): s.mem(ds,'display rod %d %d'%(z,x),cy((x,-112,z),(x,-88,z),2.2),'Rail')
        sl(g['door'])
    def legmem(s,pv,k,sg):
        g,p,c=s.g,s.p,s.c;sl=lambda *x:s.slide.update(frozenset(q) for q in x);RL=s.halfB.get(k,g['railB'])[0];gx,gy=p['W']-1.5,s.gy
        s.mem(RL,'front gate pin '+k,cy((sg*gx,-gy,317),(sg*gx,-gy,331),2.6),'Pin');s.mem('Fgate '+k,'front gate knuckle '+k,cy((sg*gx,-gy,319),(sg*gx,-gy,329),4.2),'Shoe');sl((RL,'Fgate '+k))
        for q,e in s.q.items():
            if q[0]!=k: continue
            i=e['i'];S,N=c['S'][i],c['N'][i];ac,bH,zH,bR=e['ac'],c['bH'],c['zH'],e['bR'];Mi=e['M4'].T;add=lambda b,n,m,kind:s.mem(b,n+' '+q,m.apply_transform(Mi),kind);h=e['hb'];th=[x for x in e['hip'] if x!=h];sh=e['arm'];y='Yaw '+q
            s.obj[y]=[];s.bpar[y]='hips';H=np.array([ac,bH,zH])@e['M'];C=e['Cz'];s.K(e,0.);C=e['Cz'];s.bhead[y]=C+[0,0,zH] if C is not None else H
            add(h,'hip shaft',cy((ac-17,bH,zH),(ac+17,bH,zH),5.),'Rail');add(y,'hip lug',cy((ac-6,bH,zH),(ac+6,bH,zH),8.5),'Shoe');sl((y,h),(y,pv),*[(y,b) for b in s.lb[q]],(h,sh),*[(h,b) for b in e['solb']],*[(x,b) for x in th for b in e['solb']],*[(a,b) for a in e['solb'] for b in e['solb'] if a<b],*[(sh,b) for b in e['dec']+e['foot']+e['toe']],*[(b,b2) for b in e['foot'] for b2 in e['toe']],*[(b,e['calf']) for b in e['cd']+e['dec']])
            if C is not None:
                n=(C-H)[:2];L=np.linalg.norm(n);n=n/L;w_=np.array([-n[1],n[0]])*4.;v=[];A0=H[:2]+n*2;A1=C[:2]
                a_=trimesh.creation.box((L,8,9));X=np.eye(4);X[:2,0]=n;X[:2,1]=w_/4;X[:3,3]=[*(A0+A1)/2,zH-5];a_.apply_transform(X);s.mem(y,'yaw arm '+q,a_,'Shoe');s.mem(y,'yaw hub '+q,cy([*C[:2],zH-10],[*C[:2],zH],7.),'Shoe');s.mem(pv,'yaw pin '+q,cy([*C[:2],zH-17],[*C[:2],zH+3],3.6),'Pin')
            # shank: plate under the thigh, two bars, a bridge in the shin
            zp=np.vstack([s.loc(e,b) for b in th])[:,2].min()+2 if th else 250.;tp=np.vstack([s.loc(e,b) for b in th]);b0=tp[tp[:,2]<zp+8][:,1].mean();zs=zp-S-14
            add(h if not th else th[-1],'shank plate',bx((ac-19,min(b0,bR)-5,zp),(ac+19,max(bR,b0)+5,zp+6)),'Shoe');wi=(e['A'][:,0].max()-c['w']-e['A'][:,0].min())/2-5.
            for d in(-13,13): add(h if not th else th[-1],'shank rod %+d'%d,cy((ac+d,bR,zp+4),(ac+d,bR,zs-8),4.),'Rail');add(sh,'shank sleeve %+d'%d,cy((ac+d,bR,zs-4),(ac+d,bR,zs+8),6.6),'Shoe')
            wl,wh=ac-wi+2,ac+wi-2;zl=c['zl'];bZ=e['seam']+6.5+N+6.;add(sh,'shank spine',bx((ac-19,bR-3,zl-4),(ac+19,bR+3,zs+6)),'Shoe');add(sh,'shin bridge',bx((wl,bZ-3,zl-4),(wh,bZ+3,zl+4)),'Shoe');add(sh,'spine foot',bx((ac-19,min(bR,bZ),zl-4),(ac+19,max(bR,bZ),zl+4)),'Shoe')
            for d in(-28,28): add(e['calf'],'calf rod %+d'%d,cy((ac+d,e['C'][np.abs(e['C'][:,2]-zl)<40][:,1].min()+3,zl),(ac+d,bZ+5,zl),2.6),'Rail');add(sh,'calf sleeve %+d'%d,cy((ac+d,bZ-5,zl),(ac+d,bZ+5,zl),4.6),'Shoe')
