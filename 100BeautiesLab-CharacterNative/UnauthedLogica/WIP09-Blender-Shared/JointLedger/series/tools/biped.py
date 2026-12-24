# two-legged units with their own body width, shin and foot (14, 30, 20, 06, 07); the mechanism is the one of unit 05.
# Lengths in mm; the torso stands at the height of unit 05 (cfg dz).  x: outwards positive for L, y: back positive.
import os,sys,manifold3d as m3;sys.path[:0]=['bl','bl/bi'];from model import *
TM=dict(head=(2,20),railT=(7,21),visor=(6,24),door_open=(8,22),door_out=(8,20),wide=(1,9),swing=(20,52),shin=(26,36),foot=(28,42),dx=(44,54),door_close=(50,62),drop=(46,60),ext=(20,34),ret=(64,76),cap=(36,52),uarm=(36,52),fore_x=(36,52),fore_z=(48,62),hand=(48,70),disp=(54,66),lid=(50,60),cheek=(1,7),cheekc=(19,29),neck=(8,20),railB=(8,20),nest=(56,66),neckup=(34,46),flank=(53,65),fx=(50,62),collar=(48,58))
BASE=dict(hip=(0.,301.),chx=58.,chy=95.,panel=None,wy=0.,shin=60.,pz=9.6,ly=3.,disp=28.,legx=98.,fx=0.,wf=0.,collar=0.,neckz=0.,door_x=17.,hk=[])
def pyz(q,m):
    """infinite prism along x round the (y,z) outline of a point cloud"""
    return [((0.,n[0],n[1]),d) for n,d in prism(q[:,1:],m,0,1)[:-2]]
class Bip(Bi):
    def __init__(s,u,cfg):
        c={**BASE,**cfg};c['t']={**TM,**cfg.get('t',{})};super().__init__(u,c);s.Z0=round(175-s.tz,2);s.regroup();g=s.g;ab=lambda bs:np.abs(np.array(s.bnd(bs))[:,0]).max()
        p=s.p={};L=lambda bs:[b for b in bs if s.bnd([b])[0][0]>-20 and s.bnd([b])[1][0]>50][0];s.latx=getattr(s,'latx',21.8)
        p['xS']=ab(g['side']);p['wS']=p['xS']-152.;p['xF']=ab(g['frame']);p['wF']=p['xF']-113.;p['rF']=abs(s.rel[L(g['frame'])][0]);p['rS']=abs(s.rel[L(g['side'])][0]);p['wall']=101.4+p['rF']
        p['zt']=s.bnd(g['railT'])[0][2]-540.;p['zh']=s.bnd(g['helmet'])[0][2]-562.;p['xH']=s.bnd([g['helmet'][0]])[1][0] if 0 else np.abs(s.pts(g['helmet'][0],'helmet')[:,0]).max()
        p['dy']=s.bnd(g['side'])[1][1]-110.;p['yb']=s.bnd(g['backA'])[0][1]-94.;p['lat']=s.bnd(g['backA'])[1][0]<50;p['xB']=ab(g['backA']+g['backB'])
        def dT():            # upper rail in two halves: how far they must slide together to stay inside the core sphere (radius 174.6)
            o=0.
            for b in g['railT']:
                q=np.vstack([t.reshape(-1,3) for _,t in s.obj[b]]);z=q[:,2]+s.rel[b][2]-s.Z0;ok=174.6**2-z**2-q[:,1]**2;o=max(o,(np.abs(q[:,0])-np.sqrt(np.maximum(ok,0))).max())
            return max(0.,o)
        p['dT']=dT() if len(g['railT'])>1 else 0.;p['dB']=c.get('dB',31.) if len(g['railB'])>1 else 0.
        p['W']=104.+p['wF'];p['hx']=p['xB']-2.5;p['px']=c.get('px',109.+p['wF']);p['yh']=99.+p['yb'];p['py']=86.+p['dy'];s.legdims()
        cr=s.rel[g['capL'][0]];lu=s.bnd([g['uarmL'][0]])[0][0];lf=s.bnd(g['foreL'])[0][0];s.cr=cr;s.ax=np.array([max(cr[0],103.5-lu,88.-lf),cr[1]]);p['capx']=103.-cr[0];p['forx']=102.-s.ax[0]
        lc=min([s.pts(b,'cap')[:,0].min() for b in g['capL'] if s.iscap(b)] or [s.bnd(g['capL'])[0][0]]);p['capin']=99.4-(lc+cr[0]);p['forin']=p['forx']-lf+3.
        s.lft=lambda k:1 if k=='L' else -1
        s.halfT={k:([b for b in g['railT'] if s.bnd([b])[0][0]+s.bnd([b])[1][0]>0]if k=='L' else[b for b in g['railT'] if s.bnd([b])[0][0]+s.bnd([b])[1][0]<0]) for k in 'LR'} if len(g['railT'])>1 else {}
        s.halfB={k:([b for b in g['railB'] if s.bnd([b])[0][0]+s.bnd([b])[1][0]>0]if k=='L' else[b for b in g['railB'] if s.bnd([b])[0][0]+s.bnd([b])[1][0]<0]) for k in 'LR'} if len(g['railB'])>1 else {}
        s.edit()
        if os.environ.get('BIP'): print({k:(round(float(v),1) if not isinstance(v,bool) else v) for k,v in p.items()},'ax',s.ax.round(1),'cr',cr.round(1))
    def regroup(s): pass
    def legdims(s):
        g,p,c=s.g,s.p,s.c;p['dx']=min(s.bnd([b])[0][0] for b in g['shinL'] if 'shin armour' in s.lab[b])-1.
        p['xs']=max(np.abs(s.pts(b,k)[:,0]).max() for b in g['shinL'] for k in ('shin armour','calf') if k in s.lab[b]);p['w']=p['xs']-p['dx']-c['legx']
        s.hs=[b for k in 'LR' for b in g['shin'+k] if 'heat sink' in s.lab[b]]
    # ---- small helpers
    def iscap(s,b): return any('cap' in n and not n.startswith('LTI') for n,_ in s.obj[b]) or 'cap' in s.lab[b]
    def verts(s,b): return np.vstack([t.reshape(-1,3) for _,t in s.obj.get(b,[])]+[mt(m)[0] for _,m in s.sol.get(b,[]) if m.volume()>1]+[np.zeros((0,3))])
    def legb(s,k): return s.g['hip'+k]+s.g['shin'+k]+s.g['foot'+k]+[b for b in ('Flank '+k,'Collar '+k,'Collar side '+k,'Foot side '+k) if b in s.sol]
    def legsil(s,to,frames=(1,)):
        out=[]
        for f in frames:
            D=s.D(f);iH=np.linalg.inv(D[to]);out+=[ap(iH@D[b],s.verts(b)) for k in 'LR' for b in s.legb(k)]
        return np.vstack(out)
    def legsil3(s,to,z):
        D=s.D(1);iH=np.linalg.inv(D[to]);out=[]
        for k in 'LR':
            for b in s.legb(k):
                q=ap(iH@D[b],s.verts(b));q=q[q[:,2]>z]
                if len(q)>8 and np.ptp(q[:,2])>2 and np.linalg.svd(q-q.mean(0),compute_uv=False)[-1]>1: out.append(q)
        return out
    def only(s,b,name): return np.vstack([t.reshape(-1,3) for n,t in s.obj[b] if n.endswith(name) and not n.startswith('LTI')])
    # ---- legs: the shin is a sleeve over the hip; its outer side is a drawer (Flank), its upper edge a collar where needed
    def legs(s):
        g,p,c=s.g,s.p,s.c;hy,hz=c['hip'];w=p['w'];xc=p['xs']-w-1.;s.ring=set();s.armb={};s.Pc={}
        for i,k in enumerate('LR'):
            sg=1-2*i;s.Pc[k]=s.pts([x for x in g['shin'+k] if 'calf' in s.lab[x]][0],'calf');fl='Flank '+k;s.sol[fl]=[];s.obj[fl]=[];s.body[fl]=g['shin'+k][0]
            for b in g['shin'+k]:
                for key,o in (('shin armour',[(0,0,14),(0,14,0)]),('calf',[(0,0,14),(0,-14,0)])):
                    if key not in s.lab[b]: continue
                    if c.get('step'): s.stepshin(b,k,sg,key,o,xc);continue
                    P=s.pts(b,key);c0=(P.min(0)+P.max(0))/2;c0[1]=P[:,1].max() if o[1][1]>0 else P[:,1].min();nm=[n for n,_ in s.obj[b] if key in n][0];s.shell(b,key,c0,3.5,open_=o,P=P);e=np.abs(P-c0).max(0);Q=c0+(P-c0)*[1,1-4.2/e[1],1-4.2/e[2]]
                    F=hollow(hullm(Q),Q,c0,3.,o)
                    if key=='shin armour':
                        Pc=s.Pc[k];cc=(Pc.min(0)+Pc.max(0))/2;cc[1]=Pc[:,1].min();ec=np.abs(Pc-cc).max(0);Qc=cc+(Pc-cc)*[1,1-4.2/ec[1],1-4.2/ec[2]];s.sol[b][-1]=(s.sol[b][-1][0],s.sol[b][-1][1]+s.endplate(P,Pc,-3.4));F=F+s.endplate(Q,Qc,-3.)
                    if w>.5: s.sol[fl].append((nm,F^poly(sbox(sg,(xc-9,-300,-200),(400,300,500)))));s.sol[b]=[(n,m-poly(sbox(sg,(xc,-300,-200),(400,300,500)))) for n,m in s.sol[b]]
                    slot=box((-190,-10,hz-c['shin']-12),(190,10,290));s.carve([b],slot);s.carve([fl],slot)
                    if c['collar']:
                        top=P[:,2].max()-c['collar']-4;s.body['Collar '+k]=b;s.obj.setdefault('Collar '+k,[])
                        cut_=box((-300,-300,top),(300,300,400));Qc=c0+(P-c0)*(1-8.6/e);C_=hollow(hullm(Qc),Qc,c0,3.,o[1:] if key=='calf' else o)
                        s.sol.setdefault('Collar '+k,[]).append((nm,(C_^poly(box((-300,-300,top-8),(300,300,400))))-poly(slot)));s.carve([b,fl],cut_)
            if c.get('step'):
                yf=min(mt(m)[0][:,1].min() for _,m in s.sol['Collar '+k])
                for b in [b for b in g['shin'+k] if 'window' in s.lab[b]]: s.carve([b],box((-300,yf-.4,c['step']-c['collar']-1),(300,300,400)))
            for b in [b for b in g['foot'+k] if 'output ring' in s.lab[b]]: s.ring.add(b);w>.5 and s.carve([b],sbox(sg,(xc,-300,-200),(400,300,500)),new=fl)
            if w<=.5: del s.sol[fl],s.obj[fl]
            if c['wf']:
                b2='Foot side '+k;s.sol[b2]=[];s.obj[b2]=[];s.body[b2]=g['foot'+k][0];xo=np.abs(np.array(s.bnd(g['foot'+k]))[:,0]).max();xf=xo-c['wf']-1.
                for b in g['foot'+k]:
                    for n in [n for n,_ in s.obj[b]]:
                        P=s.only(b,n)
                        if np.abs(P[:,0]).max()<xf: continue
                        c0=(P.min(0)+P.max(0))/2;e=np.abs(P-c0).max(0);tt=min(2.6,e[2]*.45);Q=c0+(P-c0)*[1,1-(tt+.6)/e[1],1-(tt+.6)/e[2]];H=hollow(hullm(P),P,c0,tt,None);out=poly(sbox(sg,(xf,-300,-200),(400,300,500)))
                        s.sol.setdefault(b,[]).append((n,H-out));s.sol[b2].append((n,hollow(hullm(Q),Q,c0,tt,None)^poly(sbox(sg,(xf-9,-300,-200),(400,300,500)))));s.obj[b]=[(q,t) for q,t in s.obj[b] if q!=n]
            if s.c['wy']:
                wh=[b for b in g['foot'+k] if 'wheel' in s.lab[b]];lo,hi=s.bnd(wh);he=[b for b in g['foot'+k] if 'heel' in s.lab[b] and b not in wh]
                arm=[b for b in wh if 'arm' in s.lab[b]];wy=c['wy'];f_=c['fx']
                for w_ in wh:       # room for the arm and the wheel behind the ankle; the arm carries the rear skin it passes through
                    lo,hi=s.bnd([w_]) if w_ not in arm else s.armb.setdefault(w_,s.bnd([w_]))
                    lo,hi=lo-1,hi+1;y0=lo[1]-wy-.5
                    for b in he+[b for b in g['foot'+k] if ('sole' in s.lab[b] or 'ring' in s.lab[b])]+[b for b in g['shin'+k] if 'armour' in s.lab[b] or 'calf' in s.lab[b]]+[x for x in s.obj if x in('Foot side '+k,'Flank '+k)]:
                        inshin=b in s.ring or b in g['shin'+k] or b.startswith('Flank');zl=-60 if b in g['shin'+k] or b.startswith('Flank') else lo[2]
                        bb=box((lo[0],y0,zl),(hi[0],300,hi[2]));R=np.vstack([cut(t,bb)[1].reshape(-1,3) for _,t in s.obj[b]]+[mt(m^poly(bb))[0] for _,m in s.sol.get(b,[])]+[np.zeros((0,3))])
                        if len(R) and arm: s.carve([b],box((lo[0],R[:,1].max()-7,zl),(hi[0],300,hi[2])),new=arm[0])
                        s.carve([b],box((lo[0]-(f_ if inshin and sg>0 else 0),y0,zl),(hi[0]+(f_ if inshin and sg<0 else 0),300,hi[2])))
        for b in s.hs:             # cooling fins: the part outside the shin is kept, each fin slides in through its own slit of the drawer
            sg=np.sign(s.bnd([b])[0][0]);k='L' if sg>0 else 'R';sh=[x for x in g['shin'+k] if 'shin armour' in s.lab[x]][0];Pa=np.vstack([mt(m)[0] for x in [sh]+[y for y in g['shin'+k] if 'calf' in s.lab[y]]+['Flank '+k] for _,m in s.sol.get(x,[])])
            from scipy.spatial import ConvexHull
            c0=(Pa.min(0)+Pa.max(0))/2;Pi=c0+(Pa-c0)*(1-9./np.abs(Pa-c0).max(0));eq=ConvexHull(Pi).equations;eq=eq[np.unique(eq[:,:3].round(1),axis=0,return_index=True)[1]];s.carve([b],[(e[:3],-e[3]) for e in eq])
            eo=np.unique(ConvexHull(Pa).equations.round(3),axis=0);Z=np.vstack([t for _,t in s.obj[b]])
            eo=eo[eo[:,0]*sg>.15];eo=eo[np.unique(eo[:,:3].round(1),axis=0,return_index=True)[1]];ce=Z.mean(1);d_=np.concatenate([(q@eo[:,:3].T+eo[:,3]).max(1) for q in np.array_split(ce,40)])
            Z=Z[np.abs(d_+2.5)<4.5];iv=sorted((a,b_) for a,b_ in zip(Z[:,:,2].min(1),Z[:,:,2].max(1)));cl=[list(iv[0])]
            for a,b_ in iv[1:]:
                if a>cl[-1][1]+.6: cl.append([a,b_])
                else: cl[-1][1]=max(cl[-1][1],b_)
            for a,b_ in cl:
                q=Z[(Z[:,:,2].min(1)>=a-.01)&(Z[:,:,2].max(1)<=b_+.01)].reshape(-1,3);s.carve(['Flank '+k],box((-400,q[:,1].min()-.8,a-.5),(400,q[:,1].max()+.8,b_+.5)))
    def endplate(s,P,Pc,off,t=2.6):
        """rim that closes the armour at the seam where the calf is narrower; the hole is the inner outline of the calf"""
        ys=P[:,1].max();q=mt(hullm(Pc)^poly(box((-400,-400,-400),(400,Pc[:,1].min()+1.5,500))))[0];return (hullm(P)^poly(box((-400,ys-t,-400),(400,ys,500))))-poly(prismy(q,off,-400,400))
    def stepshin(s,b,k,sg,key,o,xc):
        """shin with a step: the wider upper part is a sleeve of its own that slides down over the lower part"""
        c,p=s.c,s.p;zs=c['step'];w=p['w'];hz=c['hip'][1];t=np.vstack([t for n,t in s.obj[b] if key in n and not n.startswith('LTI')]);P=t.reshape(-1,3);nm=[n for n,_ in s.obj[b] if key in n][0];tl=P[:,2].max()-c['collar']-3
        q=section(t,zs-2);Pl=np.vstack([P[P[:,2]<zs-15],q,(q-[*q.mean(0)[:2],0])*[.93,.93,0]+[*q.mean(0)[:2],tl]]);q2=section(t,zs+1.5);Pu=np.vstack([P[P[:,2]>zs+1.5],q2*[1,1,0]+[0,0,zs]]);C,Cs,fl='Collar '+k,'Collar side '+k,'Flank '+k
        far=lambda x:poly(sbox(sg,(x,-300,-200),(400,300,500)));slot=lambda z:poly(box((-190,-10,z),(190,10,400)));hole=poly(prism(q[:,:2],.9,-300,zs+8))
        for P_,main,side,sl_ in ((Pl,b,fl,slot(hz-c['shin']-12)),(Pu,C,Cs,slot(hz-c['shin']+c['collar']-12))):
            c0=(P_.min(0)+P_.max(0))/2;c0[1]=P_[:,1].max() if o[1][1]>0 else P_[:,1].min();e=np.abs(P_-c0).max(0);t_=0 if P_ is Pl else 1.1;H=hollow(hullm(P_),P_,c0,3.5-t_,o)-sl_
            Q=c0+(P_-c0)*[1,1-4.2/e[1],1-4.2/e[2]];F=hollow(hullm(Q),Q,c0,3.-t_*.8,o)-sl_
            if P_ is Pu: H=H-hole;F=F-hole-hole.translate((sg*w,0,0))
            for x in(main,side): s.obj.setdefault(x,[]);s.sol.setdefault(x,[]);s.body.setdefault(x,b)
            s.sol[main].append((nm,H-far(xc) if w>.5 else H))
            if w>.5: s.sol[side].append((nm,F^far(xc-9)))
        s.obj[b]=[(n,x) for n,x in s.obj[b] if not(key in n and not n.startswith('LTI'))]
    def edit(s):
        g,p=s.g,s.p;hy,hz=s.c['hip'];W=p['W'];hm=g['helmet'][0];zh,zt,dy=p['zh'],p['zt'],p['dy'];s.legs();s.pts0={}
        V=s.verts
        # what the folded legs need, seen from above, in the frame of the helmet and of the upper rail
        rt=g['railT']
        L=np.vstack([s.legsil(b,s.c.get('silF',(1,21,22,23,24,25,26))) for b in rt]);s.holeT=L[L[:,2]>536+zt][:,:2]
        # side: inner wall, armour, slots of the vents
        s.wall={}
        for b in g['side']:
            sg=np.sign(s.bnd([b])[0][0]);P=s.pts(b,'side shell');cs=(sg*(np.abs(P[:,0]).min()-11),2,439+zt/2);s.pts0[b]=P
            s.wall['L' if sg>0 else 'R']=shrink(hullm(P),P,cs,4.5)^poly(sbox(sg,(p['wall'],-84-dy,340),(p['wall']+2,88+dy,560+zt)));s.shell(b,'side shell',cs,4.)
            for v in g['vent']:
                if s.bnd([v])[0][0]*sg<0: continue
                Z=np.vstack([x for _,x in s.obj[v]]);zs=Z.mean(1)[:,2];cl=[]
                for z in np.sort(np.unique(zs)):
                    if not cl or z-cl[-1][-1]>4: cl.append([z])
                    else: cl[-1].append(z)
                for c_ in cl: q=Z[(zs>=c_[0]-.1)&(zs<=c_[-1]+.1)].reshape(-1,3);lo,hi=q.min(0),q.max(0);s.carve([b],sbox(sg,(100,lo[1],lo[2]),(190,hi[1],hi[2])))
        # arms
        for i,k in enumerate('LR'):
            sg=1-2*i
            for b in g['cap'+k]:
                for n in [n for n,_ in s.obj[b] if 'cap' in n and not n.startswith('LTI')]:
                    P=s.only(b,n);lo,hi=np.abs(P[:,0]).min(),np.abs(P[:,0]).max();c0=(sg*(lo-10),0,(P[:,2].min()+P[:,2].max())/2);H=hullm(P);H=shrink(H,P,c0,.2) if any(q.startswith('LTI') for q,_ in s.obj[b]) else H
                    s.sol.setdefault(b,[]).append((n,hollow(H,P,c0,3.5,(0,0,-14))));s.obj[b]=[(q,t) for q,t in s.obj[b] if q!=n];zb_=P[:,2].min();e=np.abs(P-c0).max(0);v_=mt(H)[0];Q=np.column_stack([v_[:,0],v_[:,1]*(1-4.3/e[1]),zb_+(v_[:,2]-zb_)*(1-4.3/(2*e[2]))])
                    s.sol.setdefault('Cap in '+k,[]).append((n,s.sleeve(Q,sg*p['capin'],c0,(0,0,-14))^poly(sbox(sg,(0,-300,0),(p['capx'],300,900)))));s.obj.setdefault('Cap in '+k,[]);s.body['Cap in '+k]=b
            P=s.pts(g['fore'+k][0],'forearm');s.shell(g['fore'+k][0],'forearm',((P[:,0].min()+P[:,0].max())/2,-16,(P[:,2].min()+P[:,2].max())/2),3.5,open_=(0,0,14))
        # back
        lat=p['lat'];PA,PB=[s.pts(g['back'+ab][0],'back shell') for ab in 'AB'];nA=[n for n,_ in s.obj[g['backA'][0]] if 'back shell' in n][0]
        if lat:
            P=np.vstack([PA,PB]);P=np.vstack([P,P*[-1,1,1]]);c0=np.array((0,P[:,1].min()-10,(P[:,2].min()+P[:,2].max())/2));H=hollow(hullm(P),P,c0,4.);e=np.abs(P-c0).max(0);Q=c0+(P-c0)*[1-5/e[0],1-4.6/e[1],1-4.6/e[2]];Hb=hollow(hullm(Q),Q,c0,3.);p['xm']=26.
            for i,k in enumerate('LR'):
                sg=1-2*i
                for b,m in (('Door A '+k,H^poly(sbox(sg,(26.,-300,0),(300,300,900)))),('Door B '+k,Hb^poly(sbox(sg,(.15,-300,0),(33.,300,900))))): s.sol[b]=[(nA,m)];s.obj[b]=[];s.body[b]=g['back'+('A' if sg<0 else 'B')][0]
        else:
            for ab in 'AB': P=s.pts(g['back'+ab][0],'back shell');s.shell(g['back'+ab][0],'back shell',(0,P[:,1].min()-10,(P[:,2].min()+P[:,2].max())/2),4.)
            for i,k in enumerate('LR'):
                for ab in 'AB': s.carve(g['back'+ab][:1],[((1 if i else -1,0,0),0.)],new='Door %s %s'%(ab,k))
        for b in [b for b in g['pelvis'] if 'pelvis' in s.lab[b]]: s.shell(b,'pelvis plate' if 'plate' in s.lab[b] else 'pelvis',(0,0,340),0 if 'plate' in s.lab[b] else 6.)
        s.helmet()
        # upper rail: hole with a rim; two halves meet on a sliding middle piece
        pT=prism(s.holeT,1.,500.,620.);rim=poly(prism(s.holeT,4.,541.+zt,553.8+zt))-poly(pT)-poly(box((-103-p['dT'],-72,500),(103+p['dT'],76,620)));yF=p['wall']-125.4
        for b in rt:
            s.carve([b],pT);s.carve([b],box((-103-p['dT'],-72,500),(103+p['dT'],76,620)));sb=1 if sum(s.bnd([b]))[0]>0 else -1;s.sol[b]=[([n for n,_ in s.obj[b] if 'rail top' in n][0],rim^poly(sbox(sb,(p['dT']+.1,-300,400),(300,300,700))) if s.halfT else rim)]
            if s.halfT: s.carve([b],sbox(sb,(-300,-300,400),(p['dT']+.1,300,700)))
            for sg in(1,-1):
                s.carve([b],sbox(sg,(p['wall']-.8,-85-dy,500),(p['wall']+2.8,89+dy,620)));s.carve([b],sbox(sg,(103,80,500),(115+p['wF'],92+dy,620)))
                q=np.array([(122+p['wS'],p['py']),(134+p['wS'],52)],float);d=(q[1]-q[0])/np.linalg.norm(q[1]-q[0]);n=np.array([-d[1],d[0]]);C_=[q[0]-d*6+n*7.5,q[0]-d*6-n*7.5,q[1]+d*6+n*7.5,q[1]+d*6-n*7.5];s.carve([b],prism(np.array(C_)*[sg,1],0.,500.,620.))
        for ab in 'AB':
            for b in g['back'+ab]: del s.obj[b];s.sol.pop(b,None)
        # lower rail: the rear is a gate that opens with the back doors
        for i,k in enumerate('LR'):
            sg=1-2*i;src=s.halfB.get(k,g['railB']);x0=p['dB']+.1 if s.halfB else 0.
            s.carve(src,sbox(sg,(x0,56,300),(W,120+dy,345)),new='Gate '+k)
            if s.halfB: s.carve(src,sbox(sg,(-300,-300,300),(x0,300,345)))
        s.carve(g['railB'],box((-W,-84,300),(W,56.01,345)));s.carve(['Gate L','Gate R'],box((-W+3,50,300),(W-3,70+dy,345)))
        # frame: rear foot beam removed, rear posts moved outwards (the legs pass between them)
        s.carve(g['frame'],box((-W,50,300),(W,120,346)));s.carve(g['frame'],box((-26-W,20,300),(26+W,72,346)));s.carve(g['frame'],box((-21-W,60,346),(21+W,125,538+zt)))
        for b in g['side']:
            P=s.pts0[b];sg=np.sign(P[:,0].mean());fb=[q for q in g['frame'] if sum(s.bnd([q]))[0]*sg>0][0];cs=(sg*(np.abs(P[:,0]).min()-11),2,439+zt/2)
            s.sol[fb]=s.sol.get(fb,[])+[('V2_core frame '+('B' if sg>0 else 'A'),shrink(hullm(P),P,cs,5.)^poly(sbox(sg,(112+p['wS'],82+dy,338),(127+p['wS'],100+dy,546+zt))))]
            q=np.vstack([V(x) for x in g['disp']])+[sg*p['rS'],s.c['disp'],s.rel[g['disp'][0]][2]-s.rel[b][2]];s.carve([b],prism(q[:,:2],.8,q[:,2].min()-1,q[:,2].max()+1))
            s.carve([b],sbox(sg,(0,-82-dy,300),(101.8+p['rS'],86+dy,590)));s.carve([b],sbox(sg,(0,80+dy,300),(95.8+p['rS'],140,590)))
        for b in g['door']: s.carve([b],box((-11-W,-98,450),(11+W,-60,590)))
        # pelvis: open at the top and behind, round the hip axis
        s.pelvisfit(V)
        # bays for the shoulder armour and the forearm
        q=np.sqrt(.5);ch=lambda y0,y1,z0,z1,c_:[e for e in box((0,y0,z0),(0,y1,z1)) if not e[0][0]]+[((0,-q,-q),q*(-y0-z0)-q*c_),((0,q,-q),q*(y1-z0)-q*c_)]
        nw=lambda b:[(n,x) for n,x in s.obj[b] if 'wing' not in n];cp=np.vstack([np.vstack([x.reshape(-1,3) for _,x in nw(b)]) if len(nw(b))<len(s.obj[b]) else V(b) for b in g['capL'] if 'axle' not in s.lab[b]]);fo=V(g['foreL'][0]);rz=s.rel[g['foreL'][0]][2];zc=cp[:,2].min()+s.cr[2]-2
        s.carve(g['side'],ch(cp[:,1].min()-1,cp[:,1].max()+5,zc,590,16));s.carve(g['side'],ch(fo[:,1].min()+s.ax[1]-1,fo[:,1].max()+s.ax[1]+3,fo[:,2].min()+rz-2,zc+.01,12))
        for i,k in enumerate('LR'):           # a wing on the shoulder: its own slot, open to the outside
            for b in g['cap'+k]:
                for n,x in s.obj[b]:
                    if 'wing' in n and not n.startswith('LTI'): sg=1-2*i;q=x.reshape(-1,3)+s.cr*[sg,1,1]-[-sg*p['rS'],0,0];q=q[q[:,0]*sg>96];s.carve([z for z in g['side'] if s.pts0[z][:,0].mean()*sg>0],pyz(q,1.2))
        for i,k in enumerate('LR'):
            sg=1-2*i
            for b in g['cap'+k]:
                keep=[(n,t) for n,t in s.obj[b] if n.startswith('LTI') or 'fin' in n];s.obj[b]=[(n,t) for n,t in s.obj[b] if not(n.startswith('LTI') or 'fin' in n)]
                if s.iscap(b): s.carve([b],sbox(sg,(0,-300,0),(p['capx']-4,300,900)))
                s.obj[b]+=keep
            s.carve(g['fore'+k],[((sg,0,0),p['forx'])],new='Fore in '+k)
        s.extra();s.bake();s.obj={b:[(n,t) for n,t in l if len(t)] for b,l in s.obj.items()};s.obj={b:l for b,l in s.obj.items() if l}
    def pelvisfit(s,V):
        g,p=s.g,s.p;hy,hz=s.c['hip'];W=p['W']
        th=np.radians(np.arange(-90,91,15));c=np.array([0,hy,hz]);q=np.vstack([V(b) for k in 'LR' for b in g['shin'+k]+['Flank '+k,'Collar '+k,'Collar side '+k] if b in s.obj])[:,1:]+[0,s.c['shin']];q=q[(q[:,0]>hy-5)&(q[:,1]<hz+75)]
        q=q[(np.abs(q[:,1]-hz)<60)&(q[:,1]>hz-5)];ro=p['ro']=max(46.,min(58.,np.linalg.norm(q-[hy,hz],axis=1).max()+1.5+max(0,-s.c['ly']) if len(q) else 46.))
        for b in g['pelvis']:
            s.carve([b],[((-1,0,0),W),((1,0,0),W),((0,0,-1),-(hz-17)),((0,-1,0),30.)])
            for a0,a1 in zip(th[:-1],th[1:]):
                am=(a0+a1)/2;d=np.array([0,np.cos(am),np.sin(am)]);l=np.array([0,-np.sin(a0),np.cos(a0)]);r=np.array([0,np.sin(a1),-np.cos(a1)]);s.carve([b],[(-d,-(ro+d@c)),(-l,-l@c),(-r,-r@c),((-1,0,0),W),((1,0,0),W)])
    def sleeve(s,Q,dx,c0,open_):
        H=hullm(Q);H=H^H.translate((-dx,0,0));v=mt(H)[0];return hollow(H,v,np.array([c0[0],(v[:,1].min()+v[:,1].max())/2,(v[:,2].min()+v[:,2].max())/2]),3.,open_)
    def extra(s): pass
    def lips(s): pass
    def extraD(s,D,f,u): pass
    def extraM(s): pass
    def helmet(s):
        """lower edge of the helmet: open where the folded feet are, closed by a flap on each side when standing"""
        g,p=s.g,s.p;hm=g['helmet'][0];zh=p['zh'];xH=p['xH'];K=s.c.get('hkey','V2_helmet');P=s.pts0h=s.pts(hm,K);nm=[n for n,_ in s.obj[hm] if K in n and not n.startswith('LTI')][0]
        Pl=P[P[:,2]<606+zh];H=hullm(Pl);H=shrink(H,Pl,(0,0,600+zh),2.2)^poly(box((-200,-200,562+zh),(200,200,600+zh)));I=shrink(hullm(Pl),Pl,(0,0,612+zh),5.5);s.sol[hm]=[(nm,H-(I^poly(box((-200,-200,566+zh),(200,200,700+zh)))))]
        Lh=s.legsil3(hm,550+zh);HZ=s.HZ=s.c.get('HZ',593.5)+zh;Pa=P[P[:,2]<HZ+46];foot=[q[q[:,2]>555+zh][:,:2] for q in Lh];foot=[q for q in foot if len(q)>3 and np.linalg.svd(q-q.mean(0),compute_uv=False)[-1]>1]
        if s.c['panel']:            # the whole side of the helmet (ear included) is a door hinged at its top edge; in the core it stands open by a few degrees over the folded foot
            y0,y1,dzt,_=s.c['panel'];zt=562+zh+dzt;s.fz=zt+.5;s.fx=np.abs(P[(np.abs(P[:,2]-zt)<8)&(np.abs(P[:,1])<40)][:,0]).max()-8.
            for i,k in enumerate('LR'):
                sg=1-2*i;b='Cheek '+k;s.carve(g['helmet'],sbox(sg,(s.c['chx'],y0,500),(300,y1,zt)),new=b);[s.carve(g['helmet'][:1],sbox(sg,(s.c['chin'][0],-200,500),(300,y0,zh+s.c['chin'][1])),new=b) for _ in (1,) if s.c.get('chin')];s.obj.setdefault(b,[]);s.body[b]=hm
                for q in [q for q in s.legsil3(b,540+zh) if q[:,0].mean()*sg>0]: h=hullm(q);s.sol[b]=[(n,x-shrink(h,q,q.mean(0),-.6)) for n,x in s.sol.get(b,[])]
        else:
            O=shrink(hullm(Pa),Pa,(0,0,600+zh),-.7);Oi=shrink(hullm(Pa),Pa,(0,0,612+zh),3.4);legs=[hullm(q) for q in Lh];O2=shrink(hullm(Pa),Pa,(0,0,600+zh),1.);s.fz=HZ+.5;s.fx=xH-5.5
            for i,k in enumerate('LR'):
                sg=1-2*i;b='Cheek '+k;s.obj[b]=[];s.body[b]=hm;fl=m3.Manifold()
                for q in foot: fl=fl+((O-Oi)^poly(prism(q,.3,570.5+zh,HZ))^poly(sbox(sg,(s.c['chx'],-s.c['chy'],560+zh),(140,95,HZ))))
                for q in legs: fl=fl-(shrink(q,mt(q)[0],mt(q)[0].mean(0),-.5)^O2)
                s.sol[b]=[(nm,fl)]
        s.lips()
        for q in foot: s.carve([hm],prism(q,.8,500.,HZ+.4))
        s.carve([hm],box((-58,60,500),(58,130,573.5+zh)))
        for q in Lh:                    # above the flaps: the opening follows the outline of each part of the feet
            z=HZ+.4;top=q[:,2].max()+1.4 if s.c.get('topcut',1) else z
            while z<top:
                c_=q[q[:,2]>z-3][:,:2];z1=min(z+9,top)
                if len(c_)<4 or np.linalg.svd(c_-c_.mean(0),compute_uv=False)[-1]<1: break
                s.carve([hm],prism(c_,1.4,z-.01,z1));z=z1
        s.vy=-88.
        if g['visor']:
            for i,k in enumerate('LR'): s.carve([hm],sbox(1-2*i,(s.c.get('vx',66.)-3.2,-125,550+zh),(s.c.get('vx',66.)+3.2,-70,618+zh)))
    # ---- motion
    def D(s,f):
        c,t,g,p=s.c,s.c['t'],s.g,s.p;u=lambda k:1-pr(*t[k],f);hy,hz=c['hip'];D={};rel=lambda b,U=1.0:T(np.asarray(U)*s.rel[b]);wd=u('wide')
        for b in g['neck']: D[b]=T([0,0,c['neckz']*u('neckup')])
        for b in g['frame']+g['door']+g['side']: D[b]=rel(b,wd)
        for b in g['disp']: D[b]=T([0,c['disp']*u('disp'),s.rel[b][2]*u('disp')])
        for b in g['vent']: x=np.abs(np.array([q[0] for q in s.bnd([b])])).min();D[b]=T([np.sign(s.bnd([b])[0][0])*((p['wall']-2.4-x)*u('cap')-p['rF']*wd),0,0])
        zb=s.rel[g['railB'][0]][2]*u('railB');zT=s.rel[g['railT'][0]][2]*u('railT');D['Rail mid']=T([0,0,zT]);D['RailB mid']=T([0,0,zb])
        for b in g['railT']: D[b]=T([-np.sign(sum(s.bnd([b]))[0])*p['dT']*wd if s.halfT else 0,0,zT])
        RB={}
        for k in 'LR':
            RB[k]=T([-s.lft(k)*p['dB']*wd,0,zb])
            for b in s.halfB.get(k,g['railB']): D[b]=RB[k]
        H=rel(g['helmet'][0],u('head'))
        for b in g['helmet']: D[b]=H
        for b in g['visor']: e=(s.rel[b]-s.rel[g['helmet'][0]])[1:];v=s.arc(e,s.c.get('visor_r',62.),1-u('visor'));D[b]=H@T([0,*v])
        P=s.pelvisD(f,u)
        for b in g['pelvis']: D[b]=P
        rA,rB=s.rel[g['backA'][0]],s.rel[g['backB'][0]];yo=(s.c.get('door_y',0) or max(rA[1],rB[1])+.5)*u('door_out');op=s.op=pr(*t['door_open'],f)*(1-pr(*t['door_close'],f));og=pr(*t.get('gate_open',t['door_open']),f)*(1-pr(*t.get('gate_close',t['door_close']),f));s.yo=yo
        for i,k in enumerate('LR'):
            sg=1-2*i
            if p['lat']: za=zz=rA[2]*u('door_out');xa=-sg*s.latx*wd;A0=T([0,0,za]);B0=T([sg*s.latx*u('nest'),0,zz])
            else: za,zz=rA[2]*u('nest'),rB[2]*u('nest');xa=0.;A0=T([0,0,za]);B0=T([0,-5.*u('nest'),zz])
            ox=xa+sg*c['door_x']*ss(op*1.4);M=T([ox,yo+14*op,0])@rot([sg*p['hx'],p['yh'],0],(0,0,1),-sg*112*op);D['Door hinge '+k]=T([ox,yo+14*op,za]);D['Door A '+k]=M@A0;D['Door B '+k]=M@B0
            D['Gate '+k]=RB[k]@rot([sg*(p['W']-1.5),76.5+dy_(p),0],(0,0,1),-sg*118*og)
            s.legD(D,P,k,sg,u,f)
            cr=s.cr*[sg,1,1];wx=np.array([-sg*p['rF'],0,0]);CP=T((cr-wx)*u('cap')+wx*wd);ax=np.array([sg*s.ax[0],s.ax[1],0.]);AX=lambda z:T(((ax-wx)*u('cap')+wx*wd)+[0,0,z])
            for b in g['cap'+k]: D[b]=CP
            for b in g['uarm'+k]: D[b]=AX(cr[2]*u('cap'))
            D['Cheek '+k]=H@rot([sg*s.__dict__.get('fx',99.),0,s.__dict__.get('fz',594.)],(0,1,0),-sg*((c['panel'][3] if c['panel'] else 0.)+(c.get('flap',26. if c['panel'] else 20.)-(c['panel'][3] if c['panel'] else 0.))*pr(*t['cheek'],f))*(1-pr(*t['cheekc'],f)));D['Cap in '+k]=CP@T([sg*p['capin']*u('cap'),0,0])
            for b in g['elb'+k]: D[b]=T([*((s.rel[b]-wx)[:2]*u('cap')+wx[:2]*wd),s.rel[b][2]*u('fore_z')])
            fz=s.rel[g['fore'+k][0]][2];FA=AX(fz*u('fore_z'));fr=np.array([ax[0],ax[1],fz]);D['Fore in '+k]=FA@T([sg*p['forin']*u('cap'),0,0])
            for b in g['fore'+k]: D[b]=FA
            for b in g['hand'+k]:
                d=s.rel[b]-fr;v=s.arc2(d[:2]*[sg,1],86.,1-u('hand'))*[sg,1];s.ha=getattr(s,'ha',{});s.ha[k]=s.hc[2]-s.hc[1];s.ext=c.get('ext',50.)*pr(*t['ext'],f)*(1-pr(*t['ret'],f));a_=s.hc[2];v=v+s.ext*np.array([np.cos(a_)*sg,np.sin(a_)]);D[b]=FA@T([*v,d[2]*u('hand')])
        s.extraD(D,f,u)
        if s.kind: s.memD(D,f)
        s.linkD(D)
        for b in s.obj:
            if b not in D: D[b]=np.eye(4);s.miss=getattr(s,'miss',set())|{b}
        return D
    def pelvisD(s,f,u): return T([0,0,s.c['pz']*u('drop')])
    def legD(s,D,P,k,sg,u,f):
        c,g,p=s.c,s.g,s.p;hy,hz=c['hip']
        Lg=P@T([-sg*p['dx']*u('dx'),c['ly']*u('dx'),0])@rot([0,hy,hz],(1,0,0),180*u('swing'))
        for b in g['hip'+k]: D[b]=Lg
        Ls=Lg@T([0,0,c['shin']*u('shin')]);Lf=Ls@T([-sg*c['fx']*u('fx'),0,0]);D['Collar '+k]=Ls@T([0,0,-c['collar']*u('collar')]);D['Collar side '+k]=D['Collar '+k]@T([-sg*p['w']*u('flank'),0,0]);D['Flank '+k]=Ls@T([-sg*p['w']*u('flank'),0,0]);D['Foot side '+k]=Lf@T([-sg*c['wf']*u('fx'),0,0])
        for b in g['shin'+k]: D[b]=Ls if b not in s.hs else Ls@T([-sg*c['hsx']*u('flank'),0,0])
        for b in g['foot'+k]: D[b]=(Ls if b in s.ring else Lf) if not(c['wy'] and 'wheel' in s.lab[b]) else Lf@T([0,-c['wy']*u('fx'),0])
    # ---- joint parts
    def members(s):
        g,p,c0_=s.g,s.p,s.c;hy,hz=s.c['hip'];fr=g['frame'];nk=g['neck'][0];hm=g['helmet'][0];pv=g['pelvis'][0];ds=g['disp'][0];zh,zt,dy=p['zh'],p['zt'],p['dy'];my=s.c.get('my',-67.);sl=lambda *x:s.slide.update(frozenset(q) for q in x)
        nr=nk
        if s.c['neckz']: nk='Neck post';s.obj[nk]=[];s.bpar[nk]='chest';s.bhead[nk]=(0,-67,500);sl((nr,nk),(nr,hm))
        rt='Rail mid' if s.halfT else g['railT'][0];rb='RailB mid' if s.halfB else g['railB'][0]
        for q in {rt,rb}-set(s.obj): s.obj[q]=[];s.bpar[q]='chest';s.bhead[q]=(0,0,550 if q=='Rail mid' else 320)
        if s.halfT:
            for y0,y1 in ((-110,-75),(79,96)): s.mem(rt,'rail middle %d'%y0,bx((-36,y0,542.2+zt),(36,y1,560.3+zt)),'Lid')
            for b in g['railT']: sl((rt,b))
            sl(g['railT'])
        if s.halfB:
            s.mem(rb,'rail middle low',bx((-p['dB']-6,-108,310.5),(p['dB']+6,-86,335)),'Lid');sl(*[(rb,b) for b in g['railB']],g['railB'])
        s.neckmem(nk,nr,hm,rt,my,zt,zh)
        fx,fz=s.fx,s.fz
        for i,k in enumerate('LR'):
            sg=1-2*i;s.bpar['Cheek '+k]='head';s.bhead['Cheek '+k]=(sg*fx,0,fz)
            for y in((-20,20) if s.c['panel'] else (-48,48)): s.mem(hm,'cheek hinge %s%d'%(k,y),cy((sg*(fx-1),y-5,fz+1),(sg*(fx-1),y+5,fz+1),2.4),'Pin')
            if 'Cheek '+k in s.obj: s.mem('Cheek '+k,'cheek knuckle '+k,cy((sg*(fx-1),-(24 if s.c['panel'] else 42),fz),(sg*(fx-1),24 if s.c['panel'] else 42,fz),1.8),'Shoe')
        s.vb=[]
        if g['visor']:
            vz=g['visor'][0];lo,hi=s.bnd([vz]);rw=s.c.get('recw') or 0;s.mem(hm,'visor recess',bx((-rw if rw else lo[0]-1,-82,610+zh),(rw or hi[0]+1,-80,650+zh)),'Lid');s.arc((s.rel[vz]-s.rel[hm])[1:],s.c.get('visor_r',62.),1.);cc=s.arcc
            for i,k in enumerate('LR'):
                sg=1-2*i
                for j,dz in enumerate((-4.5,4.5)):
                    q=np.array([sg*s.c.get('vx',66.),s.vy+dz,(lo[2]+hi[2])/2+dz]);P=q+[0,*cc];b='Link visor %s%d'%(k,j);s.obj[b]=[];s.bpar[b]='head';s.bhead[b]=P;s.vb.append((b,P));s.mem(b,'visor %s%d'%(k,j),cy(P,q,2.2),'Link')
                    s.mem(hm,'visor pivot %s%d'%(k,j),cy(P-[4,0,0],P+[4,0,0],3.6),'Pin');s.mem(vz,'visor pin %s%d'%(k,j),cy(q-[4,0,0],q+[4,0,0],3),'Pin')
            for b,_ in s.vb: sl((b,hm),(b,vz))
        sl(*[('Cheek '+k,hm) for k in 'LR'],*[('Lid '+k+j,q) for k in 'LR' for j in('','2') for q in {rt,*g['railT']}],*[('Lid '+k,'Lid '+k+'2') for k in 'LR'],(hm,nk),(rt,nk),*[(ds,q) for q in fr])
        s.waist(pv,rb)
        for i,k in enumerate('LR'):
            sg=1-2*i;RT=s.halfT.get(k,g['railT'])[0];RL=s.halfB.get(k,g['railB'])[0];s.legmem(pv,k,sg)
            # back door: sleeve on the frame post, two bars, door hinge
            post=[q for q in fr if sum(s.bnd([q]))[0]*sg>0][0];px=sg*p['px'];py=p['py'];yh=p['yh'];b='Door sleeve '+k;c_='Door carriage '+k;h_='Door hinge '+k;hx=p['hx'];ZZ=s.c.get('ZZ',(400,490)) if p['lat'] else (384,430);yo1=s.c.get('door_y',0) or max(s.rel[g['backA'][0]][1],s.rel[g['backB'][0]][1])+.5;rr=lambda y,z:np.sqrt(173.**2-(y+yo1)**2-(z+s.rel[g['backA'][0]][2]-s.Z0)**2)
            for q in(b,c_,h_): s.obj[q]=[];s.bpar[q]='chest';s.bhead[q]=(px,py+4,400)
            s.mem(post,'door post %s'%k,cy((px,py,344),(px,py,544+zt),4.5),'Rail')
            for z in ZZ:
                s.mem(b,'door sleeve %s %d'%(k,z),cy((px,py,z-8),(px,py,z+8),8),'Shoe');s.mem(b,'rod sleeve %s %d'%(k,z),cy((px+sg*7,py-7,z),(px+sg*7,py+7,z),5.5),'Shoe')
                ab=s.c.get('armback',0.);s.mem(c_,'door rod %s %d'%(k,z),cy((px+sg*7,py-56,z),(px+sg*7,yh-ab,z),2.8),'Rail');s.mem(c_,'hinge arm %s %d'%(k,z),bx((sg*(hx+5),yh-3-ab,z-4),(sg*min(p['px']+8.5,99e9 if ab else rr(yh+1,z-4 if z<s.Z0 else z+4)),yh+1-ab,z+4)),'Shoe');ab and s.mem(c_,'hinge riser %s %d'%(k,z),bx((sg*(hx+5),yh-3-ab,z-4),(sg*(hx+12),yh+1,z+4)),'Shoe');s.mem(h_,'hinge rod %s %d'%(k,z),cy((sg*(hx-9.5),yh,z),(sg*max(hx+4,min(hx+21,rr(yh+2.4,z)-1)),yh,z),2.4),'Rail');s.mem('Door A '+k,'door knuckle %s %d'%(k,z),cy((sg*hx,yh,z-13),(sg*hx,yh,z-4),3.2),'Pin')
                s.mem('Door A '+k,'door strap %s %d'%(k,z),bx((sg*(hx-17),yh-1.5,z-12),(sg*hx,yh+1.5,z-5)),'Shoe')
            s.mem(h_,'hinge pin %s'%k,cy((sg*hx,yh,ZZ[0]-15),(sg*hx,yh,ZZ[1]+6),1.8),'Pin');sl((h_,c_),(h_,'Door A '+k),(h_,post),(c_,'Door A '+k),(c_,'Door B '+k),(h_,'Door B '+k),*[(c_,q) for q in g['side']],(b,c_),(post,c_),(post,b),('Door A '+k,'Door B '+k))
            if p['lat']:
                for z in(382,512): y=s.shell_y('Door B '+k,sg*16)-3.5;s.mem('Door B '+k,'panel rod %s%d'%(k,z),cy((sg*6,y,z),(sg*60,y,z),2.2),'Rail');s.mem('Door A '+k,'panel shoe %s%d'%(k,z),cy((sg*38,y,z),(sg*50,y,z),4.2),'Shoe');s.mem('Door A '+k,'panel lug %s%d'%(k,z),bx((sg*40,y,z-3),(sg*48,s.shell_y('Door A '+k,sg*44)+3,z+3)),'Shoe')
            else:
                for x in(30,62): y=s.shell_y('Door A '+k,sg*x)-5;s.mem('Door A '+k,'shell rod %s%d'%(k,x),cy((sg*x,y,356),(sg*x,y,470),2.4),'Rail');s.mem('Door B '+k,'shell shoe %s%d'%(k,x),cy((sg*x,y,452),(sg*x,y,466),4.4),'Shoe')
            gx=p['W']-1.5;gy=76.5+dy;s.mem(RL,'gate pin %s'%k,cy((sg*gx,gy,317),(sg*gx,gy,331),2.6),'Pin');s.mem('Gate '+k,'gate knuckle %s'%k,cy((sg*gx,gy,319),(sg*gx,gy,329),4.2),'Shoe');sl((RL,'Gate '+k))
            for j,z in enumerate((548.6+zt,545.2+zt)):
                b='Lid %s%s'%(k,'2' if j else '');s.obj[b]=[];s.bpar[b]='chest' if j==0 else 'Lid '+k;s.bhead[b]=(sg*92,0,z);x1=103.5-21*j;s.mem(b,'lid %s%d'%(k,j),bx((sg*(x1-22),-78,z),(sg*x1,78,z+2.6)),'Lid')
            v,q=mt(s.wall[k]);s.mem(post,'bay wall %s'%k,trimesh.Trimesh(v,q,process=False),'Lid')
            # shoulder: two bars; arm: telescoping rod; hand: parallel bars under the forearm
            ws=p['wS'];cl=np.vstack([t for b in g['cap'+k] for _,t in s.obj[b]]).reshape(-1,3);zl=(cl[:,2].min()+cl[:,2].max())/2 if zt else 522.;xb=max(172.+ws,p['capx']+8.);sb=s.c.get('sball',(sg*xb,49,zl));post_=(sg*(134+ws),52,zl);uu=lambda q,f:1-pr(*s.c['t'][q],f);cr_=s.cr*[sg,1,1];wx_=np.array([-sg*p['rF'],0,0]);dm=max(np.linalg.norm(np.array(sb)+(cr_-wx_)*uu('cap',f)+wx_*uu('wide',f)-np.array(post_)-s.rel[post]*uu('wide',f)) for f in range(1,89));Ls=s.c.get('sL',(22.,24.) if dm<45.7 else (dm*.49+.3,dm*.51+.6))
            s.link('shoulder '+k,post,post_,g['cap'+k][0],sb,Ls,(0,0,-1.),4.2,par='leftShoulder' if i==0 else 'rightShoulder');s.mem(post,'shoulder arm %s'%k,cy((sg*(122+ws),py,zl),post_,4.5),'Rail')
            ua=g['uarm'+k][0];fo=g['fore'+k][0];lo,hi=s.bnd([ua]);xa=(lo[0]+hi[0])/2;lf,hf=s.bnd([fo]);s.mem(ua,'arm rod %s'%k,cy((xa,-5,lo[2]+20),(xa,-5,hf[2]-30),6),'Rail');s.mem(fo,'arm sleeve %s'%k,cy((xa,-5,hf[2]-16),(xa,-5,hf[2]-3),9.5),'Shoe')
            if abs(s.ax[0]-s.cr[0])>.5: zz=hi[2]-6;s.mem(ua,'cap slide %s'%k,cy((xa,-5,zz),(xa+sg*22,-5,zz),4.),'Rail');s.mem(g['cap'+k][0],'cap shoe %s'%k,cy((xa+sg*8,-5,zz),(xa+sg*16,-5,zz),6.),'Shoe');sl((ua,g['cap'+k][0]))
            sl((ua,fo),(ua,g['elb'+k][0]),(ua,'Fore in '+k))
            hd=g['hand'+k][0];lh,hh=s.bnd([hd]);ax=np.array([sg*s.ax[0],s.ax[1]]);d=(s.rel[hd][:2]-ax);s.arc2(d*[sg,1],86.,1.);cc=s.hc[0]*[sg,1];zb=hh[2]-6;s.hb=getattr(s,'hb',{})
            q=np.array([(lh[0]+hh[0])/2+sg*28,(lh[1]+hh[1])/2,zb]);v=-cc/np.linalg.norm(cc);v3=np.array([*v,0]);par='leftLowerArm' if i==0 else 'rightLowerArm'
            for j,o in enumerate((-9,9)):
                b='Link hand %s%d'%(k,j);b2=b+' rod';qq=q+[sg*o,o,0];P=qq+[cc[0],cc[1],0]
                for x,y in((b,par),(b2,b)): s.obj[x]=[];s.bpar[x]=y;s.bhead[x]=P
                s.hb[b]=(k,P,None);s.hb[b2]=(k,P,v3);s.mem(b,'hand tube %s%d'%(k,j),cy(P,qq-v3*14,4.6),'Shoe');s.mem(b2,'hand rod %s%d'%(k,j),cy(P+v3*8,qq,3),'Rail');s.mem(hd,'hand pin %s%d'%(k,j),cy(qq-[0,0,6],qq+[0,0,6],4.4),'Pin')
                sl((b,b2),(b2,hd),(b,'Hand slide '+k),(b2,'Hand slide '+k),(b,hd))
            sl(*[('Hand slide '+k,x) for x in (fo,'Fore in '+k,'Link hand %s0'%k,'Link hand %s1'%k)]);b='Hand slide '+k;s.obj[b]=[];s.bpar[b]=par;P=q+[cc[0],cc[1],0];s.mem(b,'hand slide %s'%k,bx(P-[5,18,5],P+[5,18,5]),'Shoe');s.mem(fo,'hand rail %s'%k,cy(P-[0,0,6],P+[0,0,62],4),'Rail')
        s.dispmem(ds)
        s.extraM()
    def neckmem(s,nk,nr,hm,rt,my,zt,zh):
        for x in(-14,14): s.mem(nk,'neck column %+d'%x,cy((x,my,462),(x,my,577+zt),4.2),'Rail');s.mem(hm,'helmet sleeve %+d'%x,cy((x,my,565+zh),(x,my,577+zh),6.6),'Shoe')
        for x in(-27,27): s.mem(nk,'rail column %+d'%x,cy((x,my,462),(x,my,557+zt),3.2),'Rail');s.mem(rt,'upper rail sleeve %+d'%x,cy((x,my,543+zt),(x,my,557+zt),5.4),'Shoe');s.mem(rt,'upper rail lug %+d'%x,bx((x-4,my-24,546+zt),(x+4,my-3,554+zt)),'Shoe')
        s.mem(nr,'neck bridge',bx((-33,my-4,556+zt),(33,-28,561+zt)),'Rail');s.mem(nk,'column foot',bx((-33,my-4,462),(33,my+4,468)),'Rail')
    def waist(s,pv,rb):
        sl=lambda *x:s.slide.update(frozenset(q) for q in x);hy,hz=s.c['hip']
        for x in(-7,7): s.mem(pv,'waist rod %+d'%x,cy((x,-64,296),(x,-64,352),3.2),'Rail');s.mem(rb,'waist sleeve %+d'%x,cy((x,-64,312),(x,-64,324),5.4),'Shoe')
        s.mem(rb,'waist bracket',bx((-13,-92,314),(13,-68,322)),'Shoe');sl((pv,rb));s.mem(pv,'hip shaft',cy((-97,hy,hz),(97,hy,hz),7.5),'Rail')
    def legmem(s,pv,k,sg):
        g,p=s.g,s.p;hy,hz=s.c['hip'];sl=lambda *x:s.slide.update(frozenset(q) for q in x);h=g['hip'+k][0];sh=[b for b in g['shin'+k] if 'shin armour' in s.lab[b]][0];xc=sg*68.;S=s.c['shin']
        s.mem(pv,'hip bearing %s'%k,cy((sg*89,hy,hz),(sg*96,hy,hz),9.4),'Shoe');z1=hz-8-S-2
        for d in(-15,15): s.mem(h,'shank rod %s%+d'%(k,d),cy((xc+d,hy-4,hz-8),(xc+d,hy-4,z1-32),4.6),'Rail');s.mem(sh,'shank sleeve %s%+d'%(k,d),cy((xc+d,hy-4,z1-15),(xc+d,hy-4,z1),7.4),'Shoe')
        if 'Flank '+k in s.obj:
            zs=(z1-26,z1-90);RY=4
            xo=np.abs(np.vstack([t for n,t in s.obj['Flank '+k] if n.startswith('Armour')]).reshape(-1,3));xo=xo[(xo[:,2]>zs[1]-40)&(xo[:,2]<zs[0]+40)][:,0].max()-9
            if 'Collar side '+k in s.obj:
                zc=(s.c['step']+22,s.c['step']+62)
                for z in zc: s.mem('Collar side '+k,'sleeve rod %s %d'%(k,z),cy((sg*(p['xs']-p['w']-14),5,z),(sg*(p['xs']-6),5,z),2.2),'Rail');s.mem('Collar '+k,'sleeve shoe %s %d'%(k,z),cy((sg*(p['xs']-p['w']-10),5,z),(sg*(p['xs']-p['w']-4),5,z),4.),'Shoe')
            for z in zs: s.mem('Flank '+k,'drawer rod %s %d'%(k,z),cy((sg*(p['xs']-p['w']-14),RY,z),(sg*xo,RY,z),2.6),'Rail');s.mem(sh,'drawer sleeve %s %d'%(k,z),cy((sg*(p['xs']-p['w']-12),RY,z),(sg*(p['xs']-p['w']-5),RY,z),4.6),'Shoe')
            sl((sh,'Flank '+k),*[('Flank '+k,b) for b in g['shin'+k]])
        sl((h,sh),(pv,h),*[(pv,q) for q in g['shin'+k]],(pv,'Flank '+k),(pv,'Collar '+k),(h,'Collar '+k),(pv,'Collar side '+k),('Collar '+k,'Collar side '+k),(sh,'Collar '+k),(h,'Flank '+k))
    def dispmem(s,ds):
        for z in(352,528): [s.mem(ds,'display rod %d %d'%(z,x),cy((x,-106,z),(x,-74,z),2.2),'Rail') for x in(-20.5,20.5)]
    def shell_y(s,b,x):
        t=np.vstack([q for _,q in s.obj[b]]).reshape(-1,3);return float(t[np.abs(t[:,0]-x)<12][:,1].min())
    def memD(s,D,f):
        g,t=s.g,s.c['t']
        for i,k in enumerate('LR'):
            sg=1-2*i
            for j in(0,1): D['Lid %s%s'%(k,'2' if j else '')]=D['Rail mid']@T([sg*21*(j+1)*(1-pr(*t['lid'],f)),0,0])
            za=D['Door hinge '+k][2,3];post=[b for b in g['frame'] if sum(s.bnd([b]))[0]*sg>0][0];D['Door sleeve '+k]=D[post]@T([0,0,za]);D['Door carriage '+k]=D[post]@T([0,s.yo+14*s.op,za])
        for b,P in s.vb: D[b]=D[g['helmet'][0]]@rot(P,(1,0,0),np.degrees(s.va))
        for b,(k,P,vv) in s.hb.items():
            sg=1 if k=='L' else -1;dz=(D[g['hand'+k][0]]@np.linalg.inv(D[g['fore'+k][0]]))[2,3];sl=D[g['fore'+k][0]]@T([0,0,dz]);D['Hand slide '+k]=sl;D[b]=sl@rot(P,(0,0,1),np.degrees(s.ha[k])*sg)@T(np.zeros(3) if vv is None else vv*s.ext)
    def arc(s,e,r,v):
        e=np.array(e);L=np.linalg.norm(e);r=max(r,L/2+.5);n=np.array([e[1],-e[0]])/L;n=n if n[0]>0 else -n;c=e/2+n*np.sqrt(r*r-L*L/4);a0=np.arctan2(*(e-c)[::-1]);a1=np.arctan2(*(-c)[::-1]);d=(a1-a0+np.pi)%(2*np.pi)-np.pi;a=a0+d*v
        s.arcc=c;s.va=a-a1;return c+r*np.array([np.cos(a),np.sin(a)])
    def arc2(s,e,r,v):
        e=np.array(e);L=np.linalg.norm(e);r=max(r,L/2+.5);n=np.array([e[1],-e[0]])/L;n=n if n[0]<0 else -n;c=e/2+n*np.sqrt(r*r-L*L/4);a0=np.arctan2(*(e-c)[::-1]);a1=np.arctan2(*(-c)[::-1]);d=(a1-a0+np.pi)%(2*np.pi)-np.pi
        a=a0+d*v;s.hc=(c,a1,a);return c+r*np.array([np.cos(a),np.sin(a)])
    def world(s,f):
        D=s.D(f);lo=min((ap(D[b],t.reshape(-1,3))[:,2].min()) for b,l in s.obj.items() for _,t in l);return D,lo
def dy_(p): return p['dy']
